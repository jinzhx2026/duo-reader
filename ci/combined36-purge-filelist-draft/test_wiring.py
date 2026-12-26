"""Actual shallow successor source prep and exact one-path compile scope."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import build_wiring as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=Path.cwd();cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True)
        os.chdir(cls.repo);cls.git("config","user.name","Offline successor");cls.git("config","user.email","offline@example.invalid")
    @classmethod
    def tearDownClass(cls):os.chdir(cls.old);cls.tmp.cleanup()
    @classmethod
    def git(cls,*args,data=None):return sp.check_output(["git","-C",str(cls.repo),*args],input=data,stderr=sp.DEVNULL).decode().strip()
    def commit(self,parent,files,message):
        self.git("read-tree",parent)
        for path,raw,mode in files:
            oid=self.git("hash-object","-w","--stdin",data=raw);self.git("update-index","--add","--cacheinfo",f"{mode},{oid},{path}")
        return self.git("commit-tree",self.git("write-tree"),"-p",parent,"-m",message)
    def activate(self,raw=None,extra=(),message=g.MESSAGE,mode="100644"):
        data=g.render(PARENT)[0].encode() if raw is None else raw
        return self.commit(PARENT,[(g.NEW,data,mode),*extra],message)
    def test_exact_scope(self):
        raw,pins,anc=g.render(PARENT);g.verify(PARENT,self.activate())
        self.assertEqual(len(pins),126);self.assertIn(g.FROZEN,anc)
        obj=yaml.safe_load(raw);job=obj["jobs"]["compile"];steps=job["steps"];run=steps[0]["run"]
        self.assertEqual(obj["on"]["push"],{"branches":["codex/shelf-atlas-273"],"paths":[g.NEW]})
        self.assertIn("github.run_attempt == '1'",job["if"]);self.assertIn(PARENT,job["if"]);self.assertIn(g.MESSAGE,job["if"])
        self.assertEqual(obj["permissions"],{});self.assertEqual(obj["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
        for mode in ("check","prepare","compile"):self.assertIn("ci/combined36-purge-filelist-draft/run.py "+mode+" --ref",run)
        self.assertNotIn("ci/combined35-compile-draft/run.py compile",run)
        self.assertIn("PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS",run)
        self.assertIn("COMBINED36_PURGE_EXACT_FILELIST_COMPILE_ONLY OK",run)
        self.assertIn("STRICT_SWIFT_FILELIST_EXACT_RECORDS OK",run)
        self.assertIn(g.FILELIST_FREEZE,anc)
        self.assertNotIn("workflow_dispatch",raw);self.assertNotIn("simctl",run);self.assertNotIn("test-without-building",run)
        self.assertIn("exec >/dev/null 2>&1",run);self.assertIn("limit=16<<20",run)
        self.assertIn("diagnostics.age",steps[1]["with"]["path"])
        self.assertIn("module-compile-failed",steps[2]["run"]);self.assertEqual(job["runs-on"],"xcode-27")
        sp.run(["bash","-n"],input=run,text=True,check=True)
    def test_wrong_scope_pins_and_future_combined(self):
        raw=g.render(PARENT)[0]
        for kwargs in ({"message":"wrong"},{"mode":"100755"},{"extra":[("extra.md",b"x","100644")]},{"raw":raw.replace("run.py compile","run.py check").encode()}):
            with self.assertRaises(RuntimeError):g.verify(PARENT,self.activate(**kwargs))
        for path in list(g.PINS)+["ci/combined35-compile-draft/manifest.json","ci/a03-rtl-ordered-draft/ordered_pins.json","DuoReader/LibraryView.swift"]:
            with self.subTest(path=path),self.assertRaises(RuntimeError):g.render(self.commit(PARENT,[(path,b"drift","100644")],"drift"))
        with self.assertRaises(RuntimeError):g.render(self.activate())
        later=self.commit(PARENT,[(".github/workflows/duo-combined36-d04-consumer-strict-compile.yml",b"synthetic unrelated","100644")],"old independent route")
        self.assertIn(later,g.render(later)[0])
    def test_actual_shallow_source_prepare(self):
        head=self.activate();self.git("update-ref","refs/heads/offline-combined36",head)
        run=yaml.safe_load(g.render(PARENT)[0])["jobs"]["compile"]["steps"][0]["run"]
        script=run.split("phase=ENCRYPTOR",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        self.assertIn("--depth=256",script)
        for bad in (False,True):
            with tempfile.TemporaryDirectory() as folder:
                env=dict(os.environ,RUNNER_TEMP=folder,GITHUB_SHA=head);env.pop("RUNNER_DEBUG",None)
                result=sp.run(["bash","-c",script.replace("--depth=256","--depth=64") if bad else script],env=env,text=True,capture_output=True,timeout=300)
                if bad:self.assertNotEqual(result.returncode,0);self.assertNotIn("COMBINED36_PURGE_SOURCE_ONLY_OK",result.stdout)
                else:self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn("COMBINED36_PURGE_SOURCE_REGRESSIONS OK",result.stdout);self.assertIn("COMBINED36_PURGE_SOURCE_ONLY_OK",result.stdout)
if __name__=="__main__":unittest.main()
