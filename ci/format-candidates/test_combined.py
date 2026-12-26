from pathlib import Path
import tempfile
import unittest
import check
import check_combined as c


class CombinedGateTests(unittest.TestCase):
    def test_unpinned_patch_refused_before_use(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(check.Drift, "combined patch drift"):
                c.verify(Path(tmp), "irrelevant", b"altered", Path(tmp))

    def test_exact_regular_postimage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "source"
            path.write_bytes(b"exact")
            c.verify_outputs(root, {"source": check.digest(b"exact")})
            with self.assertRaisesRegex(check.Drift, "output drift"):
                c.verify_outputs(root, {"source": check.digest(b"other")})
            with self.assertRaisesRegex(check.Drift, "path drift"):
                c.verify_outputs(root, {"source": check.digest(b"exact"), "missing": "unused"})
            extra = root / "unexpected"
            extra.symlink_to(path)
            with self.assertRaisesRegex(check.Drift, "path drift"):
                c.verify_outputs(root, {"source": check.digest(b"exact")})
            with self.assertRaisesRegex(check.Drift, "output drift"):
                c.verify_outputs(root, {"source": check.digest(b"exact"), "unexpected": check.digest(b"exact")})
