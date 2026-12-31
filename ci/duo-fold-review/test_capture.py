"""Temp directory and mock subprocesses only; never signal a live XCTest."""
from pathlib import Path
import os
import subprocess
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

import capture


MAPPING = """(1) LCD:
 Screen ID: 1
 Pixel Size: {1398, 2034}
(2) LCD-1:
 Screen ID: 2
 Pixel Size: {2007, 2853}
"""


class PanelTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.test = Mock()
        self.test.poll.return_value = None
        self.rec = capture.recorder(Path(os.environ['SHELF76_RECORDER'])
                                    if 'SHELF76_RECORDER' in os.environ else None)
        self.rec.shell = Mock(return_value=MAPPING)
        self.rec.event = Mock()
        self.since = time.time() - 2
        self.start = self.root / 'unfold.start'
        self.start.write_text(str(time.time()))
        self.acks = []
        self.rec.ack = self.ack
        self.procs = []
        self.empty = False
        self.early_exit = False
        self.missing_ready = False

    def ack(self, path):
        self.acks.append(path.name)
        if path == self.start:
            self.assertEqual(len(self.procs), 2)
            path.with_suffix('.end').write_text(str(time.time()))

    def launch(self, args, **kw):
        proc = Mock()
        proc.poll.return_value = 1 if self.early_exit and len(self.procs) == 1 else None
        proc.wait.return_value = 0
        self.procs.append(proc)
        if not (self.missing_ready and len(self.procs) == 2):
            kw['stdout'].write('Recording started\n')
        Path(args[-1]).write_bytes(b'' if self.empty else b'mock')
        return proc

    def run_take(self):
        with patch.object(subprocess, 'Popen', side_effect=self.launch), patch.object(time, 'sleep'):
            capture.take(self.rec, ['test-only'], self.test, self.start,
                         'unfold', self.root, self.since)

    def test_dual_release(self):
        self.run_take()
        self.assertEqual(self.acks, ['unfold.start', 'unfold.end'])
        self.assertTrue(all(p.send_signal.called and p.wait.called for p in self.procs))

    def test_single_and_dual(self):
        self.assertEqual([len(capture.mapping(self.rec, [], name)[1]) for name in capture.PLAN],
                         [1, 2, 2, 1, 1])

    def test_missing_or_wrong_panel(self):
        for bad in [MAPPING.split('(2)')[0], MAPPING.replace('2007', '2008'),
                    MAPPING.replace('(2)', '(1)').replace('ID: 2', 'ID: 1')]:
            self.rec.shell.return_value = bad
            with self.assertRaises(RuntimeError):
                self.run_take()
        self.assertEqual(self.acks, [])
        self.assertEqual(self.procs, [])

    def test_silent_second_recorder(self):
        self.missing_ready = True
        with patch.object(time, 'monotonic', side_effect=range(0, 500, 5)):
            with self.assertRaisesRegex(RuntimeError, 'not all panels ready'):
                self.run_take()
        self.assertEqual(self.acks, [])
        self.assertTrue(all(p.wait.called for p in self.procs))

    def test_early_exit(self):
        self.early_exit = True
        with self.assertRaisesRegex(RuntimeError, 'exited'):
            self.run_take()
        self.assertEqual(self.acks, [])
        self.assertTrue(self.procs[0].send_signal.called)

    def test_empty_movie(self):
        self.empty = True
        with self.assertRaisesRegex(RuntimeError, 'empty movie'):
            self.run_take()
        self.assertEqual(self.acks, ['unfold.start'])

    def test_stale_or_duplicate(self):
        with self.assertRaises(RuntimeError):
            capture.marker(self.start, time.time() + 1)
        self.start.with_suffix('.start.ack').touch()
        with self.assertRaisesRegex(RuntimeError, 'already acknowledged'):
            self.run_take()
        self.assertEqual(self.procs, [])

    def test_wrong_target_or_device(self):
        self.test.args = ['xcodebuild', 'test-without-building', capture.SELECTOR,
                          '-destination', 'platform=iOS Simulator,id=one']
        with self.assertRaisesRegex(RuntimeError, 'device mismatch'):
            capture.validate(self.rec, 'two', self.test)
        self.test.args.append('-only-testing:other')
        with self.assertRaisesRegex(RuntimeError, 'one approved test'):
            capture.validate(self.rec, 'one', self.test)
        self.rec.shell.assert_not_called()

    def test_not_native_duo(self):
        self.test.args = ['xcodebuild', 'test-without-building', capture.SELECTOR,
                          '-destination', 'id=one']
        self.rec.shell.side_effect = ['Xcode 27.3', '27.3', capture.json.dumps({'devices': {
            self.rec.RUNTIME: [{'udid': 'one', 'state': 'Booted',
                                'deviceTypeIdentifier': 'com.apple.CoreSimulator.SimDeviceType.iPhone-16-Pro'}]}})]
        with self.assertRaisesRegex(RuntimeError, 'native Duo'):
            capture.validate(self.rec, 'one', self.test)

    def test_ambiguous_destination(self):
        for args in (['-destination', 'id=one', '-destination=id=two'],
                     ['-destination', 'id=one,id =two'],
                     ['-destination', 'platform=iOS,id=one'],
                     ['-destination', 'id=one,name=Other'],
                     ['-destination']):
            self.test.args = ['xcodebuild', 'test-without-building', capture.SELECTOR, *args]
            with self.assertRaises(RuntimeError):
                capture.validate(self.rec, 'one', self.test)
        self.rec.shell.assert_not_called()

    def test_equivalent_numeric_panels(self):
        self.rec.shell.return_value = MAPPING.replace('(2)', '(01)').replace('ID: 2', 'ID: 01')
        with self.assertRaisesRegex(RuntimeError, 'duplicate display'):
            self.run_take()
        self.assertEqual(self.procs, [])

    def test_outer_only_duplicate_id(self):
        self.rec.shell.return_value = MAPPING.replace('(2)', '(1)').replace('ID: 2', 'ID: 1')
        with self.assertRaisesRegex(RuntimeError, 'duplicate display'):
            capture.mapping(self.rec, [], 'font')

    def test_next_window_started_before_end_ack(self):
        def overlap(path):
            self.ack(path)
            (self.root / 'fold.start').write_text(str(time.time()))

        self.rec.ack = overlap
        with self.assertRaisesRegex(RuntimeError, 'overlapping recording'):
            self.run_take()
        self.assertEqual(self.acks, ['unfold.start'])

    def test_premature_ack(self):
        self.start.with_suffix('.end.ack').touch()
        with self.assertRaisesRegex(RuntimeError, 'premature end'):
            self.run_take()
        self.assertEqual((self.acks, self.procs), ([], []))

    def test_negative_ready_message(self):
        self.missing_ready = True
        launch = self.launch

        def misleading(*args, **kwargs):
            kwargs['stdout'].write('Not Recording started\n')
            return launch(*args, **kwargs)

        self.launch = misleading
        with patch.object(time, 'monotonic', side_effect=range(0, 500, 5)):
            with self.assertRaisesRegex(RuntimeError, 'not all panels ready'):
                self.run_take()
        self.assertEqual(self.acks, [])
        self.assertTrue(all(p.wait.called for p in self.procs))

    def test_replaced_start_with_same_payload(self):
        def swap(*args):
            other = self.root / 'replacement'
            other.write_bytes(self.start.read_bytes())
            other.replace(self.start)
            return MAPPING

        self.rec.shell.side_effect = swap
        with self.assertRaisesRegex(RuntimeError, 'start marker replaced'):
            self.run_take()
        self.assertEqual(self.acks, [])

    def test_replaced_end_during_shutdown(self):
        stop = capture.stop

        def swap(processes):
            end = self.start.with_suffix('.end')
            other = self.root / 'replacement'
            other.write_bytes(end.read_bytes())
            other.replace(end)
            return stop(processes)

        with patch.object(capture, 'stop', side_effect=swap):
            with self.assertRaisesRegex(RuntimeError, 'end marker replaced'):
                self.run_take()
        self.assertEqual(self.acks, ['unfold.start'])

    def test_future_start(self):
        self.start.write_text(str(time.time() + .9))
        with self.assertRaisesRegex(RuntimeError, 'invalid marker time'):
            self.run_take()
        self.assertEqual((self.acks, self.procs), ([], []))

    def test_end_replays_start_time(self):
        def replay(path):
            self.acks.append(path.name)
            if path == self.start:
                path.with_suffix('.end').write_bytes(path.read_bytes())

        self.rec.ack = replay
        with self.assertRaisesRegex(RuntimeError, 'invalid marker time'):
            self.run_take()
        self.assertEqual(self.acks, ['unfold.start'])

    def test_next_window_predates_previous_ack(self):
        self.run_take()
        confirmed = self.rec.event.call_args
        self.assertEqual(confirmed.args, ('unfold', 'confirmed'))
        next_start = self.root / 'fold.start'
        next_start.write_bytes(self.start.with_suffix('.end').read_bytes())
        with self.assertRaisesRegex(RuntimeError, 'invalid marker time'):
            capture.marker(next_start, confirmed.kwargs['issued'])

    def test_reused_movie_inode(self):
        stop = capture.stop

        def alias(processes):
            second = self.root / 'unfold-LCD-1.mp4'
            second.unlink()
            second.hardlink_to(self.root / 'unfold-LCD.mp4')
            return stop(processes)

        with patch.object(capture, 'stop', side_effect=alias):
            with self.assertRaisesRegex(RuntimeError, 'missing or empty movie'):
                self.run_take()
        self.assertEqual(self.acks, ['unfold.start'])


if __name__ == '__main__':
    unittest.main()
