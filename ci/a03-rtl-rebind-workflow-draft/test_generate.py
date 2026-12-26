"""Actual shallow check of new route plus adversarial workflow scope/pin tests."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
sys.path.insert(0,str(Path(__file__).resolve().parent))
import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True)
        cls.git("config","user.name","Offline A03");cls.git("config","user.email","offline@example.invalid")
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    @classmethod
    def git(cls,*args,data=None):return sp.check_output(["git","-C",str(cls.repo),*args],input=data,stderr=sp.DEVNULL).decode().strip()
    def commit(self,parent,files,message):
        self.git("read-tree",parent)
        for path,raw,mode in files:
            oid=self.git("hash-object","-w","--stdin",data=raw);self.git("update-index","--add","--cacheinfo",f"{mode},{oid},{path}")
        return self.git("commit-tree",self.git("write-tree"),"-p",parent,"-m",message)
    def activate(self,raw=None,extra=(),message=g.MESSAGE,mode="100644"):
        data=g.render(self.repo,PARENT).encode() if raw is None else raw
        return self.commit(PARENT,[(g.NEW,data,mode),*extra],message)
    def test_exact_scope(self):
        raw=g.render(self.repo,PARENT);g.verify(self.repo,PARENT,self.activate())
        obj=yaml.safe_load(raw);job=obj["jobs"]["verify"];steps=job["steps"];run=steps[0]["run"]
        self.assertEqual(obj["on"]["push"],{"branches":["codex/shelf-atlas-273"],"paths":[g.NEW]})
        self.assertIn("github.run_attempt == '1'",job["if"]);self.assertIn(PARENT,job["if"]);self.assertIn(g.MESSAGE,job["if"])
        self.assertEqual(obj["permissions"],{});self.assertEqual(obj["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
        self.assertIn("ci/a03-rtl-fix-workflow-draft/runner.py run-disposable",run)
        self.assertIn("ci/a03-geometry-receipt-draft/seal.sh phone \"$result\"",run)
        self.assertIn("ci/a03-decoder-preflight-draft/test_preflight.py . -q",run)
        self.assertIn("ci/a03-rtl-logical-offset-draft/test_candidate.py .",run)
        self.assertIn("ci/a03-rtl-fix-workflow-draft/test_runner.py . -q",run)
        self.assertNotIn("run.sh phone",run);self.assertNotIn("run.sh fold",run);self.assertNotIn("workflow_dispatch",raw)
        self.assertIn("exec >/dev/null 2>&1",run);self.assertIn("test ! -e \"$RUNNER_TEMP/a03-rtl-rebind-failed\"",steps[2]["run"])
        self.assertEqual(steps[1]["with"]["path"],"${{ runner.temp }}/a03-rtl-rebind-transfer/object.age")
        self.assertIn("a03-geo-phone-rtl-logical-offset-rebind-",steps[1]["with"]["name"])
        sp.run(["bash","-n"],input=run,text=True,check=True)
    def test_negative_scope_and_pins(self):
        raw=g.render(self.repo,PARENT)
        for kwargs in ({"message":"wrong"},{"mode":"100755"},{"extra":[("extra.md",b"x","100644")]},{"raw":raw.replace("run-disposable","decode").encode()}):
            with self.assertRaises(ValueError):g.verify(self.repo,PARENT,self.activate(**kwargs))
        for path in list(g.PINS)+[g.DIR+"/extra.py","ci/a03-geometry-host-draft/run.sh","ci/a03-geometry-receipt-draft/receipt.py","DuoReader/ReaderScreen.swift"]:
            with self.subTest(path=path),self.assertRaises(ValueError):g.render(self.repo,self.commit(PARENT,[(path,b"drift","100644")],"drift"))
        with self.assertRaises(ValueError):g.render(self.repo,self.activate())
        with self.assertRaises((ValueError,sp.CalledProcessError)):g.render(self.repo,g.ACTUAL_PARENT)
        with self.assertRaises(ValueError):g.verify(self.repo,self.commit(PARENT,[],"wrong parent"),self.activate())
    def test_actual_shallow_pretoolchain(self):
        head=self.activate();self.git("update-ref","refs/heads/offline-a03-preflight",head)
        raw=g.render(self.repo,PARENT);run=yaml.safe_load(raw)["jobs"]["verify"]["steps"][0]["run"]
        script=run.split("export DEVELOPER_DIR=",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        self.assertIn("--depth=256",script)
        for bad in (False,True):
            with tempfile.TemporaryDirectory() as folder:
                env=dict(os.environ,RUNNER_TEMP=folder,GITHUB_SHA=head);env.pop("RUNNER_DEBUG",None)
                result=sp.run(["bash","-c",script.replace("--depth=256","--depth=64") if bad else script],env=env,text=True,capture_output=True,timeout=240)
                if bad:self.assertNotEqual(result.returncode,0);self.assertNotIn("CANDIDATE OK",result.stdout)
                else:self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn("A03_REGRESSIONS OK",result.stdout);self.assertIn("CANDIDATE OK",result.stdout)
if __name__=="__main__":unittest.main()
