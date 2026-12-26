"""Actual 36-source preparation and genuine proxy/aggregate control offline."""
import importlib.util,json,os,plistlib,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE="06647d9c3fa3db9af53fc47f727f9ba8caab8c6d"
DIR="ci/combined36-compile-draft"
def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def git(root,*a):return sp.check_output(["git","-C",str(root),*a],timeout=90)
class Tests(unittest.TestCase):
    def test_actual_36_source_and_strict_proxy(self):
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t);root=folder/"repo"
            sp.run(["git","clone","--shared","--no-checkout",str(REPO),str(root)],check=True,stdout=sp.DEVNULL)
            git(root,"checkout","--detach",BASE)
            dest=root/DIR;dest.mkdir();(dest/"run.py").write_bytes((HERE/"run.py").read_bytes())
            git(root,"add",DIR);git(root,"-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","synthetic successor runner")
            ref=git(root,"rev-parse","HEAD").decode().strip()
            cmd=[sys.executable,"-I","-B",str(dest/"run.py")]
            result=sp.run([*cmd,"check","--ref",ref],cwd=root,text=True,capture_output=True,check=True,timeout=180)
            for marker in ("THIRD_F04_SOURCE_ONLY PASS","COMBINED35_D04_EXACT_EXTRACT_ONLY PASS","COMBINED36_SOURCE_REGRESSIONS OK"):
                self.assertIn(marker,result.stdout)
            sp.run([*cmd,"prepare","--ref",ref],cwd=root,check=True,timeout=120)
            self.assertNotEqual(sp.run([*cmd,"prepare","--ref",ref],cwd=root,capture_output=True).returncode,0)
            saved=Path.cwd();os.chdir(root)
            try:
                r=load(dest/"run.py","successor_runner");runner,c,third,prior,old,follow,m,new,g,first=r.load(root,ref)
                self.assertEqual(len(new["final"]),36)
                self.assertEqual(len(old.verify_prepared(root,ref,follow,g)),36)
                # Genuine prior strict_app proxy with mocked compiler boundary,
                # actual generated semantic audit against exact all36.
                seen=[]
                old.toolchain=lambda *a:"synthetic-sdk"
                def compiler(rr,rf):
                    prepared=first.gate.assert_prepared(rr,rf)
                    self.assertEqual(set(prepared),set(new["final"]))
                    self.assertIn("DuoReader/LibraryView.swift",prepared)
                    project=rr/"DuoReader.xcodeproj";project.mkdir()
                    pbx=project/"project.pbxproj";pbx.write_text("INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = Config/Share.plist;")
                    for n,v in first.audit.EXPECTED.items():(rr/n).write_bytes(plistlib.dumps(v))
                    hashes=first.audit.verify(rr,rf);first.audit.verify(rr,rf,hashes)
                    extra=rr/"Config/Unexpected.plist";extra.write_text("bad")
                    with self.assertRaises(RuntimeError):first.audit.verify(rr,rf,hashes)
                    extra.unlink()
                    path=rr/"DuoReader/LibraryView.swift";oldbytes=path.read_bytes();path.write_bytes(oldbytes+b"\n")
                    with self.assertRaises(RuntimeError):first.audit.verify(rr,rf,hashes)
                    path.write_bytes(oldbytes)
                    seen.append(36)
                first.compiler=compiler
                prior.strict_app(root,ref,old,follow,g,first)
                self.assertEqual(seen,[36])
            finally:os.chdir(saved)
    def test_exact_five_host_attempts_and_successor_subprocess(self):
        m=json.loads((REPO/"ci/combined35-compile-draft/manifest.json").read_text())
        r=load(HERE/"run.py","new_runner");old=load(REPO/"ci/combined35-compile-draft/run.py","old_runner")
        calls=[]
        class Dummy:
            APP_MARKER="app"
            def toolchain(self,*a):return "/sdk"
            def verify_prepared(self,*a):pass
            def phase(self,*a):
                calls.append((a[2],a[3]));return a[2] not in ("E02-annotation-compile","D04-removal-focus-extract")
            def need(self,ok,msg):
                if not ok:raise RuntimeError(msg)
        d=Dummy()
        with self.assertRaisesRegex(RuntimeError,"combined new fixture"):
            r.aggregate(REPO,BASE,old,None,d,d,None,m,d,None)
        self.assertEqual([x[0] for x in calls],["E02-annotation-compile","A06-appearance-compile","A06-appearance-fixture","A07-progress-compile","A07-progress-fixture","D04-removal-focus-extract","A03-rtl-offset-compile","A03-rtl-offset-fixture","strict-app-execution"])
        self.assertIn(REPO/"ci/combined36-compile-draft/run.py",calls[-1][1])
        self.assertEqual(old.MARKER,r.MARKER)
if __name__=="__main__":unittest.main()
