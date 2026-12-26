"""Offline exact-source and metadata-only AVC ledger tests; never native UI."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"duo-files-picker-draft"))
import h264_prepare as h
from test_picker_prepare import clone_minimal,files,ROOT

TEST=Path("DuoReaderUITests/FilesRootTests.swift")
DRAFT="ci/duo-files-h264-draft"


class H264Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder=tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.hevc=Path(folder.name)/"hevc"
        cls.h264=Path(folder.name)/"h264"
        for root in (cls.hevc,cls.h264):
            clone_minimal(root)
            shutil.copytree(ROOT/DRAFT,root/DRAFT)
            shutil.copytree(ROOT/"ci/receipt",root/"ci/receipt")
        sp.run([sys.executable,"-I","-B","ci/duo-files-picker-draft/picker_prepare.py","prepare"],cwd=cls.hevc,check=True)
        sp.run([sys.executable,"-I","-B",DRAFT+"/h264_prepare.py","prepare"],cwd=cls.h264,check=True)

    def test_exact_three_changed_files_and_identical_native_ui(self):
        a,b=files(self.hevc),files(self.h264)
        self.assertEqual(set(a),set(b))
        self.assertEqual({path for path in a if a[path]!=b[path]},set(h.REVIEWED))
        self.assertEqual(a[str(TEST)],h.UI_SHA)
        self.assertEqual(b[str(TEST)],h.UI_SHA)
        for path,sha in h.REVIEWED.items():
            self.assertEqual(a[path],sha);self.assertEqual(b[path],h.POST[path])

    def test_explicit_native_capture_and_decoder_codec(self):
        recorder=(self.h264/h.RECORDER).read_text()
        self.assertIn('"recordVideo", "--display=" + screen, "--codec=h264", str(movie)',recorder)
        self.assertIn('codec="h264", runner=float(start.read_text())',recorder)
        self.assertNotIn('--codec=hevc',recorder)
        decoder=(self.h264/h.DECODER).read_text()
        self.assertIn('CMFormatDescriptionGetMediaSubType(format) == kCMVideoCodecType_H264',decoder)
        self.assertIn('phone.captureCodec == "h264", phone.captureExperiment == "duo-picker-h264-v1"',decoder)
        self.assertIn('kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange',decoder)
        self.assertIn('reader.status == .completed, count > 1',decoder)
        self.assertIn('CMSampleBufferGetPresentationTimeStamp(sample)',decoder)
        self.assertIn('CVPixelBufferGetWidth(image), CVPixelBufferGetHeight(image)] == phone.pixels',decoder)
        self.assertIn('Non-increasing PTS',decoder)
        gate=(self.h264/h.VALIDATOR).read_text()
        self.assertIn('raw_table.verify(out/(name+".mp4"),spans[name]["stamps"],PIXELS,hevc=False)',gate)
        self.assertIn('original["codec"] in ("avc1","avc3")',gate)
        self.assertIn('captureCodec="h264",captureExperiment="duo-picker-h264-v1"',gate)
        self.assertIn('check_summary(',gate);self.assertIn('check_marks(',gate)

    def test_exact_driver_only_prepare_and_codec_block_name(self):
        before=(ROOT/"ci/duo-files-picker-draft/run.sh").read_text()
        actual=(ROOT/DRAFT/"run.sh").read_text()
        self.assertEqual(actual.replace(DRAFT+"/h264_prepare.py prepare",
                        "ci/duo-files-picker-draft/picker_prepare.py prepare").replace("DECODE_H264","DECODE_HEVC"),before)
        sp.run(["bash","-n",str(ROOT/DRAFT/"run.sh")],check=True)

    def test_repeat_or_source_drift_rejected_without_partial_changes(self):
        before=files(self.h264)
        with self.assertRaises(RuntimeError):h.apply(self.h264)
        self.assertEqual(files(self.h264),before)
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for path in h.REVIEWED:
                target=root/path;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(self.hevc/path,target)
            target=root/TEST;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(self.hevc/TEST,target)
            drift=root/h.DECODER;drift.write_bytes(drift.read_bytes()+b"\n")
            before=files(root)
            with self.assertRaises(RuntimeError):h.apply(root)
            self.assertEqual(files(root),before)

    def fixture_mode(self,mode):
        raw=r'''import io,json,os,sys,tempfile,tarfile
from pathlib import Path
sys.path.insert(0,"ci/duo-files-d09")
import duo_files as closed
from test_duo_files import ReceiptTests
from test_sample_table import make_fixture
sys.path.insert(0,"ci/d09")
import seal
sys.path.insert(0,"ci/receipt")
import verify
mode=sys.argv[1]
with tempfile.TemporaryDirectory() as folder:
 root=Path(folder)
 fixture=ReceiptTests();fixture.path=root;fixture.generic_fixture()
 phone=json.loads((root/"phone.json").read_text())
 phone.update(captureCodec="h264",captureExperiment="duo-picker-h264-v1")
 if mode=="wrong-experiment":phone["captureExperiment"]="duo-picker-hevc-v1"
 (root/"phone.json").write_text(json.dumps(phone))
 events=[json.loads(line) for line in (root/"clips.jsonl").read_text().splitlines()]
 for name in closed.d09.CLIPS:
     path=root/(name+".mp4")
     values=[0,.25,.5] if mode!="duplicate" or name!="02-import" else [0,.25,.5,.5]
     codec=b"hvc1" if mode=="wrong-raw-codec" and name=="02-import" else b"avc1"
     make_fixture(path,values,closed.PIXELS,codec=codec)
     digest=closed.d09.movie_digest(path)
     for event in events:
         if event["clip"]!=name:continue
         if event["phase"]=="request":event["codec"]="hevc" if mode=="wrong-request" else "h264"
         if event["phase"]=="stop":event["size"]=path.stat().st_size
         if event["phase"]=="original":event["sha256"]=digest
 (root/"clips.jsonl").write_text("\n".join(json.dumps(row) for row in events))
 if mode=="omitted":
     path=root/"pts.txt"
     path.write_text(path.read_text().replace("02-import 2 0.5\n","").replace("DECODED 02-import 3","DECODED 02-import 2"))
 if mode!="pass":
     expected={"wrong-experiment":"wrong Duo device or case","wrong-request":"wrong Duo original capture",
          "wrong-raw-codec":"expected H264 original","duplicate":"duplicate original encoded","omitted":"omitted"}[mode]
     try:closed.validate(root)
     except RuntimeError as err:
         assert expected in str(err),str(err)
     else:raise AssertionError("invalid original AVC evidence accepted")
 else:
     closed.validate(root)
     # Existing D09-1 authenticated manifest contract still binds exact
     # immutable phone/clip AVC experiment identity plus run and commit.
     receipt=io.BytesIO()
     seal.pack(root,receipt,"pass","123","a"*40)
     receipt.seek(0)
     assert verify.check_bundle(receipt,"123","a"*40,verify.D09)=="pass"
     receipt.seek(0)
     with tarfile.open(fileobj=receipt,mode="r:") as archive:
         manifest=json.load(archive.extractfile("manifest.json"))
         assert manifest["run"]=="123" and manifest["commit"]=="a"*40
         for name in ("phone.json","clips.jsonl"):
             assert manifest["files"][name]["sha256"]==closed.d09.movie_digest(root/name)
         p=json.load(archive.extractfile("phone.json"))
         assert p["captureCodec"]=="h264" and p["captureExperiment"]=="duo-picker-h264-v1"
'''
        sp.run([sys.executable,"-I","-B","-",mode],input=raw.encode(),cwd=self.h264,check=True)

    def test_strict_avc_positive_and_manifest_identity(self):self.fixture_mode("pass")

    def test_wrong_original_codec_request_or_experiment_rejected(self):
        for mode in ("wrong-experiment","wrong-request","wrong-raw-codec"):
            with self.subTest(mode=mode):self.fixture_mode(mode)

    def test_duplicate_or_omitted_original_samples_rejected(self):
        for mode in ("duplicate","omitted"):
            with self.subTest(mode=mode):self.fixture_mode(mode)

    @unittest.skipUnless(os.environ.get("DUO_HEVC_RECEIPT"),"private HEVC original not provided")
    def test_authentic_older_hevc_receipt_not_relabelled(self):
        code=r'''import sys
from pathlib import Path
sys.path.insert(0,"ci/duo-files-d09")
import duo_files as closed
try:closed.validate(Path(sys.argv[1]))
except RuntimeError as err:
    assert "wrong Duo device or case" in str(err),str(err)
else:raise AssertionError("old HEVC receipt must not count as H264 experiment")
'''
        sp.run([sys.executable,"-I","-B","-",os.environ["DUO_HEVC_RECEIPT"]],input=code.encode(),cwd=self.h264,check=True)


if __name__=="__main__":unittest.main()
