"""Cross-source validation controls. All data is synthetic and temporary."""
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from audit_capture import audit, unique
from capture import PLAN, recorder
from test_capture import MAPPING
from test_check import ID, log

DEVICE = 'A81D88C8-EEC5-4494-8D96-840D71014C0A'


class AuditTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.rec = recorder(Path(os.environ['SHELF76_RECORDER'])
                            if 'SHELF76_RECORDER' in os.environ else None)
        self.events = [dict(clip='session', phase='bound', epoch=10, udid=DEVICE, run=ID)]
        for i, (name, panels) in enumerate(PLAN.items()):
            base = 11 + i * 10
            (self.out / (name + '.displays')).write_text(MAPPING)
            ids = {p: self.rec.display(MAPPING, p) for p in panels}
            self.events.append(dict(clip=name, phase='request', epoch=base, runner=base-.2, displays=ids))
            for p in panels:
                self.events.append(dict(clip=name, phase='ready', epoch=base+1, panel=p))
                movie = self.out / (name + '-' + p + '.mp4')
                movie.write_bytes(movie.name.encode())
            self.events.extend([
                dict(clip=name, phase='released', epoch=base+2, issued=base+1.9),
                dict(clip=name, phase='result', epoch=base+5, runner=base+4.9),
                dict(clip=name, phase='stop', epoch=base+6, clean=True),
                dict(clip=name, phase='confirmed', epoch=base+7, issued=base+6.9)])
        for p in sorted(self.out.glob('*.mp4')):
            self.events.append(dict(clip=p.stem, phase='original', epoch=70,
                                    sha256=hashlib.sha256(p.read_bytes()).hexdigest()))

    def review(self):
        (self.out / 'clips.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in self.events))
        return audit(self.out, log(), DEVICE, self.rec)

    def test_scope(self):
        self.assertIn('visual review pending', self.review())

    def test_device_or_attempt(self):
        for field in ('run', 'udid'):
            old = self.events[0][field]
            self.events[0][field] = 'F01D88C8-EEC5-4494-8D96-840D71014C0A'
            with self.assertRaises(ValueError):
                self.review()
            self.events[0][field] = old

    def test_missing_event(self):
        for i in range(len(self.events)):
            old = self.events.pop(i)
            with self.assertRaises(ValueError):
                self.review()
            self.events.insert(i, old)

    def test_wrong_mapping(self):
        self.events[1]['displays'] = {'LCD': '2'}
        with self.assertRaises(ValueError):
            self.review()

    def test_out_of_order_or_overlapping(self):
        for i, field, value in [(2, 'epoch', 10), (3, 'issued', 10),
                                (5, 'clean', False), (7, 'runner', 15)]:
            old = self.events[i][field]
            self.events[i][field] = value
            with self.assertRaises(ValueError):
                self.review()
            self.events[i][field] = old

    def test_substitution_or_reuse(self):
        target = self.out / 'unfold-LCD.mp4'
        target.write_bytes((self.out / 'fold-LCD.mp4').read_bytes())
        with self.assertRaises(ValueError):
            self.review()
        next(e for e in self.events if e['clip'] == target.stem)['sha256'] = hashlib.sha256(target.read_bytes()).hexdigest()
        with self.assertRaises(ValueError):
            self.review()

    def test_duplicate_keys_or_trailing(self):
        with self.assertRaises(ValueError):
            unique([('phase', 'ready'), ('phase', 'released')])
        self.events.append(self.events[-1])
        with self.assertRaises(ValueError):
            self.review()


if __name__ == '__main__':
    unittest.main()
