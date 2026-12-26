import difflib,unittest
from pathlib import Path
import root_ready as r

class TestRootReady(unittest.TestCase):
    def source(self):
        return (r.CI/"txt-passage-d09/FilesPassageTests.swift").read_text()
    def test_exact_root_and_generated_identity(self):
        r.pin_inputs()
        original=self.source()
        out=r.mutate(original)
        self.assertEqual(r.digest(out.encode()),r.GENERATED_SHA)
        self.assertIn(r.semantic_root(),out)
        self.assertIn(r.donor_save(),out)
        self.assertNotIn("private func atRoot",out)
        self.assertNotIn("root(host, stage)",out)
        self.assertEqual(out.count('guard readerRoot(host, stage) else { return }'),1)
        self.assertEqual(out.count('guard saveRoot(donor) else { return }'),1)
        self.assertEqual(out.count('func testExportPickSearchAndRead()'),1)
        self.assertIn('localStatic && !locationExists',out)
        self.assertIn('let localTitle = !foreignNavigation',out)
        self.assertIn('matches == 1',out)
        self.assertIn('On My iPhone is Empty',out)
    def test_literal_source_note_assertions_unchanged(self):
        before=self.source();after=r.mutate(before)
        anchor="        // Search immediately after the real Files selection;"
        self.assertEqual(before.split(anchor,1)[1],after.split(anchor,1)[1])
        anchor="    private func document("
        expected=before.split(anchor,1)[1].replace('        root(host, stage)','        guard readerRoot(host, stage) else { return }',1).replace('        root(donor, "save")','        guard saveRoot(donor) else { return }',1)
        self.assertEqual(after.split(anchor,1)[1],expected)
        self.assertIn('field.typeText(phrase)',after)
        self.assertIn('XCTAssertEqual(field.value as? String, phrase',after)
        self.assertIn('XCTAssertEqual(allHits.count, 1',after)
        self.assertIn('tap(reader.buttons["passage-read"], "source-navigate")',after)
        self.assertIn('ink.doubleTap()',after)
        self.assertIn('tap(reader.buttons["note-save"], "note-save")',after)
        self.assertIn('XCTAssertEqual(editor.value as? String, message)',after)
    def test_wrong_source_and_case_rejected(self):
        source=self.source()
        for bad in (source+"\n",source.replace("testExportPickSearchAndRead","testOther"),source.replace("木船绕过浅滩","wrong-phrase")):
            with self.assertRaises(RuntimeError):r.mutate(bad)
    def log(self):
        marks=("export","save-root","save","inventory-dismissed","reader-root","reader-select",
               "reader-returned","inventory-restored","search-open","negative-verified","unique-second-paragraph",
               "context-verified","source-reader-verified","note-save","note-and-reader-verified")
        return "TXT_PASSAGE_ROOT_READY "+r.EXPERIMENT+" "+r.GENERATED_SHA+"\n"+"".join("D09 "+s+" 100.0\n" for s in marks)
    def test_readiness_identity_and_order(self):
        log=self.log();r.validate_log(log)
        for old,new in ((r.GENERATED_SHA,"a"*64),(r.EXPERIMENT,"old-smoke"),("D09 save-root ","D09 location-row "),("D09 reader-root ","D09 browse-overview "),("D09 note-save ","D09 no-note ")):
            with self.subTest(old=old),self.assertRaises(RuntimeError):r.validate_log(log.replace(old,new))
        with self.assertRaises(RuntimeError):r.validate_log(log+"D09 reader-root 999\n")
        with self.assertRaises(RuntimeError):r.validate_log(log.replace("D09 reader-select 100.0\n","")+"D09 reader-select 999\n")
    def test_runner_only_generated_prepare_and_additive_validation(self):
        original=(r.CI/"txt-passage-d09/run.sh").read_text()
        new=r.emit_run()
        expected=original
        for mode in ("prepare","validate"):
            expected=expected.replace("ci/txt-passage-d09/passage.py "+mode,"ci/txt-passage-root-draft/root_ready.py "+mode)
        self.assertEqual(new,expected)
        self.assertIn('ci/txt-passage-d09/passage.py record',new)
        self.assertIn('ci/txt-passage-d09/passage.py collect',new)
        workflow=(r.CI/"txt-passage-workflow-draft/build_wiring.py").read_text()
        self.assertIn("ci/d09_original_gate.py --case {CASE}",workflow)
        self.assertIn("|| result=fail",workflow)

if __name__=="__main__":unittest.main()
