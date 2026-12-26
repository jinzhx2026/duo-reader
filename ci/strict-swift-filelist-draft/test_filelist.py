"""Synthetic negatives against actual inherited source predicate; no Xcode."""
import ast,importlib.util,sys,tempfile,types,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import filelist as g
REPO=Path(sys.argv.pop(1)).resolve()
OLD=REPO/"ci/modular-compile-final-audit-draft/compile.py"
import hashlib
OLD_SHA="0ca5962c08a5179b30d898399dd7e68ac59c4d9144470b3550f0cd8e373a687f"
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name).resolve()/"repo with space";self.root.mkdir()
        self.inter=self.root.parent/"derived/Build/Intermediates.noindex"
        self.changed={"DuoReader/LibraryView.swift","DuoReader/ReaderScreen.swift","DuoReaderUITests/DrawerTests.swift"}
        self.wanted={t:g.expected(self.root,self.changed,p) for t,p in g.TARGETS}
        self.paths={}
        for target,_ in g.TARGETS:
            p=self.inter/(target+".build/Objects-normal/arm64")/"inputs.SwiftFileList";p.parent.mkdir(parents=True);self.paths[target]=p;self.write(target,self.wanted[target])
        raw=OLD.read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),OLD_SHA)
        tree=ast.parse(raw)
        # Evaluate exact inherited all(p in f.read_text() for p in files)
        # expression, not a copied approximation.
        matches=[x for x in ast.walk(tree) if isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=="any" and ast.unparse(x)=="any((all((p in f.read_text() for p in files)) for f in lists))"]
        self.assertEqual(len(matches),1)
        self.old=compile(ast.Expression(matches[0]),str(OLD),"eval")
    def tearDown(self):self.t.cleanup()
    def write(self,target,rows,sep=b"\n"):
        self.paths[target].write_bytes(sep.join(sorted(rows))+sep)
    def prior(self,target):
        return eval(self.old,{"lists":[self.paths[target]],"files":[n.decode() for n in self.wanted[target]]})
    def test_actual_old_false_membership_suffix_and_prefix(self):
        target="DuoReader";wanted=self.wanted[target]
        for fake in ({n+b".disabled" for n in wanted},{b"/unrelated"+n for n in wanted},{b'prefix '+n for n in wanted},{b'"'+n+b'"' for n in wanted}):
            self.write(target,fake);self.assertTrue(self.prior(target))
            with self.assertRaisesRegex(RuntimeError,"missing exact compiler input records|unsupported SwiftFileList path syntax"):g.verify(self.root,self.changed)
    def test_exact_records_lf_crlf_and_spaces(self):
        self.assertTrue(self.prior("DuoReader"))
        result=g.verify(self.root,self.changed);self.assertEqual(result["DuoReader"]["required"],2);self.assertEqual(result["DuoReaderUITests"]["required"],1)
        self.write("DuoReader",self.wanted["DuoReader"]|{b"/outside/Generated.swift"},b"\r\n")
        self.assertEqual(g.verify(self.root,self.changed)["DuoReader"]["required"],2)
        self.assertIn(b"/a b.swift",g.records(b"\n/a b.swift\r\n"))
        self.assertNotIn(b"/a b.swift",g.records(b"/a b.swift \n"))
    def test_no_union_across_wrong_lists_or_targets(self):
        target="DuoReader";a,b=sorted(self.wanted[target]);self.write(target,{a})
        second=self.paths[target].with_name("other.SwiftFileList");second.write_bytes(b+b"\n")
        self.write("DuoReaderUITests",self.wanted["DuoReaderUITests"]|{b})
        with self.assertRaisesRegex(RuntimeError,"missing exact compiler input records"):g.verify(self.root,self.changed)
    def test_unsafe_file_and_record(self):
        target="DuoReader";p=self.paths[target];raw=p.read_bytes()
        p.unlink();other=p.parent/"raw";other.write_bytes(raw);p.symlink_to(other)
        with self.assertRaises(OSError):g.verify(self.root,self.changed)
        p.unlink();p.write_bytes(b"x\0\n")
        with self.assertRaisesRegex(RuntimeError,"invalid SwiftFileList"):g.verify(self.root,self.changed)
        p.write_bytes(b"/a.swift\r")
        with self.assertRaisesRegex(RuntimeError,"unsupported"):g.verify(self.root,self.changed)
    def test_process_local_wrapper_preserves_original_failure(self):
        events=[]
        first=types.SimpleNamespace(gate=types.SimpleNamespace(assert_prepared=lambda *a:self.changed),compiler=lambda *a:events.append("actual-old-call"))
        g.install(first);first.compiler(self.root,"ref");self.assertEqual(events,["actual-old-call"])
        self.write("DuoReader",{n+b".bad" for n in self.wanted["DuoReader"]})
        with self.assertRaisesRegex(RuntimeError,"missing exact compiler input records"):first.compiler(self.root,"ref")
        def fail(*a):raise RuntimeError("old build failed")
        first=types.SimpleNamespace(gate=types.SimpleNamespace(assert_prepared=lambda *a:self.changed),compiler=fail);g.install(first)
        with self.assertRaisesRegex(RuntimeError,"old build failed"):first.compiler(self.root,"ref")
if __name__=="__main__":unittest.main()
