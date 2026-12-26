import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import d09
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "format-candidates"))
import check_combined


class CombinedGateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "DuoReader/PDFVolume.swift"
        self.path.parent.mkdir()
        self.path.write_bytes(b"exact")
        self.library = self.root / "DuoReader/LibraryView.swift"
        # Keep the real LibraryView pin even in the synthetic subset.
        self.library.write_bytes(Path("DuoReader/LibraryView.swift").read_bytes())
        override = patch.object(check_combined, "POST", {
            "DuoReader/PDFVolume.swift": hashlib.sha256(b"exact").hexdigest()
        })
        override.start()
        self.addCleanup(override.stop)

    def test_exact_and_drift(self):
        d09.verify_combined(self.root)
        self.path.write_bytes(b"changed")
        with self.assertRaisesRegex(RuntimeError, "PDFVolume.swift"):
            d09.verify_combined(self.root)

    def test_link_and_library_drift(self):
        other = self.path.with_suffix(".target")
        self.path.rename(other)
        self.path.symlink_to(other)
        with self.assertRaisesRegex(RuntimeError, "PDFVolume.swift"):
            d09.verify_combined(self.root)
        self.path.unlink()
        other.rename(self.path)
        self.library.write_bytes(b"changed")
        with self.assertRaisesRegex(RuntimeError, "LibraryView.swift"):
            d09.verify_combined(self.root)
