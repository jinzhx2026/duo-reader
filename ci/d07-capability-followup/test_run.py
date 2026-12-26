import hashlib, importlib.util, json, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=Path(sys.argv.pop(1)).resolve()
BASE="c74c2854dcfa178ec747aff22891efd97efe8e44"
DIR="ci/d07-capability-followup"
def git(root,*a):return sp.check_output(["git","-C",str(root),*a],timeout=60)
spec=importlib.util.spec_from_file_location("aggregate_under_test",HERE/"run.py");mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(cls.root)],check=True)
        git(cls.root,"checkout","-q","--detach",BASE)
        dest=cls.root/DIR;dest.mkdir()
        for n in ("filesystem-key.patch","DownloadCapabilityChecks.swift","run.py","build_wiring.py","pins.json"):shutil.copyfile(HERE/n,dest/n)
        git(cls.root,"add",DIR);git(cls.root,"-c","user.name=test","-c","user.email=test@example.invalid","commit","-qm","Synthetic local D07 capability")
        cls.parent=git(cls.root,"rev-parse","HEAD").decode().strip()
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_exact_parent_workflow(self):
        out=Path(self.tmp.name)/"out";cmd=[sys.executable,"-I","-B",str(self.root/DIR/"build_wiring.py"),"--parent",self.parent,"--out",str(out)]
        sp.run(cmd,cwd=self.root,check=True)
        files=[x for x in out.rglob("*") if x.is_file()];self.assertEqual(len(files),1)
        s=files[0].read_text()
        for x in ("github.event.before == '"+self.parent+"'","runs-on: xcode-27","group: duo-d09-root-273","--depth=256","SECOND_BATCH_CAPABILITY_ALL_FIXTURES_AND_STRICT_COMPILE_OK","PRIOR_D07_CAPABILITY_RUN 51974256275 CANONICAL_STRING_FIXTURE_FAILED","D07_FS_CANONICAL_(DISTINCT_REPRESENTABLE|DISTINCT_URL_UNREPRESENTABLE|ALIAS_COALESCED)","^STRICT_APP (PASS|FAIL)$","actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9","diagnostics.age"):
            self.assertIn(x,s)
        self.assertNotIn("D07_STAGE_URL_RAW_EQUAL",s)
        shell=s.split("        run: |\n",1)[1].split("      - name: Transfer",1)[0]
        sp.run(["bash","-n"],input="\n".join(x[10:] for x in shell.splitlines())+"\n",text=True,check=True)
        self.assertNotEqual(sp.run(cmd,cwd=self.root,capture_output=True).returncode,0)
    def test_source_and_fixture_exact_prepare(self):
        cmd=[sys.executable,"-I","-B",str(self.root/DIR/"run.py")]
        sp.run([*cmd,"check","--ref",self.parent],cwd=self.root,check=True)
        sp.run([*cmd,"prepare","--ref",self.parent],cwd=self.root,check=True)
        try:
            m=json.loads((self.root/"ci/second-batch-compile-draft/manifest.json").read_text())
            v2=json.loads((self.root/"ci/d07-url-followup/pins.json").read_text())
            pins=json.loads((HERE/"pins.json").read_text())
            final={**m["final"],**v2["post"],**pins["post"]};self.assertEqual(len(final),30)
            for p,want in final.items():self.assertEqual(hashlib.sha256((self.root/p).read_bytes()).hexdigest(),want)
            s=(self.root/"DuoReader/SourcePolicy.swift").read_text()
            self.assertIn("filesystemBytes(absolute)",s);self.assertIn("deletingLastPathComponent().standardizedFileURL.resolvingSymlinksInPath()",s)
            self.assertIn("leaf = Data(basename)",s);self.assertNotIn("leaf = Data(absolute.lastPathComponent.utf8)",s)
            f=(HERE/"DownloadCapabilityChecks.swift").read_text()
            for token in ("O_EXCL","Darwin.lstat","D07_FS_CANONICAL_ALIAS_COALESCED","D07_FS_CANONICAL_DISTINCT_URL_UNREPRESENTABLE","FileHandle.standardError.write","adev == bdev && aino == bino","listedBytes == bytes"):
                self.assertIn(token,f)
            self.assertNotIn("canonical-equivalent leaf bytes collapsed",f)
        finally:git(self.root,"reset","--hard",self.parent);git(self.root,"clean","-fd","--","DuoReader","DuoReaderUITests")
    def test_independent_groups_compile_failure_zip_blocked_and_later_pass(self):
        plans=[{"id":x,"link":["@ZIPFoundation"] if x.startswith("EPUB") else []} for x in ("D07-permit","A03-region","A03-RTL","F03-lifecycle","F03-terms","E07-consent","EPUB-provenance","EPUB-address","E06-presentation")]
        calls=[];results=[]
        def execute(p,k):
            calls.append((p["id"],k))
            return p["id"]!="D07-permit"
        answer=mod.run_groups(plans,lambda:False,execute,lambda i,s:results.append((i,s)))
        self.assertEqual(len(answer),9);self.assertEqual(answer["D07-permit"],"FAIL")
        self.assertNotIn(("D07-permit","fixture"),calls)
        self.assertEqual(answer["EPUB-provenance"],"BLOCKED");self.assertEqual(answer["EPUB-address"],"BLOCKED")
        self.assertEqual(answer["E06-presentation"],"PASS");self.assertIn(("E06-presentation","fixture"),calls)
    def test_app_attempt_even_fixture_failure_and_no_final_success(self):
        original=(mod.fixtures,mod.phase)
        reports=[]
        class Dummy:
            def toolchain(self,*a):return "/sdk"
            def verify_prepared(self,*a):pass
            def need(self,ok,msg):
                if not ok:raise RuntimeError(msg)
        plans=[{"id":str(i)} for i in range(9)]
        try:
            mod.fixtures=lambda *a:{str(i):"FAIL" if i==0 else "PASS" for i in range(9)}
            mod.phase=lambda *a: reports.append(a[2]) or True
            with self.assertRaisesRegex(RuntimeError,"required independent fixtures"):mod.aggregate(self.root,self.parent,Dummy(),None,{"additional_host_checks":plans},Dummy(),None)
            self.assertEqual(reports,["strict-app-execution"])
        finally:mod.fixtures,mod.phase=original
    def test_owned_phase_timeout_and_marker(self):
        with tempfile.TemporaryDirectory() as t:
            work=Path(t)
            self.assertTrue(mod.phase(work,work,"test-marker",[sys.executable,"-c","print('exact')"],5,"exact"))
            self.assertFalse(mod.phase(work,work,"test-bad-marker",[sys.executable,"-c","print('wrong')"],5,"exact"))
            self.assertFalse(mod.phase(work,work,"test-timeout",[sys.executable,"-c","import time;time.sleep(10)"],.15))
if __name__=="__main__":unittest.main()
