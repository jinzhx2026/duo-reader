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


class CaptureEvidence(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "ci").mkdir()
        self.recorder = self.root / "ci/record_shelf76.py"
        self.decoder = self.root / "ci/phone_decode.swift"
        self.recorder.write_bytes(Path("ci/record_shelf76.py").read_bytes())
        self.decoder.write_text(Path("ci/phone_decode.swift").read_text().replace(
            '["01-categories", "02-tools"]', '["01-export", "02-import"]'))

    def test_exact_capture_sources_only(self):
        p.prepare_hevc_capture(self.root)
        self.assertIn('"--codec=hevc"', self.recorder.read_text())
        self.assertIn('codec="hevc"', self.recorder.read_text())
        self.assertIn("kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange", self.decoder.read_text())
        self.assertIn("CMSampleBufferGetPresentationTimeStamp", self.decoder.read_text())
        self.assertIn("Non-increasing PTS", self.decoder.read_text())
        with self.assertRaisesRegex(RuntimeError, "recorder source drift"):
            p.prepare_hevc_capture(self.root)

    def test_decoder_drift_does_not_modify_recorder(self):
        before = self.recorder.read_bytes()
        self.decoder.write_text("invalid")
        with self.assertRaisesRegex(RuntimeError, "decoder source drift"):
            p.prepare_hevc_capture(self.root)
        self.assertEqual(before, self.recorder.read_bytes())


class ReturnControlsCandidate(unittest.TestCase):
    def test_pinned_controls_candidate_and_drift(self):
        import os
        import shutil
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        for path in ("DuoReader/LibraryView.swift", "ci/epub-return-controls/controls.patch"):
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
        cwd = Path.cwd()
        try:
            os.chdir(root)
            p.return_controls_candidate()
            text = Path("DuoReader/LibraryView.swift").read_text()
            self.assertIn("if controlsReady {", text)
            self.assertIn(".accessibilityHidden(true)", text)
            self.assertNotIn(".id(controlsReady)", text)
            with self.assertRaisesRegex(RuntimeError, "return controls input drift"):
                p.return_controls_candidate()
        finally:
            os.chdir(cwd)
