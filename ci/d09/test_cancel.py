import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import d09


class CancelTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data = Path(self.tmp.name)
        self.root = self.data / "Library/Application Support/Collection"
        self.root.mkdir(parents=True)
        self.markers = self.data / "tmp"
        self.markers.mkdir()
        (self.markers / "d09-cancel-count").write_bytes(b"\x02")
        self.proof = self.data / "proof"
        self.proof.mkdir()

    def flags(self):
        return d09.cancel_library(self.data)

    def test_fresh_absent_or_empty_index_passes(self):
        self.assertTrue(all(self.flags().values()))
        (self.root / "index.json").write_text('{"volumes":[],"removed":[]}')
        (self.root / "Incoming").mkdir()
        self.assertTrue(all(self.flags().values()))

    def test_selection_marker_even_malformed_rejected(self):
        marker = self.markers / "d09-selected"
        marker.write_bytes(b"invalid")
        self.assertFalse(self.flags()["no_callback"])
        marker.unlink()
        marker.symlink_to(self.data / "missing")
        self.assertFalse(self.flags()["no_callback"])

    def test_missing_malformed_extra_or_linked_count_rejected(self):
        p = self.markers / "d09-cancel-count"
        for payload in (b"", b"\x01", b"\x03", b"\x02\x02", b"\xff"):
            p.write_bytes(payload)
            self.assertFalse(self.flags()["exactly_two_cancels"])
        p.unlink()
        self.assertFalse(self.flags()["exactly_two_cancels"])
        target = self.data / "target"
        target.write_bytes(b"\x02")
        p.symlink_to(target)
        self.assertFalse(self.flags()["exactly_two_cancels"])

    def test_persisted_and_staged_books_rejected(self):
        for suffix in (".txt", ".epub", ".PDF", ".DOCX"):
            file = self.root / (d09.DIGEST + suffix)
            file.write_bytes(d09.EXPECTED)
            self.assertFalse(self.flags()["no_books"])
            file.unlink()
        incoming = self.root / "Incoming"
        incoming.mkdir()
        (incoming / ".partial").write_bytes(b"pending")
        self.assertFalse(self.flags()["no_pending"])

    def test_catalog_rejects_hidden_import_and_bad_schema(self):
        p = self.root / "index.json"
        for content in ('{"volumes":[{}]}', '{"volumes":[],"removed":[{}]}',
                        '{"volumes":[],"volumes":[]}', '{}', '{"volumes":null}'):
            p.write_text(content)
            self.assertFalse(self.flags()["empty_catalog"])
        p.unlink()
        p.symlink_to(self.data / "missing")
        self.assertFalse(self.flags()["empty_catalog"])

    def test_missing_container_is_not_pass(self):
        self.root.rmdir()
        self.assertFalse(any(self.flags().values()))

    def complete(self):
        checks = dict(self.flags(), lifecycle=dict(handoff=True, created=True, cancelled=True,
                                                    dismissed=True, selected=False))
        for name, obj in (
            ("checks.json", checks),
            ("summary.json", dict(result="Passed", totalTestCount=1, passedTests=1, failedTests=0, skippedTests=0)),
            ("phone.json", dict(case=d09.CANCEL_CASE, runtime="com.apple.CoreSimulator.SimRuntime.iOS-27-3",
                              ios="27.3", model="iPhone18,3", kind="com.apple.CoreSimulator.SimDeviceType.iPhone-17",
                              state="Booted"))):
            (self.proof / name).write_text(json.dumps(obj))
        rows=[]
        for clip in d09.CLIPS:
            raw=clip.encode()
            (self.proof/(clip+".mp4")).write_bytes(raw)
            for phase in ("request","ready","released","result","stop","original"):
                rows.append(dict(clip=clip,phase=phase,sha256=hashlib.sha256(raw).hexdigest()))
        (self.proof/"clips.jsonl").write_text("\n".join(json.dumps(e) for e in rows))
        (self.proof/"pts.txt").write_text("\n".join("DECODED "+clip+" synthetic" for clip in d09.CLIPS))
        return checks

    def test_cancel_and_positive_contracts_are_distinct(self):
        with patch.object(d09, "OUT", self.proof):
            checks=self.complete()
            d09.validate(cancel_mode=True)
            with self.assertRaisesRegex(RuntimeError, "checks schema"):
                d09.validate()
            checks["lifecycle"]["cancelled"]=False
            (self.proof/"checks.json").write_text(json.dumps(checks))
            with self.assertRaisesRegex(RuntimeError,"cancel lifecycle"):
                d09.validate(cancel_mode=True)

    def test_cancel_case_identity_and_flags_required(self):
        with patch.object(d09,"OUT",self.proof):
            checks=self.complete()
            phone=json.loads((self.proof/"phone.json").read_text())
            phone["case"]=d09.CASE
            (self.proof/"phone.json").write_text(json.dumps(phone))
            with self.assertRaisesRegex(RuntimeError,"wrong device or case"):
                d09.validate(cancel_mode=True)
            checks["exactly_two_cancels"]=1
            with self.assertRaisesRegex(RuntimeError,"cancel storage"):
                d09.successful_cancel_checks(checks)


    def test_cancel_hevc_keeps_exact_storage_and_pts(self):
        with patch.object(d09, "OUT", self.proof):
            self.complete()
            with self.assertRaisesRegex(RuntimeError, "HEVC recorder"):
                d09.validate(cancel_mode=True, hevc=True)
            path = self.proof / "clips.jsonl"
            rows = [json.loads(row) for row in path.read_text().splitlines()]
            for row in rows:
                if row["phase"] == "request":
                    row["codec"] = "hevc"
            path.write_text("\n".join(json.dumps(r) for r in rows))
            d09.validate(cancel_mode=True, hevc=True)
            with (self.proof / "pts.txt").open("a") as stream:
                stream.write("\nNon-increasing PTS 02-import 12 10\n")
            with self.assertRaisesRegex(RuntimeError, "non-increasing PTS"):
                d09.validate(cancel_mode=True, hevc=True)


if __name__=="__main__":
    unittest.main()
