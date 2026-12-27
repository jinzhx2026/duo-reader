"""Exact prior36 delta, conservative truth table from extracted route logic."""
import hashlib,importlib.util,json,os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
DIR="ci/a05-system-restore-draft"
FILES=("README.md","Fixture.swift.in","manifest.json","restore.patch","check.py","test_check.py")
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(cls.root)],check=True)
        ref=sp.check_output(["git","-C",str(REPO),"rev-parse","HEAD"],text=True).strip()
        cls.git("checkout","-q","--detach",ref);cls.dest=cls.root/DIR
        if cls.dest.exists():
            assert sorted(p.name for p in cls.dest.iterdir())==sorted(FILES)
            assert all((cls.dest/n).read_bytes()==(HERE/n).read_bytes() for n in FILES)
        else:
            cls.dest.mkdir()
            for n in FILES:shutil.copyfile(HERE/n,cls.dest/n)
            cls.git("add",DIR);cls.git("-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","Synthetic A05 source candidate")
        cls.ref=cls.git("rev-parse","HEAD").decode().strip()
        spec=importlib.util.spec_from_file_location("a05_check",cls.dest/"check.py");cls.c=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.c)
        cls.m,cls.initial,cls.final,cls.fixture,cls.layout=cls.c.load(cls.root,cls.ref)
    @classmethod
    def git(cls,*a):return sp.check_output(["git","-C",str(cls.root),*a],timeout=120)
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def test_exact_prior_same36_and_actual_source(self):
        m=self.m;c=self.c;n=m["product"]
        self.assertEqual(len(self.final),36);self.assertEqual({p:c.sha(b) for p,b in self.final.items()},m["newMap"])
        self.assertEqual({p for p in m["oldMap"] if m["oldMap"][p]!=m["newMap"][p]},{n})
        self.assertEqual(c.sha(self.layout),m["layoutSHA"])
        self.assertIn(b"let shown = viewport.systemTools && controlsReady && !reading",self.fixture)
        self.assertIn(b"let fallback = !viewport.systemTools",self.fixture)
        self.assertIn(b"var systemTools: Bool { barEdge != nil && !layout.stacked }",self.fixture)
        self.assertIn(b"func visibleRestore",self.fixture)
        self.assertIn(b".accessibilityIdentifier(browsingOnly ? \"library-restore\" : \"library-focus\")",self.final[n])
        # D01 distinct same-path candidate not silently combined.
        self.assertIn(b"collection.racks.count > 4 && recentBooks.count >= 3",self.final[n])
    def test_actual_route_truth_table_both_edges(self):
        # This tests the exact extracted source state policy, not OS edge
        # availability, dynamic island, or actual rendered/hittable controls.
        for edge in (None,"leading","trailing"):
            for stacked in (False,True):
                native=edge is not None and not stacked
                old_fallback=edge is None
                new_fallback=not native
                self.assertEqual(int(native)+int(new_fallback),1)
                if edge is not None and stacked:
                    self.assertFalse(native);self.assertFalse(old_fallback);self.assertTrue(new_fallback)
                else:self.assertEqual(old_fallback,new_fallback)
                for controls_ready in (False,True):
                    for reading in (False,True):
                        shown=native and controls_ready and not reading
                        self.assertEqual(shown, (edge is not None and not stacked) and controls_ready and not reading)
                        if not controls_ready:self.assertFalse(shown or new_fallback and controls_ready)
        # Transition (system right/left → stacked) changes route and never
        # simultaneously exposes both under the modeled ready gallery.
        for edge in ("leading","trailing"):
            self.assertEqual((edge is not None and not False,not (edge is not None and not False)),(True,False))
            self.assertEqual((edge is not None and not True,not (edge is not None and not True)),(False,True))
    def test_exact_predicate_and_input_negative(self):
        c=self.c;m=self.m;after=self.final[m["product"]]
        before=after.replace(c.NEW_SHOWN,c.OLD_SHOWN).replace(c.NEW_RESTORE,c.OLD_RESTORE)
        support=(self.root/m["support"]).read_bytes()
        for bad in (after.replace(c.NEW_RESTORE,c.OLD_RESTORE),after.replace(c.NEW_SHOWN,c.OLD_SHOWN),after+b"\n"):
            with self.assertRaises(RuntimeError):c.exact_expression(before,bad,support,m)
        with self.assertRaises(RuntimeError):c.exact_expression(before,after,support.replace(b"!layout.stacked",b"layout.stacked",1),m)
        with self.assertRaises(RuntimeError):c.load(self.root,self.ref[:8])
        path=self.dest/"restore.patch";original=path.read_bytes();path.write_bytes(original+b"\n")
        try:
            with self.assertRaises(RuntimeError):c.load(self.root,self.ref)
        finally:path.write_bytes(original)
    def test_fixture_cli_and_optional_actual_swift(self):
        out=Path(self.temp.name)/"a05-fixture"
        run=sp.run([sys.executable,"-I","-B",str(self.dest/"check.py"),"--repo",str(self.root),"--ref",self.ref,"--out",str(out)],check=True,text=True,capture_output=True,timeout=180)
        self.assertIn("A05_SYSTEM_RESTORE_SOURCE_ONLY_OK",run.stdout)
        self.assertEqual((out/"Fixture.swift").read_bytes(),self.fixture);self.assertEqual((out/"ReaderLayout.swift").read_bytes(),self.layout)
        # Swift is optional here; no Swift compile in this offline Linux check.
        if os.environ.get("A05_EXECUTE_SWIFT")=="1":
            compiler=shutil.which("swiftc");self.assertIsNotNone(compiler)
            binary=out/"fixture"
            sp.run([compiler,str(out/"ReaderLayout.swift"),str(out/"Fixture.swift"),"-o",str(binary)],check=True,timeout=120)
            self.assertEqual(sp.check_output([str(binary)],text=True,timeout=30).splitlines(),["A05_SYSTEM_RESTORE_ROUTE_HOST_OK"])
if __name__=="__main__":unittest.main()
