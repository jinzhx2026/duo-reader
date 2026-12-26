import unittest
from pathlib import Path
import modal_note as m
class Tests(unittest.TestCase):
    def source(self):return m.root_ready.mutate((m.CI/"txt-passage-d09/FilesPassageTests.swift").read_text())
    def test_exact_only_two_quote_calls_and_one_helper(self):
        m.verify_inputs();before=self.source();after=m.mutate(before)
        self.assertEqual(m.sha(after.encode()),m.POST)
        helper=Path(m.__file__).with_name("modal_quote.swift.txt").read_text()
        self.assertEqual(after.count(helper),1)
        restored=after.replace(helper,"",1).replace('        verifyModalQuote(reader, source, "note-modal-quote-verified")','        let quote = reader.staticTexts.matching(NSPredicate(format: "label == %@", source))\n        ready(quote.firstMatch, "note-exact-quote")',1).replace('        verifyModalQuote(reader, source, "note-modal-quote-reopened")','        ready(quote.firstMatch, "note-exact-quote")',1)
        self.assertEqual(restored,before)
        self.assertIn('label == %@ AND NOT (identifier BEGINSWITH %@)',helper)
        self.assertIn('XCTAssertEqual(matches.count, 1',helper)
        self.assertIn('ready(quote, stage)',helper)
        self.assertIn('XCTAssertEqual(quote.label, source)',helper)
        self.assertIn('XCTAssertFalse(quote.identifier.hasPrefix("owned-ink-"))',helper)
        self.assertIn('reader.navigationBars["我的笔记"]',helper)
        self.assertNotIn('coordinate(',helper);self.assertNotIn('swipe',helper)
        self.assertIn('tap(reader.buttons["note-save"], "note-save")',after)
        self.assertIn('XCTAssertEqual(editor.value as? String, message)',after)
    def test_wrong_target_source_rejected(self):
        for bad in (self.source()+"\n",self.source().replace("testExportPickSearchAndRead","wrongCase")):
            with self.assertRaises(RuntimeError):m.mutate(bad)
    def test_selector_negative_model_only(self):
        # Model the exact predicate/cardinality/visibility contract seen in
        # the actual log. Not a native XCUI evaluation.
        original="木船绕过浅滩，驶向灯塔。"
        underlying=(original,"owned-ink-1",False)
        modal=(original,"",True)
        def accepts(rows):
            hits=[row for row in rows if row[0]==original and not row[1].startswith("owned-ink-")]
            return len(hits)==1 and hits[0][2] is True
        self.assertTrue(accepts([underlying,modal]))
        self.assertFalse(accepts([underlying]))
        self.assertFalse(accepts([underlying,("wrong quote","",True)]))
        self.assertFalse(accepts([underlying,modal,modal]))
        self.assertFalse(accepts([underlying,(original,"",False)]))
        self.assertFalse(accepts([(original,"owned-ink-1",True)]))
    def test_both_actual_modal_events_required_in_order(self):
        prefix="TXT_NOTE_MODAL_EXPERIMENT "+m.EXPERIMENT+" "+m.POST+"\n"
        marks=("source-reader-verified","note-modal-quote-verified","note-type","note-save","note-modal-quote-reopened","note-close","note-and-reader-verified")
        log=prefix+"".join("D09 "+x+" 100.0\n" for x in marks)
        m.validate_log(log)
        for old,new in ((m.POST,"wrong"),("note-modal-quote-verified","owned-ink-1"),("note-modal-quote-reopened","note-exact-quote"),("note-save","note-skipped")):
            with self.assertRaises(RuntimeError):m.validate_log(log.replace(old,new))
        with self.assertRaises(RuntimeError):m.validate_log(log+"D09 note-modal-quote-verified 101\n")
        with self.assertRaises(RuntimeError):m.validate_log(log.replace("D09 note-modal-quote-reopened 100.0\n","")+"D09 note-modal-quote-reopened 101\n")
    def test_runner_only_prepare_and_additive_validate(self):
        old=m.root_ready.emit_run()
        self.assertEqual(m.emit_run(),old.replace("ci/txt-passage-root-draft/root_ready.py prepare","ci/txt-note-modal-draft/modal_note.py prepare").replace("ci/txt-passage-root-draft/root_ready.py validate","ci/txt-note-modal-draft/modal_note.py validate"))
if __name__=="__main__":unittest.main()
