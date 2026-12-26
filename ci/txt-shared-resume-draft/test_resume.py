from pathlib import Path
import json,plistlib,tempfile,unittest
from unittest.mock import patch
import resume as r
import root_ready as root
import passage,d09
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.data=Path(self.tmp.name)
        collection=self.data/"Library/Application Support/Collection";collection.mkdir(parents=True)
        self.markers=self.data/"tmp";self.markers.mkdir()
        self.prefs=self.data/"Library/Preferences/com.jin.duoreader.plist";self.prefs.parent.mkdir()
        file=collection/(d09.DIGEST+".txt");file.write_bytes(d09.EXPECTED)
        (collection/"index.json").write_text(json.dumps({"volumes":[dict(id=d09.DIGEST,title="OrbitHarbor",file=file.name,source=None)]}))
        (self.markers/"d09-selected").write_bytes(b"single-match")
        self.record=dict(page=1,paragraphCount=2,annotations={"1":dict(text=passage.NOTE,quote=passage.QUOTE,capturedRevision=passage.REVISION,important=False)})
        self.prefs.write_bytes(plistlib.dumps({passage.KEY:json.dumps(self.record).encode(),passage.KEY+".paragraph":1}))
        self.close=self.markers/"d09-epub-close-anchor";self.restored=self.markers/"d09-epub-restored-anchor"
    def test_exact_mutation_retains_all_existing_real_Assertions(self):
        r.verify_inputs()
        base=root.mutate((r.CI/"txt-passage-d09/FilesPassageTests.swift").read_text())
        generated=r.mutate(base)
        self.assertEqual(r.sha(generated.encode()),r.TEST_SHA)
        add=generated[len(base.split('        try signal("02-import", "end")')[0]):]
        self.assertIn('tap(reader.buttons["owned-close"], "resume-close")',add)
        self.assertIn('tap(reopened, "resume-reopen")',add)
        self.assertIn('XCTAssertEqual(restored.label, source)',add)
        self.assertNotIn('swipe',add)
        self.assertNotIn('passage-read',add)
        self.assertNotIn('coordinate(',add)
        with self.assertRaises(RuntimeError):r.mutate(base+"\n")
    def test_actual_state_markers_second_and_no_replay(self):
        self.close.write_bytes(b"\x01");r.check_state(self.data,True)
        self.restored.write_bytes(b"\x01");r.check_state(self.data,False)
        with self.assertRaises(RuntimeError):r.check_state(self.data,True)
        for bad in (b"\x00",b"\x02",b"\x01\x01"):
            self.restored.write_bytes(bad)
            with self.assertRaises((RuntimeError,OSError)):r.check_state(self.data,False)
    def test_missing_or_wrong_anchor_and_revision_fails(self):
        with self.assertRaises((RuntimeError,OSError)):r.check_state(self.data,True)
        self.close.write_bytes(b"\x00")
        with self.assertRaises(RuntimeError):r.check_state(self.data,True)
        self.close.write_bytes(b"\x01")
        self.record["annotations"]["1"]["capturedRevision"]="wrong"
        self.prefs.write_bytes(plistlib.dumps({passage.KEY:json.dumps(self.record).encode(),passage.KEY+".paragraph":1}))
        with self.assertRaises(RuntimeError):r.check_state(self.data,True)
    def test_exact_logs_and_true_order(self):
        log="\n".join(["TXT_RESUME_EXPERIMENT "+r.EXPERIMENT+" "+r.TEST_SHA+" "+r.SHELF_SHA,"D09 note-and-reader-verified 1","D09 resume-close 2","D09 resume-closed 3","TXT_RESUME_CLOSE_RECEIPT 1 no-restored-marker","D09 resume-inventory 4","D09 resume-reopen 5","D09 resume-second-original-no-scroll 6","TXT_RESUME_FINAL_RECEIPT 1 1"])
        r.validate_log(log)
        for old,new in ((r.EXPERIMENT,"old"),("resume-reopen","direct-source-redirection"),("no-restored-marker","replayed"),("FINAL_RECEIPT 1 1","FINAL_RECEIPT 1 0")):
            with self.assertRaises(RuntimeError):r.validate_log(log.replace(old,new))
    def test_host_actual_ack_only_after_valid_closed_state(self):
        import record_shelf76 as recorder
        signals=self.data/"signals";signals.mkdir()
        closed=signals/"02-import.closed";closed.write_text("101")
        end=signals/"02-import.end";end.write_text("102")
        self.close.write_bytes(b"\x01")
        def wait(test,folder,pattern,since):return signals/pattern
        def record(bundle):self.assertEqual(recorder.wait_for(None,signals,"02-import.end",100),end)
        with patch.object(recorder,"wait_for",side_effect=wait),patch.object(d09,"record",side_effect=record),patch.object(r.share_native,"container",return_value=self.data):
            r.record("offline")
        ack=closed.with_name(closed.name+".ack");self.assertTrue(ack.exists());ack.unlink()
        self.restored.write_bytes(b"\x01")
        with patch.object(recorder,"wait_for",side_effect=wait),patch.object(d09,"record",side_effect=record),patch.object(r.share_native,"container",return_value=self.data):
            with self.assertRaises(RuntimeError):r.record("offline")
        self.assertFalse(ack.exists())
if __name__=="__main__":unittest.main()
