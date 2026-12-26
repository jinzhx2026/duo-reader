"""Combined final source/generator and independent outcome regression offline."""
import hashlib,importlib.util,json,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
E06=Path(sys.argv.pop(1)).resolve() if len(sys.argv)>1 and not sys.argv[1].startswith("-") else Path("/tmp/chapter-suggestions-utf16-boundaries-draft")
BASE="20b13bfc9fd467d5b5da94e0254f3fe4d9459ed0"
DIR="ci/d07-directory-entry-followup"
def git(root,*a):return sp.check_output(["git","-C",str(root),*a],timeout=60)
spec=importlib.util.spec_from_file_location("final_under_test",HERE/"run.py");mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(cls.root)],check=True)
        git(cls.root,"checkout","-q","--detach",BASE)
        dest=cls.root/DIR;dest.mkdir()
        for n in ("directory-entry.patch","DownloadDirectoryEntryChecks.swift","run.py","build_wiring.py","pins.json"):shutil.copyfile(HERE/n,dest/n)
        e=cls.root/"ci/chapter-suggestions-utf16-boundaries-draft"
        for n in ("ChapterSuggestionPresentation.swift","BoundaryTests.swift"):
            assert (e/n).read_bytes()==(E06/n).read_bytes()
        git(cls.root,"add",DIR);git(cls.root,"-c","user.name=test","-c","user.email=test@example.invalid","commit","-qm","Synthetic final D07 E06 source")
        cls.parent=git(cls.root,"rev-parse","HEAD").decode().strip()
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_exact_parent_workflow(self):
        out=Path(self.tmp.name)/"out";cmd=[sys.executable,"-I","-B",str(self.root/DIR/"build_wiring.py"),"--parent",self.parent,"--out",str(out)]
        sp.run(cmd,cwd=self.root,check=True)
        files=[p for p in out.rglob("*") if p.is_file()];self.assertEqual(len(files),1)
        s=files[0].read_text()
        for x in ("github.event.before == '"+self.parent+"'","runs-on: xcode-27","group: duo-d09-root-273","--depth=256","SECOND_BATCH_FINAL_D07_E06_ALL_FIXTURES_AND_STRICT_COMPILE_OK","PRIOR_AGGREGATE_RUN 51975693900 SEVEN_FIXTURES_AND_STRICT_APP_PASS_D07_E06_FAIL","E06-presentation|E06-boundary) (PASS|FAIL|BLOCKED)","^STRICT_APP (PASS|FAIL)$","actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9","diagnostics.age"):
            self.assertIn(x,s)
        self.assertNotIn("D07_STAGE_URL_RAW_EQUAL",s)
        shell=s.split("        run: |\n",1)[1].split("      - name: Transfer",1)[0]
        sp.run(["bash","-n"],input="\n".join(x[10:] for x in shell.splitlines())+"\n",text=True,check=True)
        self.assertNotEqual(sp.run(cmd,cwd=self.root,capture_output=True).returncode,0)
    def test_exact_30_source_prepare_with_both_fixture_plans(self):
        cmd=[sys.executable,"-I","-B",str(self.root/DIR/"run.py")]
        sp.run([*cmd,"check","--ref",self.parent],cwd=self.root,check=True)
        sp.run([*cmd,"prepare","--ref",self.parent],cwd=self.root,check=True)
        try:
            base=json.loads((self.root/"ci/second-batch-compile-draft/manifest.json").read_text())
            v2=json.loads((self.root/"ci/d07-url-followup/pins.json").read_text())
            cap=json.loads((self.root/"ci/d07-capability-followup/pins.json").read_text())
            pins=json.loads((HERE/"pins.json").read_text())
            final={**base["final"],**v2["post"],**cap["post"],**pins["post"]};self.assertEqual(len(final),30)
            for path,want in final.items():self.assertEqual(hashlib.sha256((self.root/path).read_bytes()).hexdigest(),want)
            self.assertNotIn("DuoReader/ChapterSuggestionPresentation.swift",final)
            # Probe actual plan overlay via process cwd matching real runner.
            script="""import importlib.util,sys
from pathlib import Path
s=importlib.util.spec_from_file_location('f',Path.cwd()/'ci/d07-directory-entry-followup/run.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
_,_,_,manifest,_,_=m.load(Path.cwd(),sys.argv[1]);a=manifest['additional_host_checks']
assert len(a)==10 and len({p['id'] for p in a})==10
assert a[0]['sources'][1]=='ci/d07-directory-entry-followup/DownloadDirectoryEntryChecks.swift'
assert a[-2]['id']=='E06-presentation' and a[-2]['sources'][-1]=='ci/chapter-suggestions-ui-draft/Tests.swift'
assert a[-1]['id']=='E06-boundary' and a[-1]['sources'][-1]=='ci/chapter-suggestions-utf16-boundaries-draft/BoundaryTests.swift'
"""
            sp.run([sys.executable,"-I","-B","-c",script,self.parent],cwd=self.root,check=True)
        finally:git(self.root,"reset","--hard",self.parent);git(self.root,"clean","-fd","--","DuoReader","DuoReaderUITests")
    def test_app_attempt_and_overall_fail_after_independent_fixture_failure(self):
        calls=[]
        class Dummy:
            APP_MARKER="app marker"
            def fixtures(self,*a):return {str(i):"FAIL" if i==9 else "PASS" for i in range(10)}
            def phase(self,*a):calls.append(a[2]);return True
            def toolchain(self,*a):return "/sdk"
            def verify_prepared(self,*a):pass
            def need(self,ok,msg):
                if not ok:raise RuntimeError(msg)
        d=Dummy();m={"additional_host_checks":[{"id":str(i)} for i in range(10)]}
        with self.assertRaisesRegex(RuntimeError,"required final independent"):mod.aggregate(self.root,self.parent,d,d,None,m,d,None)
        self.assertEqual(calls,["strict-app-execution"])
if __name__=="__main__":unittest.main()
