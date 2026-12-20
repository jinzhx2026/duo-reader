"""Synthetic traces exercise parsing only. No device timings are asserted."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from measure_b03 import measure, read_trace


TRACE = """0 threshold-shown
0.29 entry-source-programmatic
0.3 threshold-tap
0.302 probe-threshold-tap-write-return
0.303 probe-entrance-state-set
0.55 probe-threshold-tap-queue-start=0.301-worker=0.401-main=0.55
0.6 canopy-skipped
0.7 assembling
0.8 probe-library-appear
0.9 hall-start
1.1 hall-end
1.2 racks-start
1.3 racks-end
1.4 assembled
1.41 probe-subscribe
1.6 probe-scene-main-received=1.55
1.61 scene-ready
1.62 controls-ready
1.63 first-update
1.64 threshold-ready
1.65 probe-threshold-ready-write-return
1.66 probe-sleep-start
1.8 probe-threshold-ready-queue-start=1.64-worker=1.75-main=1.8
1.92 probe-sleep-resumed
1.93 threshold-dismissed
2 controls-enabled
2.01 probe-console-appear
2.03 bookstore-tap
2.2 bookstore-visible"""
DATA = "\n".join("7\t" + t + "\t0\t" + key for t, key in
                 (line.split() for line in TRACE.splitlines()))


class Analysis(unittest.TestCase):
    def test_queue_and_updates(self):
        result = measure(DATA)
        self.assertEqual(result["threshold-tap main queue delay"], 0.149)
        self.assertEqual(result["subscription -> callback"], 0.14)
        self.assertEqual(result["callback -> main marker"], 0.05)
        self.assertEqual(result["action -> enabled"], 1.7)
        self.assertEqual(result["probe-sleep-start -> probe-sleep-resumed"], 0.26)

    def test_legacy_requires_explicit_mode(self):
        old = "\n".join(line for line in DATA.splitlines() if "probe-" not in line)
        with self.assertRaises(ValueError):
            measure(old)
        self.assertEqual(measure(old, baseline=True)["action -> enabled"], 1.7)

    def test_reject_bad_evidence(self):
        for bad in [DATA.replace("probe-subscribe", "unknown"),
                    DATA.replace("7\t0\t", "8\t0\t", 1),
                    DATA.replace("\t1.63\t", "\t0.1\t"),
                    DATA.replace("\t1.63\t", "\tnan\t"),
                    DATA.replace("received=1.55", "received=1.7"),
                    DATA + "\n7\t3\t0\tprewarm-start",
                    DATA + "\n7\t3\t0\tcontrols-enabled"]:
            with self.subTest(last=bad[-40:]), self.assertRaises(ValueError):
                measure(bad)

    def test_archive_ignores_idle(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "phone.zip"
            with ZipFile(path, "w") as z:
                z.writestr("shelf/timed-events.tsv", DATA)
                z.writestr("shelf/idle-events.tsv", "unrelated")
            self.assertEqual(read_trace(path), DATA)


if __name__ == "__main__":
    unittest.main()
