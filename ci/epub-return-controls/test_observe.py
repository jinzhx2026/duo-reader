"""Offline regression of observer against the exact combined EPUB harness."""
import hashlib
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import observe

REPO = Path.cwd().resolve()
POST = {
    observe.LIB: "7af2c4b33d2ed2a47776adacc9d44bd5850f101a5aab495a3692985f0ac353b8",
    observe.SHELF: "320fe706f1176d567f6642d1d4e875d943f4e08db25eef41e2692e1db59560be",
    observe.TEST: "86085f57ae4fed7b769a2d96f645e1703a57372f7fd70c439b16d9b40704ffd0",
}
FILES = (
    "Config/Inbox.swift", "DuoReader/CollectionStore.swift", "DuoReader/PersonalShelf.swift",
    "DuoReader/ImportedBook.swift", "DuoReader/PDFVolume.swift", observe.LIB, observe.SHELF,
    "ci/epub-resume/position.patch", "ci/epub-d09/EPUBRootTests.swift",
    "ci/epub-d09/Courier.swift", "ci/epub-d09/project.yml", "ci/phone_decode.swift",
    "ci/record_shelf76.py",
)

class ObserverTransform(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for path in FILES:
                dest = root / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(REPO / path, dest)
            (root / "DuoReaderUITests").mkdir()
            (root / "ci/d09/Donor").mkdir(parents=True)
            spec = importlib.util.spec_from_file_location("epub_d09", REPO / "ci/epub-d09/epub_d09.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            try:
                os.chdir(root)
                module.prepare(combined=True, resume=True)
                module.prepare_hevc_capture()
                cls.inputs = {name: Path(name).read_text() for name in observe.PRE}
            finally:
                os.chdir(REPO)

    def test_exact_transform_fails_on_each_drift(self):
        out = observe.transform(self.inputs)
        self.assertEqual(set(out), set(observe.PRE))
        for path, expected in POST.items():
            self.assertEqual(hashlib.sha256(out[path].encode()).hexdigest(), expected)
        self.assertEqual(out, observe.transform(self.inputs))
        for name in observe.PRE:
            bad = dict(self.inputs)
            bad[name] += "\n"
            with self.assertRaisesRegex(RuntimeError, "diagnostic input digest drift"):
                observe.transform(bad)
        with self.assertRaisesRegex(RuntimeError, "diagnostic path set drift"):
            observe.transform({})

    def test_real_ui_contract_untouched(self):
        a = self.inputs[observe.TEST]
        b = observe.transform(self.inputs)[observe.TEST]
        for token in (".isHittable", ".tap()", ".coordinate(", "paragraph(15, mayScroll: false)"):
            self.assertGreater(a.count(token), 0)
            self.assertEqual(a.count(token), b.count(token), token)
        self.assertIn('reader.launchArguments.append("-d09-return-ax")', b)
        self.assertIn('"volume-4"', b)
        self.assertIn('self.auditReturnAX(reader, "return-exists")', b)
        self.assertLess(b.index("diagnostic?()"), b.index("item.wait(for: \\.isHittable"))

class AuditParser(unittest.TestCase):
    def test_valid_and_bad_rows(self):
        good = b"42\t2.0\t1700000000.0\treturning\n42\t2.1\t1700000000.1\touter-gate splash=false opened=false opening=false closing=false"
        self.assertEqual(len(observe.parse_audit(good)), 2)
        for bad in (
            b"", b"x" * 65537, b"42\t2.0\t1\tcontrols-ready\n"*81,
            good.replace(b"42\t2.1", b"43\t2.1"),
            good.replace(b"2.1", b"1.9"),
            good.replace(b"2.1", b"nan"),
            good.replace(b"returning", b"unknown"),
            good.replace(b"42\t2.1", b"42"),
        ):
            with self.subTest(bad=bad[:24]), self.assertRaises(RuntimeError):
                observe.parse_audit(bad)

if __name__ == "__main__":
    unittest.main()
