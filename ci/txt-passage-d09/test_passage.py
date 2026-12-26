import json
import plistlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import passage as p
import d09


class PassageTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.data = Path(t.name)
        self.collection = self.data / "Library/Application Support/Collection"
        self.collection.mkdir(parents=True)
        self.tmp = self.data / "tmp"
        self.tmp.mkdir()
        self.prefs = self.data / "Library/Preferences/com.jin.duoreader.plist"
        self.prefs.parent.mkdir()
        file = self.collection / (d09.DIGEST + ".txt")
        file.write_bytes(d09.EXPECTED)
        self.row = dict(id=d09.DIGEST, title="OrbitHarbor", file=file.name, source=None)
        self.index = self.collection / "index.json"
        self.index.write_text(json.dumps(dict(volumes=[self.row])))
        (self.tmp / "d09-selected").write_bytes(b"single-match")
        self.record = dict(page=1, paragraphCount=2, annotations={"1": dict(
            text=p.NOTE, quote=p.QUOTE, capturedRevision=p.REVISION, important=False)})
        self.write_prefs()
        self.proof = self.data / "proof"
        self.proof.mkdir()

    def write_prefs(self, anchor=1, key=p.KEY):
        self.prefs.write_bytes(plistlib.dumps({
            key: json.dumps(self.record).encode(), key + ".paragraph": anchor}))

    def test_correct_import_and_exact_source_note(self):
        self.assertTrue(all(p.library(self.data).values()))

    def test_other_volume_or_paragraph_not_proof(self):
        self.write_prefs(key="owned.not-the-import")
        self.assertFalse(p.library(self.data)["source_position"])
        self.assertFalse(p.library(self.data)["persisted_annotation"])
        self.record["annotations"]["0"] = self.record["annotations"].pop("1")
        self.write_prefs()
        self.assertFalse(p.library(self.data)["persisted_annotation"])

    def test_wrong_anchor_count_and_annotation_revision_quote_rejected(self):
        self.write_prefs(anchor=0)
        self.assertFalse(p.library(self.data)["source_position"])
        self.record["paragraphCount"] = 3
        self.write_prefs()
        self.assertFalse(p.library(self.data)["source_position"])
        note = self.record["annotations"]["1"]
        for key, bad in (("quote", "木船绕过浅滩"), ("capturedRevision", "wrong"), ("text", ""), ("important", True)):
            old = note[key]
            note[key] = bad
            self.write_prefs()
            self.assertFalse(p.library(self.data)["persisted_annotation"], key)
            note[key] = old

    def test_no_extra_books_and_no_linked_preferences(self):
        self.index.write_text(json.dumps(dict(volumes=[self.row, dict(self.row, id="other", title="other")])))
        self.assertFalse(p.library(self.data)["fresh_catalog"])
        target = self.prefs.with_name("target.plist")
        self.prefs.rename(target)
        self.prefs.symlink_to(target)
        self.assertFalse(p.library(self.data)["source_position"])

    def test_checked_events_and_case_are_not_optional(self):
        checks = dict(p.library(self.data), lifecycle=dict(handoff=True, created=True,
            cancelled=False, dismissed=True, selected=True))
        def write(name, obj):
            (self.proof / name).write_text(json.dumps(obj))
        write("checks.json", checks)
        write("summary.json", dict(result="Passed", totalTestCount=1, passedTests=1,
                                    failedTests=0, skippedTests=0))
        phone = dict(case=p.CASE, runtime="com.apple.CoreSimulator.SimRuntime.iOS-27-3", ios="27.3",
                     model="iPhone18,3", kind="com.apple.CoreSimulator.SimDeviceType.iPhone-17", state="Booted")
        write("phone.json", phone)
        rows = []
        import hashlib
        for name in d09.CLIPS:
            movie = name.encode()
            (self.proof / (name + ".mp4")).write_bytes(movie)
            for phase in ("request", "ready", "released", "result", "stop", "original"):
                rows.append(dict(phase=phase, clip=name, codec="hevc", sha256=hashlib.sha256(movie).hexdigest()))
        (self.proof / "clips.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
        (self.proof / "pts.txt").write_text("\n".join("DECODED " + name + " synthetic" for name in d09.CLIPS))
        log = self.proof / "run.log"
        def marks(events):
            log.write_text("\n".join("D09 " + event + " 123" for event in events))
        marks(p.MARKS)
        with patch.object(p, "OUT", self.proof), patch.object(d09, "OUT", self.proof):
            p.validate()
            marks(p.MARKS[:-1])
            with self.assertRaisesRegex(RuntimeError, "missing or reordered"): p.validate()
            marks(p.MARKS)
            phone["case"] = d09.CASE
            write("phone.json", phone)
            with self.assertRaisesRegex(RuntimeError, "wrong device or case"): p.validate()
            phone["case"] = p.CASE
            write("phone.json", phone)
            checks["persisted_annotation"] = False
            write("checks.json", checks)
            with self.assertRaises(RuntimeError): p.validate()

    def test_real_ui_route_not_seeded(self):
        s = Path(__file__).with_name("FilesPassageTests.swift").read_text()
        for item in ("-passageUI", "launchArguments", "Tap(owned", "tap(owned,", "setValue(", "UIPasteboard"):
            self.assertNotIn(item, s)
        self.assertIn('XCTAssertEqual(allHits.count, 0)', s)
        self.assertIn('XCTAssertEqual(field.value as? String, phrase', s)
        self.assertIn('XCTAssertEqual(allHits.count, 1', s)
        self.assertIn('["passage-hit-1"]', s)
        self.assertIn('["passage-original-1"]', s)
        self.assertIn('["owned-ink-1"]', s)
        self.assertIn('tap(reader.buttons["passage-read"]', s)
        self.assertIn('ink.doubleTap()', s)
        self.assertIn('tap(reader.buttons["note-save"]', s)
        self.assertEqual(s.count(".coordinate("), 1, "Only original proven cold launch gesture is allowed")


if __name__ == "__main__":
    unittest.main()
