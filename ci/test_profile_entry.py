"""Offline tests for the simulator profiler. Run python3 ci/test_profile_entry.py."""
import os
import subprocess
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import json
from profile_entry import profile, validate, WINDOWS


@patch.dict(os.environ, DUO_UDID="fixture")
class Discovery(unittest.TestCase):
    def setUp(self):
        self.stop = Mock()
        self.stop.wait.return_value = self.stop.is_set.return_value = False
        self.stop.wait.side_effect = [False] * 20 + [True]
        self.timeout = subprocess.TimeoutExpired("simctl", 10)

    def test_timeout_limit(self):
        with patch.object(subprocess, "run", side_effect=self.timeout) as run:
            profile(self.stop)
            self.assertEqual(run.call_count, 3)

    def test_cancel_during_timeout(self):
        self.stop.wait.side_effect = [False, True]
        with patch.object(subprocess, "run", side_effect=self.timeout) as run:
            profile(self.stop)
            run.assert_called_once()

    def test_deadline(self):
        with patch("time.monotonic", side_effect=[0, 181]), patch.object(subprocess, "run") as run:
            profile(self.stop)
            run.assert_not_called()

    def test_recover_and_skip_elapsed_window(self):
        rows = "\n".join("42\t1\t2\t" + s for s in
                         ["threshold-tap", "assembling", "assembled", "threshold-ready"])
        found = Mock(returncode=0, stdout="/new")
        app = Mock(stdout="/fixture/DuoReader.app/DuoReader")
        sampled = Mock(returncode=0, stderr="")
        with patch.object(subprocess, "run", side_effect=[
                self.timeout, found, found, app, sampled, app, sampled]) as run, \
             patch.object(Path, "stat", side_effect=[FileNotFoundError(), Mock(st_mtime=1e12)]), \
             patch.object(Path, "exists", return_value=True), \
             patch.object(Path, "read_text", side_effect=[rows, rows, rows,
                 "Thread_1 com.apple.main-thread", rows, "Thread_1 com.apple.main-thread"]):
            profile(self.stop)
            samples = [c.args[0] for c in run.call_args_list if c.args[0][0] == "sample"]
            self.assertEqual([(s[1], s[-1]) for s in samples],
                             [("42", "shelf/stack-assembled.txt"), ("42", "shelf/stack-threshold-ready.txt")])


    def test_sample_timeout(self):
        rows = "12986\t676\t1797759927.772214\tthreshold-tap"
        output = Mock()
        with patch.object(Path, "stat", return_value=Mock(st_mtime=1e12)), \
             patch.object(Path, "exists", return_value=True), \
             patch.object(Path, "read_text", return_value=rows), \
             patch.object(subprocess, "run", side_effect=[
                 Mock(returncode=0, stdout="/tmp"), Mock(stdout="DuoReader"),
                 subprocess.TimeoutExpired(["sample", "12986"], 12)]) as run:
            result = profile(self.stop, output)
        self.assertEqual(run.call_count, 3)
        self.assertEqual(json.loads(output.write_text.call_args.args[0]), result)
        first = result["threshold-tap"]
        self.assertEqual((first["status"], first["pid"]), ("timeout", "12986"))
        self.assertGreaterEqual(first["finish"], first["start"])
        self.assertIn("12 seconds", first["error"])
        for stage in ("assembled", "threshold-ready"):
            self.assertEqual(result[stage]["status"], "not-collected")


class Validation(unittest.TestCase):
    def check_report(self, pid="42", finish=3, frame="  10 main (in DuoReader)", status="captured"):
        records = {}
        rows = []
        for n, (stage, end) in enumerate(WINDOWS.items()):
            base = n * 10
            records[stage] = dict(status=status, pid="42", event=base+1, start=base+2, finish=base+finish)
            rows.extend([f"42\t0\t{base+1}\t{stage}", f"42\t0\t{base+4}\t{end}"])
        raw = f"Process: DuoReader [{pid}]\n  10 Thread_1 com.apple.main-thread\n{frame}"
        with patch.object(Path, "is_file", return_value=True), \
             patch.object(Path, "read_text", side_effect=[json.dumps(records), "\n".join(rows)] + [raw]*3):
            return validate(Path("shelf"))

    def test_missing_report(self):
        with patch.object(Path, "is_file", return_value=False):
            self.assertFalse(validate(Path("shelf")))

    def test_matching(self):
        self.assertTrue(self.check_report())

    def test_pid(self):
        self.assertFalse(self.check_report(pid="43"))

    def test_cross_boundary(self):
        self.assertFalse(self.check_report(finish=5))

    def test_empty_main(self):
        self.assertFalse(self.check_report(frame=""))

    def test_timeout_with_leftover_file(self):
        self.assertFalse(self.check_report(status="timeout"))


if __name__ == "__main__":
    unittest.main()
