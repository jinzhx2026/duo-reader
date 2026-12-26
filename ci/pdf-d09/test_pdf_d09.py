import hashlib
import json
from pathlib import Path
import plistlib
import tempfile
import unittest
from unittest.mock import patch
import pdf_d09 as p


class PDFReceiptTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data=Path(self.tmp.name)
        self.root=self.data/"Library/Application Support/Collection"
        self.root.mkdir(parents=True)
        self.markers=self.data/"tmp"
        self.markers.mkdir()
        self.file=self.root/(p.DIGEST+".pdf")
        self.expected=p.fixture()
        self.file.write_bytes(self.expected)
        self.marker=self.markers/"d09-selected"
        self.marker.write_bytes(b"single-match")
        self.index=self.root/"index.json"
        self.row=dict(id=p.DIGEST,title=p.TITLE,file=self.file.name)
        self.index.write_text(json.dumps({"volumes":[self.row]}))
        self.prefs=self.data/"Library/Preferences/com.jin.duoreader.plist"
        self.prefs.parent.mkdir()
        self.write_anchor(dict(page=0,reflow=False,points=22))
        self.proof=self.data/"proof"
        self.proof.mkdir()

    def write_anchor(self,anchor):
        self.prefs.write_bytes(plistlib.dumps({"owned."+p.DIGEST+".pdf-v1":json.dumps(anchor).encode()}))

    def flags(self):
        return p.library(self.data,self.expected)

    def complete(self):
        checks=dict(self.flags(),lifecycle=dict(handoff=True,created=True,cancelled=False,dismissed=True,selected=True))
        for name,obj in (
            ("checks.json",checks),
            ("summary.json",dict(result="Passed",totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0)),
            ("phone.json",dict(case=p.CASE,runtime="com.apple.CoreSimulator.SimRuntime.iOS-27-3",
                              ios="27.3",model="iPhone18,3",kind="com.apple.CoreSimulator.SimDeviceType.iPhone-17",
                              state="Booted"))):
            (self.proof/name).write_text(json.dumps(obj))
        events=[]
        for clip in p.CLIPS:
            raw=clip.encode()
            (self.proof/(clip+".mp4")).write_bytes(raw)
            for phase in ("request","ready","released","result","stop","original"):
                events.append(dict(clip=clip,phase=phase,sha256=hashlib.sha256(raw).hexdigest()))
        (self.proof/"clips.jsonl").write_text("\n".join(json.dumps(e) for e in events))
        (self.proof/"pts.txt").write_text("\n".join("DECODED "+c+" synthetic" for c in p.CLIPS))
        (self.proof/"run.log").write_text("\n".join("D09 "+m+" 1" for m in p.MARKS))
        return checks

    def test_font_control_revision_is_exact_and_rejects_drift(self):
        old = "prefix\n" + p.OLD_FONT + "\nsuffix"
        new = p.font_controls(old)
        self.assertEqual(new, "prefix\n" + p.NEW_FONT + "\nsuffix")
        self.assertIn("max(16, anchor.points - 2)", new)
        self.assertIn("min(34, anchor.points + 2)", new)
        self.assertIn('accessibilityIdentifier("pdf-increase")', new)
        self.assertIn('accessibilityIdentifier("pdf-decrease")', new)
        for v in (new, old + p.OLD_FONT, old.replace("Stepper", "Text")):
            with self.assertRaisesRegex(RuntimeError, "PDF font control drift"):
                p.font_controls(v)

    def test_complete_and_modified_pdf(self):
        self.assertTrue(all(self.flags().values()))
        self.file.write_bytes(self.expected[:-1]+b"x")
        self.assertFalse(self.flags()["byte_match"])

    def test_wrong_fixture_rejected(self):
        wrong=self.data/"wrong.pdf"
        wrong.write_bytes(self.expected[:-1]+b"x")
        with self.assertRaisesRegex(RuntimeError,"input digest"):
            p.fixture(wrong)

    def test_catalog_duplicates_recycle_or_wrong_title(self):
        for catalog in (dict(volumes=[self.row,self.row]),
                        dict(volumes=[self.row],removed=[{}]),
                        dict(volumes=[dict(self.row,title="wrong")])):
            self.index.write_text(json.dumps(catalog))
            self.assertFalse(self.flags()["catalog"])

    def test_persisted_page_mode_required(self):
        for anchor in (dict(page=2,reflow=False,points=22),dict(page=0,reflow=True,points=22),
                       dict(page=0,reflow=False,points=20),dict(page=False,reflow=False,points=22),
                       dict(page=0,reflow=False,points=22,line=1)):
            self.write_anchor(anchor)
            self.assertFalse(self.flags()["persisted_page_mode"])

    def test_linked_evidence_rejected(self):
        for path,flag in ((self.file,"byte_match"),(self.marker,"callback"),(self.prefs,"persisted_page_mode")):
            target=path.with_name(path.name+".target")
            path.rename(target)
            path.symlink_to(target)
            self.assertFalse(self.flags()[flag])
            path.unlink()
            target.rename(path)

    def test_wrong_test_or_missing_marks_fails(self):
        with patch.object(p,"OUT",self.proof):
            self.complete()
            p.validate()
            (self.proof/"run.log").write_text("D09 pdf-original-page1 1")
            with self.assertRaisesRegex(RuntimeError,"UI mark missing"):
                p.validate()
            self.complete()
            phone=json.loads((self.proof/"phone.json").read_text())
            phone["case"]=p.d09.CASE
            (self.proof/"phone.json").write_text(json.dumps(phone))
            with self.assertRaisesRegex(RuntimeError,"wrong device or case"):
                p.validate()

    def test_wrong_marks_order_and_cancelled_fail(self):
        with patch.object(p,"OUT",self.proof):
            checks=self.complete()
            (self.proof/"run.log").write_text("\n".join("D09 "+m+" 1" for m in reversed(p.MARKS)))
            with self.assertRaisesRegex(RuntimeError,"UI mark missing"):
                p.validate()
            self.complete()
            checks["lifecycle"]["cancelled"]=True
            (self.proof/"checks.json").write_text(json.dumps(checks))
            with self.assertRaisesRegex(RuntimeError,"picker lifecycle"):
                p.validate()


    def test_hevc_rejects_missing_codec_or_nonmonotonic_pts(self):
        with patch.object(p, "OUT", self.proof):
            self.complete()
            with self.assertRaisesRegex(RuntimeError, "HEVC recorder"):
                p.validate(hevc=True)
            path = self.proof / "clips.jsonl"
            rows = [json.loads(row) for row in path.read_text().splitlines()]
            for row in rows:
                if row["phase"] == "request":
                    row["codec"] = "hevc"
            path.write_text("\n".join(json.dumps(r) for r in rows))
            p.validate(hevc=True)
            with (self.proof / "pts.txt").open("a") as stream:
                stream.write("\nNon-increasing PTS 02-import 12 10\n")
            with self.assertRaisesRegex(RuntimeError, "non-increasing PTS"):
                p.validate(hevc=True)


if __name__ == "__main__":
    unittest.main()
