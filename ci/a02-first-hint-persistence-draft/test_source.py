"""Actual prior36 source reconstruction, reversible one-path patch and preference timeline projection."""
import importlib.util,json,os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
SOURCE=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name).resolve()/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.root)],check=True)
        git=lambda *a:sp.check_output(["git","-C",str(cls.root),*a],timeout=90)
        git("checkout","-q","--detach",REF);folder=cls.root/"ci/a02-first-hint-persistence-draft";folder.mkdir(exist_ok=True)
        for n in ("README.md","prepare.py","test_source.py","a02-first-hint-after36.patch","PaperHintChecks.swift"):shutil.copyfile(HERE/n,folder/n)
        if git("status","--porcelain","--untracked-files=all","--",str(folder)):
            git("add",str(folder));git("-c","user.name=Offline A02","-c","user.email=offline@example.invalid","commit","-qm","synthetic exact A02 source only")
        cls.ref=git("rev-parse","HEAD").decode().strip();cls.prev=Path.cwd();os.chdir(cls.root)
        sp.run([sys.executable,"-I","-B","ci/combined36-purge-filelist-draft/run.py","prepare","--ref",cls.ref],check=True,stdout=sp.DEVNULL)
        spec=importlib.util.spec_from_file_location("a02_source",folder/"prepare.py");cls.a=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.a)
        _,_,_,_,_,final,_=cls.a.reconstruct(cls.root,cls.ref);cls.original={n:bytes(b) for n,b in final.items()}
    @classmethod
    def tearDownClass(cls):os.chdir(cls.prev);cls.tmp.cleanup()
    def undo(self):
        a=self.a;path=self.root/a.PRODUCT
        if a.sha(path.read_bytes())==a.POST:
            a.git(self.root,"apply","--reverse",a.PATCH);path.chmod(0o644)
    def test_exact_same36_reverse_and_three_callers(self):
        a=self.a
        try:
            result=a.prepare(self.root,self.ref);self.assertEqual(result,a.verify(self.root,self.ref));self.assertEqual(result["sourcePaths"],36);self.assertEqual(result["map"],a.NEW_MAP)
            for n,b in self.original.items():
                if n!=a.PRODUCT:self.assertEqual((self.root/n).read_bytes(),b)
            for n,h in a.SUPPORT.items():self.assertEqual(a.sha((self.root/n).read_bytes()),h)
        finally:self.undo()
        self.assertEqual((self.root/a.PRODUCT).read_bytes(),self.original[a.PRODUCT])
    def test_actual_source_timing_and_abrupt_exit_projection(self):
        a=self.a;old=self.original[a.PRODUCT].decode()
        self.assertIn("guard !introduced else { return }",old)
        self.assertNotIn("reader.marginHintSeen.v1",old)
        oldtask=old.split("        .task {",1)[1].split("        .onDisappear",1)[0]
        self.assertLess(oldtask.index("hint = true"),oldtask.index("milliseconds(2900)"))
        self.assertLess(oldtask.index("milliseconds(2900)"),oldtask.index("introduced = true"))
        try:
            a.prepare(self.root,self.ref);new=(self.root/a.PRODUCT).read_text()
            self.assertIn('@AppStorage("reader.marginHint.v1") private var introduced = false',new)
            self.assertIn('@AppStorage("reader.marginHintSeen.v1") private var seenBefore = false',new)
            self.assertIn("if hint && !introduced {",new)
            self.assertEqual(new.count(".onAppear { seenBefore = true }"),1)
            self.assertLess(new.index("if hint && !introduced"),new.index(".onAppear { seenBefore = true }"))
            self.assertNotIn("seenBefore",new.split("        .overlay {",2)[-1].split("        .task {",1)[0].split("if hint && !introduced",1)[0])
            task=new.split("        .task {",1)[1].split("        .onDisappear",1)[0]
            guard="PaperHintAdmission.canStart(introduced: introduced, seen: seenBefore)"
            self.assertEqual(task.count(guard),2)
            self.assertLess(task.index(guard),task.index("milliseconds(380)"))
            self.assertLess(task.index("milliseconds(380)"),task.rindex(guard))
            self.assertLess(task.rindex(guard),task.index("hint = true"))
            self.assertIn("guard !Task.isCancelled",task)
            for token in ("milliseconds(380)","milliseconds(2900)","withAnimation(reduced ? nil : .easeOut(duration: 0.2)) { hint = true }","withAnimation(reduced ? nil : .easeOut(duration: 0.3)) { hint = false }","if hint { introduced = true }",'.allowsHitTesting(false).accessibilityHidden(true)'):
                self.assertEqual(old.count(token),new.count(token))
            self.assertEqual(old.split("extension View {",1)[1],new.split("extension View {",1)[1])
            self.assertIn('Color.clear.frame(width: min(88, max(44, availableWidth)), height: 44)',new)
            code=a.extract_bytes((self.root/a.PRODUCT).read_bytes()).decode();expr=code.splitlines()[2].strip()
            self.assertEqual(expr,"!introduced && !seen")
            def candidate(introduced,seen):return eval(expr.replace("!","not ").replace("&&","and"),{"__builtins__":{}},dict(introduced=introduced,seen=seen))
            for i in (False,True):
                for seen in (False,True):self.assertEqual(candidate(i,seen),not(i or seen))
            # Projection of actual event order, not a manufactured native case:
            # old state remains false until dismissal; after a mount, new seen
            # suppresses next task even if legacy introduced never completed.
            self.assertTrue(candidate(False,False))
            self.assertFalse(candidate(False,True))
            self.assertFalse(candidate(True,False))
            with tempfile.TemporaryDirectory() as t:
                out=Path(t).resolve()/"pure";proof=a.extract(self.root,self.ref,out)
                self.assertEqual(proof["policy"],a.POLICY_SHA)
                self.assertEqual(a.sha((out/"PaperHintChecks.swift").read_bytes()),a.FIXTURE_SHA)
            # Existing UI trigger and prior observer source remain untouched.
        finally:self.undo()
    def test_drift_and_unexpected_scope_rejected(self):
        a=self.a
        for n in (a.PRODUCT,a.PATCH,a.FIXTURE,*a.SUPPORT):
            p=self.root/n;b=p.read_bytes();p.write_bytes(b+b"\n")
            try:
                with self.subTest(n=n),self.assertRaises((ValueError,RuntimeError,sp.CalledProcessError)):a.prepare(self.root,self.ref)
            finally:p.write_bytes(b)
        p=self.root/"DuoReader/A02Unexpected.swift";p.write_text("// drift\n")
        try:
            with self.assertRaises((ValueError,RuntimeError,sp.CalledProcessError)):a.prepare(self.root,self.ref)
        finally:p.unlink()
if __name__=="__main__":unittest.main()
