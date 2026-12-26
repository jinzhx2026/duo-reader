"""Offline exact PDF preparation and observer regression."""
import hashlib
import importlib.util
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
REPO=Path.cwd().resolve()
sys.path.insert(0,str(REPO/"ci/epub-return-controls"))
sys.path.insert(0,str(HERE))
import observe_return as observer

FILES=("Config/Inbox.swift","DuoReader/CollectionStore.swift","DuoReader/PersonalShelf.swift",
       "DuoReader/ImportedBook.swift","DuoReader/PDFVolume.swift",observer.LIB,observer.SHELF,
       "ci/pdf-dual-d09/PDFDualRootTests.swift","ci/pdf-dual-d09/Courier.swift",
       "ci/pdf-dual-d09/project.yml","ci/pdf-d09/HarborMixed.pdf",
       "ci/pdf-sdk273/Harbor-text.pdf.b64","ci/phone_decode.swift","ci/record_shelf76.py")
POST={"DuoReader/LibraryView.swift":"0152f8ac8230e35aabbb34861ad05490f33907b0b57e7dec64abf150df24f8ac",
      "DuoReader/ShelfView.swift":"642089f3e922df30de2b3bce878f706a5ee6652707cc7189032bdbcd3e18ad4b",
      observer.TEST:"0d315d8cc31faf576f99a2e3158e5522f098b414088a2604d8eea9888938d90b"}

class ObservePDF(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location("pdf_dual",REPO/"ci/pdf-dual-d09/pdf_dual_d09.py")
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for file in FILES:
                path=root/file;path.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(REPO/file,path)
            (root/"DuoReaderUITests").mkdir()
            (root/"ci/d09/Donor").mkdir(parents=True)
            try:
                os.chdir(root);module.prepare()
                cls.inputs={name:Path(name).read_text() for name in observer.INPUT}
            finally:os.chdir(REPO)

    def test_exact_transform(self):
        outputs=observer.transform(self.inputs)
        self.assertEqual(set(outputs),set(observer.INPUT))
        self.assertEqual({k:observer.digest(v) for k,v in outputs.items()},POST)
        self.assertEqual(outputs,observer.transform(self.inputs))
        for path in self.inputs:
            bad=dict(self.inputs);bad[path]+="\n"
            with self.assertRaisesRegex(RuntimeError,"input digest drift"):observer.transform(bad)
        with self.assertRaisesRegex(RuntimeError,"path set drift"):observer.transform({})

    def test_original_assertions_and_native_taps_unchanged(self):
        before=self.inputs[observer.TEST];after=observer.transform(self.inputs)[observer.TEST]
        for term in ("XCTAssertTrue(", "XCTAssertFalse(", "XCTAssertEqual(", "XCTFail(",
                     ".isHittable", ".tap()", ".coordinate(", 'mark("dual-', "flowing(",
                     "original(", "closeToInventory("):
            self.assertGreater(before.count(term),0)
            self.assertEqual(before.count(term),after.count(term),term)
        for label in ('closeToInventory("a")','closeToInventory("b")',
                      'closeToInventory("a-original")','closeToInventory("b-reopen")'):
            self.assertIn(label,after)
        self.assertIn('self.auditReturnAX(reader, "return-" + label)',after)
        self.assertLess(after.index("diagnostic?()"),after.index("item.wait(for: \\.isHittable"))
        self.assertIn('D09 AX_PDF end',after)
        self.assertIn("events.count < 192",observer.transform(self.inputs)[observer.LIB])
        self.assertIn('D09ReturnAX.record("owned-close-callback")',observer.transform(self.inputs)[observer.SHELF])

    def test_audit_parser_bounds_and_drift(self):
        good=b"42\t1.0\t1700000000.0\treturning\n42\t1.1\t1700000000.1\tinner-gate ready=true returning=false reading=false"
        self.assertEqual(len(observer.parse_audit(good)),2)
        rows=b"42\t1.0\t1700000000.0\treturning\n"*192
        self.assertEqual(len(observer.parse_audit(rows)),192)
        for bad in (b"",b"x"*(observer.MAX_BYTES+1),rows+b"42\t1.0\t1700000000.0\treturning\n",
                    good.replace(b"42\t1.1",b"43\t1.1"),good.replace(b"1.1\t",b"0.9\t"),
                    good.replace(b"1.1\t",b"nan\t"),good.replace(b"returning\n",b"unknown\n"),
                    good.replace(b"1700000000.1",b"1699999999.1")):
            with self.assertRaises((RuntimeError,ValueError)):observer.parse_audit(bad)

if __name__=="__main__":unittest.main()
