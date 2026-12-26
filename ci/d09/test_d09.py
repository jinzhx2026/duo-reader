import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import d09

class D09Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data=Path(self.tmp.name)
        self.collection=self.data/"Library/Application Support/Collection"
        self.collection.mkdir(parents=True)
        self.markers=self.data/"tmp"
        self.markers.mkdir()
        self.file=self.collection/(d09.DIGEST+".txt")
        self.file.write_bytes(d09.EXPECTED)
        self.selection=self.markers/"d09-selected"
        self.selection.write_bytes(b"single-match")
        self.index=self.collection/"index.json"
        self.row=dict(id=d09.DIGEST,title="OrbitHarbor",file=self.file.name)
        self.index.write_text(json.dumps({"volumes":[self.row]}))
        self.proof=self.data/"proof"
        self.proof.mkdir()

    def flags(self):
        return d09.library(self.data)

    def test_original_byte_and_catalog_identity(self):
        self.assertTrue(all(self.flags().values()))
        self.file.write_bytes(b"x"+d09.EXPECTED[1:])
        self.assertFalse(self.flags()["byte_match"])

    def test_missing_selection_independent_of_byte_match(self):
        self.selection.unlink()
        self.assertEqual(self.flags(),dict(callback=False,byte_match=True,catalog=True))

    def test_duplicates_by_title_or_id_are_rejected(self):
        for extra in (dict(self.row,id="different"),dict(self.row,title="different")):
            self.index.write_text(json.dumps({"volumes":[self.row,extra]}))
            self.assertFalse(self.flags()["catalog"])

    def test_duplicate_json_key_rejected(self):
        self.index.write_text('{"volumes":[],"volumes":'+json.dumps([self.row])+'}')
        self.assertFalse(self.flags()["catalog"])

    def test_bad_catalog_schema_and_source(self):
        for row in ({"id":d09.DIGEST},dict(self.row,source="https://example.test"),dict(self.row,file="other.txt")):
            self.index.write_text(json.dumps({"volumes":[row]}))
            self.assertFalse(self.flags()["catalog"])

    def test_linked_callback_or_content_rejected(self):
        for path, flag in ((self.selection,"callback"),(self.file,"byte_match"),(self.index,"catalog")):
            target=path.with_name(path.name+".target")
            path.rename(target)
            path.symlink_to(target)
            self.assertFalse(self.flags()[flag])
            path.unlink()
            target.rename(path)
        os.link(self.file,self.file.with_name("linked.txt"))
        self.assertFalse(self.flags()["byte_match"])

    def test_lifecycle_requires_actual_marker(self):
        marker=self.markers/"d09-handoff"
        marker.write_bytes(b"unexpected")
        self.assertFalse(d09.lifecycle_marker(marker))
        marker.write_bytes(b"\x01")
        self.assertTrue(d09.lifecycle_marker(marker))

    def write_json(self,name,obj):
        (self.proof/name).write_text(json.dumps(obj))

    def complete(self):
        checks=dict(callback=True,byte_match=True,catalog=True,
                    lifecycle=dict(handoff=True,created=True,cancelled=False,dismissed=True,selected=True))
        self.write_json("checks.json",checks)
        self.write_json("summary.json",dict(result="Passed",totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0))
        self.write_json("phone.json",dict(case=d09.CASE,runtime="com.apple.CoreSimulator.SimRuntime.iOS-27-3",
            ios="27.3",model="iPhone18,3",kind="com.apple.CoreSimulator.SimDeviceType.iPhone-17",state="Booted"))
        events=[]
        for clip in d09.CLIPS:
            raw=clip.encode()
            (self.proof/(clip+".mp4")).write_bytes(raw)
            for phase in ("request","ready","released","result","stop","original"):
                events.append(dict(clip=clip,phase=phase,sha256=hashlib.sha256(raw).hexdigest()))
        (self.proof/"clips.jsonl").write_text("\n".join(json.dumps(e) for e in events))
        (self.proof/"pts.txt").write_text("\n".join("DECODED "+clip+" synthetic" for clip in d09.CLIPS))
        return checks

    def validate(self):
        with patch.object(d09,"OUT",self.proof):
            d09.validate()

    def test_complete_synthetic_acceptance_and_failed_callback(self):
        checks=self.complete()
        self.validate()
        checks["callback"]=False
        self.write_json("checks.json",checks)
        with self.assertRaises(RuntimeError): self.validate()

    def test_truthy_marker_and_cancelled_are_not_valid(self):
        for key,value in (("selected",1),("cancelled",True)):
            checks=self.complete()
            checks["lifecycle"][key]=value
            self.write_json("checks.json",checks)
            with self.assertRaises(RuntimeError): self.validate()

    def test_wrong_runtime_and_more_than_one_test_rejected(self):
        self.complete()
        phone=json.loads((self.proof/"phone.json").read_text())
        phone["ios"]="27.2"
        self.write_json("phone.json",phone)
        with self.assertRaises(RuntimeError): self.validate()
        self.complete()
        self.write_json("summary.json",dict(result="Passed",totalTestCount=2,passedTests=1,failedTests=0))
        with self.assertRaises(RuntimeError): self.validate()

    def test_linked_movie_rejected(self):
        self.complete()
        movie=self.proof/(d09.CLIPS[0]+".mp4")
        target=movie.with_name("alias.mp4")
        movie.rename(target)
        movie.symlink_to(target)
        with self.assertRaises(OSError): self.validate()

    def test_wrong_digest_or_unexpected_clip_rejected(self):
        self.complete()
        (self.proof/(d09.CLIPS[0]+".mp4")).write_bytes(b"changed")
        with self.assertRaises(RuntimeError): self.validate()
        self.complete()
        with (self.proof/"clips.jsonl").open("a") as f:
            f.write("\n"+json.dumps(dict(clip="unrelated",phase="original")))
        with self.assertRaises(RuntimeError): self.validate()

    def test_hevc_requires_codec_and_monotonic_pts(self):
        self.complete()
        with patch.object(d09, "OUT", self.proof):
            with self.assertRaisesRegex(RuntimeError, "HEVC recorder"):
                d09.validate(hevc=True)
            path = self.proof / "clips.jsonl"
            rows = [json.loads(row) for row in path.read_text().splitlines()]
            for row in rows:
                if row["phase"] == "request":
                    row["codec"] = "hevc"
            path.write_text("\n".join(json.dumps(r) for r in rows))
            d09.validate(hevc=True)
            with (self.proof / "pts.txt").open("a") as stream:
                stream.write("\nNon-increasing PTS 02-import 12 10\n")
            with self.assertRaisesRegex(RuntimeError, "non-increasing PTS"):
                d09.validate(hevc=True)


if __name__=="__main__":
    unittest.main()
