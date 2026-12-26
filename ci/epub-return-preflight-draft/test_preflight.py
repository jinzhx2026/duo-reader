"""Offline-only exact preparation and preflight/readiness regression."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import preflight as p

REPO=Path.cwd()
FILES=(
    "Config/Inbox.swift","DuoReader/CollectionStore.swift","DuoReader/PersonalShelf.swift",
    "DuoReader/ImportedBook.swift","DuoReader/PDFVolume.swift","DuoReader/LibraryView.swift",
    "DuoReader/ShelfView.swift","ci/epub-resume/position.patch","ci/epub-d09/EPUBRootTests.swift",
    "ci/epub-d09/Courier.swift","ci/epub-d09/project.yml","ci/phone_decode.swift","ci/record_shelf76.py",
)
def copy(root,name):
    target=root/name
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(REPO/name,target)

class Transform(unittest.TestCase):
    def test_exact_original_ui_and_new_stage(self):
        raw=(REPO/"ci/epub-d09/EPUBRootTests.swift").read_bytes()
        old=raw.decode(); new=p.transform_test(raw).decode()
        self.assertEqual(p.sha(new.encode()),p.TEST_POST)
        self.assertEqual(new.replace(p.STAGE,"").replace(
            '        let returnRemaining = returnStage(reader)\n'
            '        ready(reader.buttons["personal-shelf"], "epub-return-shelf", timeout: returnRemaining)',
            '        ready(reader.buttons["personal-shelf"], "epub-return-shelf", timeout: 60)'),old)
        for token in (".tap()",".coordinate(",r"\.isHittable","paragraph(15, mayScroll: false)"):
            self.assertEqual(old.count(token),new.count(token),token)
        self.assertNotIn(".isHittable",p.STAGE)
        self.assertNotIn(".tap()",p.STAGE)
        self.assertNotIn("sleep",p.STAGE.replace("no sleeps",""))
        self.assertNotIn("debugDescription",p.STAGE)
        self.assertIn("waitForNonExistence",p.STAGE)
        self.assertIn("identifier BEGINSWITH %@ AND label == %@",p.STAGE)
        self.assertIn('format: "identifier BEGINSWITH %@ AND label == %@", "volume-", "潮汐回声"',p.STAGE)
        self.assertIn('matching(identifier: "hall-levels")',p.STAGE)
        self.assertIn("deadline - ProcessInfo.processInfo.systemUptime",p.STAGE)
        self.assertLess(new.index("let returnRemaining = returnStage(reader)"),new.index('"epub-return-shelf"'))
        with self.assertRaisesRegex(RuntimeError,"original test drift"):
            p.transform_test(raw+b"\n")

    def test_actual_prepared_uninstrumented_pair(self):
        spec=importlib.util.spec_from_file_location("epub_d09",REPO/"ci/epub-d09/epub_d09.py")
        mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in FILES+(str(p.HELPER),):
                copy(root,name)
            (root/"DuoReaderUITests").mkdir()
            (root/"ci/d09/Donor").mkdir(parents=True)
            try:
                os.chdir(root)
                mod.prepare(combined=True,resume=True)
                mod.prepare_hevc_capture()
            finally:
                os.chdir(REPO)
            self.assertEqual(p.sha((root/"ci/phone_decode.swift").read_bytes()),p.SOURCE_SHA)
            product={n:p.sha((root/n).read_bytes()) for n in FILES if n.startswith("DuoReader/")}
            self.assertEqual(product["DuoReader/LibraryView.swift"],"ef38ab7638927050b63436d6db3207f5f66e6d17d084df5bd2dbd55a9a760869")
            self.assertEqual(product["DuoReader/ShelfView.swift"],"1c8fb9ea5d63ea7a702bafbbd38866579618d8de9e4b6c0d3a384ff5717b9cb8")
            p.prepare_test(root)
            self.assertEqual(p.sha((root/p.TEST).read_bytes()),p.TEST_POST)
            self.assertEqual(product,{n:p.sha((root/n).read_bytes()) for n in product})
            for n in ("DuoReader/LibraryView.swift","DuoReader/ShelfView.swift",str(p.TEST)):
                self.assertNotIn("D09ReturnAX",(root/n).read_text())
                self.assertNotIn("-d09-return-ax",(root/n).read_text())

    def test_exact_runner_transform_and_original_validate(self):
        original=(REPO/p.RUNNER).read_bytes()
        data=p.transform_runner(original);body=data.decode()
        self.assertEqual(p.sha(data),p.RUNNER_POST)
        subprocess.run(["bash","-n"],input=data,check=True)
        ordered=("epub_d09.py capture-hevc","preflight.py prepare-test","xcodebuild -version",
                 "preflight.py compile","PHONE_UDID=$(python3","retry_list=True",
                 'epub_d09.py record "$1"','epub_d09.py "collect$suffix"',
                 'xcrun xcresulttool','test "$rc" = 0',"preflight.py decode",
                 "epub_d09.py validate-resume-hevc","preflight.py verify-log")
        at=0
        for step in ordered: at=body.index(step,at)+len(step)
        self.assertNotIn("observe.py",body)
        self.assertNotIn("swiftc",body)
        self.assertIn('["bash",str(runner),"--resume-hevc"]',Path(p.__file__).read_text())
        self.assertIn('"ci/d09_original_gate.py","--case",CASE',Path(p.__file__).read_text())
        with self.assertRaisesRegex(RuntimeError,"shared EPUB runner drift"):
            p.transform_runner(original+b"\n")

class Binding(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root=Path(temp.name); self.folder=self.root/"fresh";self.folder.mkdir(mode=0o700)
        copy(self.root,str(p.HELPER))
        self.d=p.decoder_helper(self.root)
        src=self.root/self.d.SOURCE; src.parent.mkdir(exist_ok=True)
        text=(REPO/self.d.SOURCE).read_text().replace('["01-categories", "02-tools"]','["01-export", "02-import"]')
        src.write_text(text.replace("kCVPixelFormatType_32BGRA","kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange"))
        tool=self.root/self.d.TOOLCHAIN; tool.parent.mkdir()
        tool.write_text("\n".join(self.d.TOOLCHAIN_LINES)+"\n")
        env=patch.dict(os.environ,{self.d.ENV:str(self.folder)});env.start();self.addCleanup(env.stop)
    def compile_stub(self, command, cwd,timeout):
        self.assertEqual(command,["xcrun","swiftc","-O",str(self.d.SOURCE),"-o",str(self.folder/"decode")])
        self.assertEqual(cwd,self.root);self.assertEqual(timeout,300)
        binary=Path(command[-1]);binary.write_bytes(b"fixture, not real decoder");binary.chmod(0o700)
    def decode_stub(self, command,cwd,stdout,check,timeout):
        self.assertEqual(command,[str(self.folder/"decode")]);self.assertEqual(cwd,self.root)
        self.assertTrue(check);self.assertEqual(timeout,420);stdout.write(b"fixture decoder stdout, not evidence")
    def rows(self,receipt):
        data=json.dumps(receipt)
        return ["D09 DECODER_PREFLIGHT_BEGIN","D09 DECODER_PREFLIGHT_OK "+data]+[
            f"D09 {stage} {i+10}.0" for i,stage in enumerate(p.STAGES)]+["D09 PREFLIGHT_DECODER_EXECUTED "+data]
    def test_binding_sequence_and_drift(self):
        receipt=self.d.compile_decoder(self.root,self.folder,self.compile_stub)
        self.d.decode_originals(self.root,self.folder,self.decode_stub)
        self.assertEqual((self.root/"citation-proof/pts.txt").read_bytes(),b"fixture decoder stdout, not evidence")
        log=self.root/"citation-proof/run.log";rows=self.rows(receipt)
        log.write_text("\n".join(rows)+"\n");p.verify_log(self.root)
        for invalid in (rows[1:],rows+[rows[1]],rows[:-1],rows[:6]+rows[7:],
                        [rows[0],rows[2],rows[1],*rows[3:]],
                        rows[:-1]+["D09 PREFLIGHT_DECODER_EXECUTED "+json.dumps(dict(receipt,binary_sha256="0"*64))]):
            log.write_text("\n".join(invalid)+"\n")
            with self.assertRaises(RuntimeError):p.verify_log(self.root)
        log.write_text("\n".join(rows)+"\n")
        with (self.folder/"decode").open("ab") as f:f.write(b"drift")
        with self.assertRaisesRegex(RuntimeError,"binding mismatch"):p.verify_log(self.root)
        with self.assertRaises(RuntimeError):self.d.decode_originals(self.root,self.folder,self.decode_stub)

if __name__=="__main__": unittest.main()
