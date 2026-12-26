import json, os, sys, unittest
from pathlib import Path
import check
REPO=Path(sys.argv.pop(1)).resolve()
class Checks(unittest.TestCase):
    def test_exact_all_source_and_fixture_bytes(self):
        initial,final=check.reconstruct(REPO,fixture_bytes=True)
        self.assertEqual(len(initial),30);self.assertEqual(len(final),30)
        self.assertNotIn("DuoReader/ChapterSuggestionPresentation.swift",final)
    def test_manifest_tamper_fails_before_reconstruction(self):
        raw=Path(check.__file__).with_name("manifest.json").read_bytes()
        with self.assertRaisesRegex(RuntimeError,"manifest digest mismatch"):
            check.load_manifest(raw+b" ")
    def test_overlap_rejects_undeclared_or_wrong_predecessor(self):
        m=check.load_manifest()
        d=next(s for s in m["steps"] if s["id"]=="D07-V2")
        seen=dict(d["overlap"])
        check.overlap(d,set(d["pre"]),seen)
        seen["DuoReader/GroupEditor.swift"]="D06"
        with self.assertRaisesRegex(RuntimeError,"unauthorized overlap"):
            check.overlap(d,set(d["pre"]),seen)
        a=next(s for s in m["steps"] if s["id"]=="A03-main")
        with self.assertRaisesRegex(RuntimeError,"unauthorized overlap"):
            check.overlap(a,set(a["pre"]),{"DuoReader/ReaderLayout.swift":"B08"})
    def test_every_additional_compile_input_pinned_and_adapter_not_product(self):
        m=check.load_manifest()
        for plan in m["additional_host_checks"]:
            for p in plan["sources"]:
                self.assertTrue(p in m["fixtures"] or p in m["final"] or p=="@RegionRules",p)
            for a in plan["args"]:
                self.assertIn(a,("@standard","@address"))
        self.assertEqual(m["fixtures"]["ci/chapter-suggestions-ui-draft/ChapterSuggestions.swift"],m["final"]["DuoReader/ChapterSuggestions.swift"])
        self.assertEqual(m["fixtures"]["ci/epub-chapter-provenance-v2-draft/EPUBChapterProvenance.swift"],m["final"]["DuoReader/EPUBChapterProvenance.swift"])
        self.assertEqual(sum(s["id"].startswith("EPUB-provenance") for s in m["steps"]),1)
        self.assertIn("EPUB-provenance-V2",tuple(s["id"] for s in m["steps"]))
        self.assertNotIn("DuoReader/ChapterSuggestionPresentation.swift",m["final"])
if __name__=="__main__":unittest.main()
