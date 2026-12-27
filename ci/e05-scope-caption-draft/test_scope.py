"""Exact independent source patch and readiness checks; no Swift/UI claim."""
import hashlib,importlib.util,json,os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
M=json.loads((HERE/"manifest.json").read_text());PATCH=HERE/"scope-caption.patch"
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(root,*args):return sp.check_output(["git","--no-replace-objects","-C",str(root),*args],timeout=120)
def apply(old,expected_post=None):
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        for n,b in old.items():
            p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        paths={x.split(b"\t",2)[2].decode() for x in git(root,"apply","--numstat","-z",str(PATCH)).split(b"\0") if x}
        assert paths==set(M["pre"])==set(M["post"])
        git(root,"apply","--check","--whitespace=error",str(PATCH));git(root,"apply","--whitespace=error",str(PATCH))
        new={n:(root/n).read_bytes() for n in old}
        assert {n:sha(b) for n,b in new.items()}==(expected_post or M["post"])
        git(root,"apply","--reverse","--check",str(PATCH));git(root,"apply","--reverse",str(PATCH))
        assert old=={n:(root/n).read_bytes() for n in old}
        return new
class Test(unittest.TestCase):
    def setUp(self):
        self.old={n:(ROOT/n).read_bytes() for n in M["pre"]}
        self.assertEqual({n:sha(b) for n,b in self.old.items()},M["pre"])
        self.assertEqual(sha(PATCH.read_bytes()),M["patchSHA256"])
        for n,b in self.old.items():self.assertEqual(git(ROOT,"show",M["base"]+":"+n),b)
    def test_exact_patch_and_graph_unchanged(self):
        new=apply(self.old)
        n="DuoReader/KnowledgeMap.swift";source=new[n].decode()
        start=source.index("    // Scope text describes evidence, not completed reading.")
        end=source.index("    private static func edges(among visible:",start)
        self.assertEqual((source[:start]+source[end:]).encode(),self.old[n])
        body=source[start:end];self.assertIn("book.paragraphIDs == nil",body);self.assertIn("book.text.pages.indices.contains",body)
        self.assertIn('let candidateCaption = "阅读线索 ',body)
        self.assertIn("guard !books.contains(where: { $0.paragraphIDs != nil })",body)
        self.assertIn("visited[$0.address.book]?.contains($0.address.page) == true",body)
        self.assertIn('return "已翻阅 ',body);self.assertIn('return "全书 ',body)
        for word in ("UserDefaults","save(",".visit(",".remember(",".annotate(",".page =","URLSession","Task"):
            self.assertNotIn(word,body)
        n="DuoReader/StarAtlas.swift";source=new[n].decode();old=self.old[n].decode()
        new_guard="        KnowledgeMap.offersWholeBook(sources)"
        old_guard="        guard individual, let source = sources.first else { return false }\n        return source.record.seen.count < source.text.pages.count"
        self.assertEqual(source.count(new_guard),1)
        old_caption=r'\(whole ? "全书" : "已翻阅") \(graph.passages.count) 页'
        new_caption=r'\(graph.scopeCaption(sources, whole: whole))'
        self.assertEqual(source.count(new_caption),1)
        self.assertEqual(source.replace(new_guard,old_guard).replace(new_caption,old_caption),old)
    def test_known_counterexample_and_no_progress_mutation(self):
        old=self.old["DuoReader/KnowledgeMap.swift"].decode();atlas=self.old["DuoReader/StarAtlas.swift"].decode()
        self.assertIn("for extract in record.extracts ?? []",old);self.assertIn("for (id,note) in record.notes",old)
        self.assertIn("guard book.paragraphIDs != nil || includeUnseen || record.seen.contains(page)",old)
        self.assertIn("record.bookmarks.contains(page) || record.notes[page] != nil",old)
        self.assertIn(r'\(whole ? "全书" : "已翻阅") \(graph.passages.count) 页',atlas)
        # Existing graph fixture creates candidates with never-visited record.
        fixture=(ROOT/"ci/KnowledgeTests.swift").read_text()
        begin=fixture.index("var imported = ReadingRecord()");end=fixture.index("let first = ReadingSource.imported",begin)
        self.assertIn("imported.remember",fixture[begin:end]);self.assertNotIn(".visit(",fixture[begin:end])
        record=(ROOT/"DuoReader/ReadingRecord.swift").read_text()
        remember=record.split("mutating func remember",1)[1].split("private var savedPassages",1)[0]
        self.assertNotIn("visited =",remember);self.assertNotIn("page =",remember)
        self.assertIn("extracts = Array(recent.suffix(32))",remember)
        refresh=atlas.split("private func refresh(all:",1)[1].split("private var currentFocus",1)[0]
        self.assertIn("KnowledgeMap(sources, includeUnseen: all)",refresh);self.assertNotIn("save(",refresh);self.assertNotIn(".record =",refresh)
    def test_existing_dwell_and_a07_scope_still_exact(self):
        shelf=(ROOT/"DuoReader/PersonalShelf.swift").read_text()
        dwell=shelf.split(".task(id: dwell)",1)[1].split(".sheet(item: $annotation)",1)[0]
        self.assertIn(".milliseconds(1400)",dwell);self.assertGreaterEqual(dwell.count("dwell == ticket"),2)
        self.assertIn("afterDwell: true",dwell)
        self.assertIn("isStill = phase == .idle",shelf)
        for n in ("DuoReader/PersonalShelf.swift","DuoReader/ReadingRecord.swift","ci/a07-progress-preview-draft/ProgressRotationTests.swift"):
            self.assertEqual((ROOT/n).read_bytes(),git(ROOT,"show",M["review"]+":"+n))
        self.assertIn(r'已翻阅 \(count) 页',(ROOT/"ci/a07-progress-preview-draft/ProgressRotationTests.swift").read_text())
    def test_exact_combined36_ordered_preimage(self):
        path=ROOT/"ci/combined36-purge-filelist-draft/run.py"
        previous=Path.cwd();os.chdir(ROOT)
        try:
            spec=importlib.util.spec_from_file_location("combined36_current",path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            ref=git(ROOT,"rev-parse","HEAD").decode().strip()
            _,_,_,_,_,overlay,_,_,_,_,_=module.load(ROOT,ref)
            initial,final=overlay.reconstruct(ROOT,ref)
        finally:os.chdir(previous)
        self.assertEqual(len(final),36)
        before={n:sha(b) for n,b in final.items()}
        exact={n:final[n] if n in final else self.old[n] for n in self.old}
        ordered=M["ordered_after_combined36"]
        self.assertEqual({n:sha(b) for n,b in exact.items()},ordered["pre"])
        self.assertEqual(set(n for n in exact if exact[n]!=self.old[n]),set(ordered["overlap"]))
        self.assertEqual(module.NEW_MAP,ordered["priorMapSHA256"])
        changed=apply(exact,ordered["post"])
        successor={**final,**changed}
        self.assertEqual(len(successor),37)
        self.assertEqual({n:sha(successor[n]) for n in final if n not in changed},{n:h for n,h in before.items() if n not in changed})
if __name__=="__main__":unittest.main()
