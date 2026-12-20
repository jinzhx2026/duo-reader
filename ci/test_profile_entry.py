"""Offline tests for the simulator profiler. Run python3 ci/test_profile_entry.py."""
import os
import subprocess
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from profile_entry import profile


@patch.dict(os.environ, DUO_UDID="fixture")
class Discovery(unittest.TestCase):
    def setUp(self):
        self.stop = Mock()
        self.stop.wait.return_value = self.stop.is_set.return_value = False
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


if __name__ == "__main__":
    unittest.main()
