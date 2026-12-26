from pathlib import Path
import plistlib
import tempfile
import unittest
import epub_d09 as p


class RestoreEvidence(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.data = Path(temp.name)
        self.markers = self.data / "tmp"
        self.markers.mkdir()
        self.a = self.markers / "d09-epub-close-anchor"
        self.b = self.markers / "d09-epub-restored-anchor"
        self.prefs = self.data / "Library/Preferences/com.jin.duoreader.plist"
        self.prefs.parent.mkdir(parents=True)
        self.a.write_bytes(b"\x09")
        self.b.write_bytes(b"\x09")
        self.write(9)

    def write(self, n):
        self.prefs.write_bytes(plistlib.dumps({"owned." + p.DIGEST + ".paragraph": n}))

    def test_equal_nonzero_anchor_and_persistence(self):
        self.assertTrue(p.resume_evidence(self.data))
        self.write(12)
        self.assertFalse(p.resume_evidence(self.data))
        self.write(9)
        self.b.write_bytes(b"\x0a")
        self.assertFalse(p.resume_evidence(self.data))

    def test_missing_malformed_and_zero_rejected(self):
        for raw in (b"", b"\x00", b"\x10", b"\x09\x09"):
            self.a.write_bytes(raw)
            self.b.write_bytes(raw)
            self.assertFalse(p.resume_evidence(self.data))
        self.a.unlink()
        self.b.unlink()
        self.assertFalse(p.resume_evidence(self.data))

    def test_markers_are_regular_not_links(self):
        target = self.a.with_name("copy")
        self.a.rename(target)
        self.a.symlink_to(target)
        self.assertFalse(p.resume_evidence(self.data))
