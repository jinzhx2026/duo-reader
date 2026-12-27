"""Actual source composition, reverse and cross-scope projection; no Swift."""
import hashlib,importlib.util,json,re,subprocess as sp,sys,tempfile,unittest,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve();DIR="ci/e02-e05-knowledge-integration-draft"
BASE="1681d9a7f96f2140b8087506990a01962f809b47"
FILES=("README.md","check.py","manifest.json","composition.patch","CrossScopeQuoteTests.swift","test_source.py")
def git(root,*a):return sp.check_output(["git","-C",str(root),*a],timeout=120)
def sha(b):return hashlib.sha256(b).hexdigest()
def module(path):
    s=importlib.util.spec_from_file_location("composition",path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class Tests(unittest.TestCase):
    def test_actual_both_patch_orders_and_reverse(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve()/"repo";sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(root)],check=True)
            git(root,"checkout","-q","--detach",BASE);dest=root/DIR;dest.mkdir()
            for n in FILES:shutil.copyfile(HERE/n,dest/n)
            git(root,"add",DIR);git(root,"-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","isolated E02 E05 composition")
            ref=git(root,"rev-parse","HEAD").decode().strip();c=module(dest/"check.py")
            before=git(root,"status","--porcelain","--untracked-files=all")
            m,initial,final,fixture=c.load(root,ref)
            self.assertEqual(len(initial),37);self.assertEqual(m["newMapSHA"],"5e862604f56df3f1db491bcd67fe6f3f14bdee80d5824e9ae9abf491480cb0d3")
            self.assertEqual({n:sha(b) for n,b in final.items() if n not in (c.KM,c.ATLAS)},{n:h for n,h in m["oldMap"].items() if n!=c.ATLAS})
            self.assertEqual(m["post"][c.KM],"65d156751d99000f1974a4a358f49aeb005dcaa1629d2cd4636d4a5f2342f7f8")
            self.assertEqual(m["post"][c.ATLAS],"38ff6913bd7ec426f08ddcc44e60503b9ff0f214c110b4e61446cf2927634f0a")
            self.assertEqual(m["independentE02"],"fe7e29e92efea8f793deec685c36e249b142046b79abb6ac908558174dc092f9")
            self.assertEqual(m["independentE05"],"1482f5f190b8ee04965bfc611b09965ffd7a5fc48b785101d897425096fe20f5")
            self.assertEqual(m["hostInputs"][c.LAYOUT],"66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06")
            self.assertEqual(m["hostInputs"][c.WINDOW],"a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff")
            code=final[c.KM].decode();atlas=final[c.ATLAS].decode()
            # Exact independently reviewed original quote and scope methods
            # coexist once; the rest of graph source remains actual original.
            for name in ("private static func literalAnnotationQuote(","static func offersWholeBook(","func scopeCaption(","if let fixedSourceOriginal { return fixedSourceOriginal }"):
                self.assertEqual(code.count(name),1)
            self.assertIn("book.paragraphIDs == nil && annotation != nil",code)
            self.assertIn("guard !books.contains(where: { $0.paragraphIDs != nil })",code)
            self.assertIn("visited[$0.address.book]?.contains($0.address.page) == true",code)
            self.assertIn("KnowledgeMap.offersWholeBook(sources)",atlas)
            self.assertIn("graph.scopeCaption(sources, whole: whole)",atlas)
            old=git(root,"show",BASE+":"+c.KM).decode()
            self.assertEqual(old.split("private static func sentences",1)[1],code.split("private static func sentences",1)[1])
            self.assertEqual(old.split("static func imported(",1)[1].split("struct KnowledgeMap",1)[0],code.split("static func imported(",1)[1].split("struct KnowledgeMap",1)[0])
            self.assertIn('graph.scopeCaption([source], whole: false) == "阅读线索 1 条"',fixture.decode())
            self.assertIn('actualVisitGraph.scopeCaption([afterVisit], whole: false) == "已翻阅 1 页"',fixture.decode())
            self.assertIn("source.record == before && noteOnly.seen.isEmpty",fixture.decode())
            for p in (dest/"composition.patch",dest/"CrossScopeQuoteTests.swift",root/c.E02,root/c.E05,root/c.LAYOUT):
                raw=p.read_bytes();p.write_bytes(raw+b"\n")
                with self.subTest(path=p),self.assertRaises(RuntimeError):c.load(root,ref)
                p.write_bytes(raw)
            self.assertEqual(git(root,"status","--porcelain","--untracked-files=all"),before)
    def test_cross_projection_actual_curated_source(self):
        # Projection only. The exact new Swift integration fixture is separate.
        raw=git(REPO,"show",BASE+":DuoReader/LibraryTexts.swift").decode()
        page=re.search(r'static let harbor.*?pages: \[\s*"([^"]+)"',raw,re.S)[1].replace("\\n","\n")
        quote=page.split("\n\n")[2]
        self.assertEqual(quote,"信封上是她自己的字。收信的地址却是一座早已停用的灯塔。")
        lines=[s.strip() for s in re.findall(r'[^。！？!?\n]*[。！？!?\n]|[^。！？!?\n]+$',"\n".join(page.split("\n\n")[1:])) if s.strip()]
        self.assertNotIn(quote,lines);self.assertIn(quote.encode(),page.encode())
        # E02 literal quote and E05 scope derive from disjoint input fields.
        def selection(imported):
            return lines[0] if imported else quote
        def caption(imported,seen,count,whole=False,sole=True):
            if whole and sole and not imported:return f"全书 {count} 页"
            return f"阅读线索 {count} 条" if imported or not seen else f"已翻阅 {count} 页"
        self.assertEqual((selection(False),caption(False,False,1)),(quote,"阅读线索 1 条"))
        self.assertEqual((selection(False),caption(False,True,1)),(quote,"已翻阅 1 页"))
        self.assertEqual(selection(False),quote);self.assertEqual(caption(False,False,12,True),"全书 12 页")
        self.assertEqual((selection(True),caption(True,True,1,True)),(lines[0],"阅读线索 1 条"))
if __name__=="__main__":unittest.main()
