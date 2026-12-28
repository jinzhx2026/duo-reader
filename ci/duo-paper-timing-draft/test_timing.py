"""Synthetic only: each case creates a fresh metadata-only fixture."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import original_sample_table as table
from test_sample_table import make_fixture
from timing import inspect

TABLE_SHA = "85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5"


class Timing(unittest.TestCase):
    def setUp(self):
        self.assertEqual(sha256(Path(table.__file__).read_bytes()).hexdigest(), TABLE_SHA)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.original = Path(tmp.name) / "03-turn76.mp4"

    def fixture(self, pts=(0, .25, .5), **kwargs):
        make_fixture(self.original, pts, **{"codec": b"avc1", **kwargs})

    def verify(self, expected, timestamps=(0, .25, .5), stop=True):
        before = (self.original.read_bytes(), self.original.stat().st_mtime_ns)
        self.assertEqual(inspect(self.original, timestamps, stop), expected)
        self.assertEqual((self.original.read_bytes(), self.original.stat().st_mtime_ns), before)

    def test_positive_dts_with_duplicate_stored_pts_despite_decoder_omission(self):
        self.fixture((0, .25, .25))
        self.verify("duplicate-original-presentation", (0, .25))

    def test_decoder_omission(self):
        self.fixture()
        self.verify("decoder-count-mismatch", (0, .5))

    def test_decoder_extra_sample(self):
        self.fixture()
        self.verify("decoder-count-mismatch", (0, .25, .5, .75))

    def test_decoder_duplicate(self):
        self.fixture()
        self.verify("decoder-order-or-timestamp-mismatch", (0, .25, .25))

    def test_decoder_shift(self):
        self.fixture()
        self.verify("decoder-order-or-timestamp-mismatch", (0, .25, .75))

    def test_decoder_off_clock(self):
        self.fixture()
        self.verify("decoder-clock-mismatch", (0, .251, .5))

    def test_decoder_nonfinite(self):
        self.fixture()
        self.verify("decoder-clock-mismatch", (0, float("nan"), .5))

    def test_valid_b_reordering(self):
        self.fixture(order=[0, 300, 150])
        self.verify("timing-match-only")

    def test_truncated_table_with_recorded_clean_stop(self):
        self.fixture()
        self.original.write_bytes(self.original.read_bytes()[:-1])
        self.verify("original-unreadable")

    def test_truncated_table_with_no_stop_evidence(self):
        self.fixture()
        self.original.write_bytes(self.original.read_bytes()[:-1])
        self.verify("original-unreadable-stop-unconfirmed", stop=None)

    def test_missing_and_nonclean_stop_even_if_timestamps_match(self):
        self.fixture()
        for state in (None, False):
            with self.subTest(state=state):
                self.verify("capture-stop-unconfirmed", stop=state)

    def test_reject_other_dimensions_codec(self):
        self.fixture(pixels=(1206, 2622))
        self.verify("wrong-outer-stream")
        self.fixture(codec=b"hvc1")
        self.verify("wrong-outer-stream")

    def test_reject_other_file_name_without_read(self):
        self.assertEqual(inspect(self.original.with_name("other.mp4"), [], True),
                         "member-not-allowed")


if __name__ == "__main__":
    unittest.main()
