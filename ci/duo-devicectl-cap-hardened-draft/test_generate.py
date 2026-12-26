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
        cls.git("config","user.name","Offline hardened Duo capability");cls.git("config","user.email","offline@example.invalid")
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
        self.assertEqual(job["runs-on"],"xcode-27");self.assertEqual(job["timeout-minutes"],25)
        self.assertIn("ci/duo-devicectl-cap-hardened-draft/host_hardened.py 3>&-",run)
        self.assertIn('ci/d09/seal.py fail "$GITHUB_RUN_ID" "$GITHUB_SHA"',run)
        self.assertIn("STAGE0_SYNTHETIC_GATES_OK",run);self.assertIn("cipher_sha.py",run);self.assertIn("physicalDeviceEvidence",run)
        self.assertIn("CAPABILITY_STAGE0_BLOCKED_NOT_PRODUCT_PASS",run)
        self.assertNotIn("recordVideo",run);self.assertNotIn("xcodebuild",run);self.assertNotIn("workflow_dispatch",raw)
        self.assertIn("exec >/dev/null 2>&1",run);self.assertEqual(steps[2]["run"],"exit 1")
        self.assertEqual(steps[1]["with"]["path"],"${{ runner.temp }}/cap-hardened-transfer/object.age")
        self.assertIn("d09-duo-devicectl-capability-hardened-",steps[1]["with"]["name"])
        sp.run(["bash","-n"],input=run,text=True,check=True)
    def test_negative_scope_and_pins(self):
        raw=g.render(self.repo,PARENT)
        for kwargs in ({"message":"wrong"},{"mode":"100755"},{"extra":[("extra.md",b"x","100644")]},{"raw":raw.replace("host_hardened.py 3>&-","decode.py 3>&-").encode()}):
            with self.assertRaises(ValueError):g.verify(self.repo,PARENT,self.activate(**kwargs))
        for path in list(g.PINS)+[g.DIR+"/extra.py","ci/duo-devicectl-cap-probe-draft/probe.py","ci/receipt/verify.py","DuoReader/ReaderScreen.swift"]:
            with self.subTest(path=path),self.assertRaises(ValueError):g.render(self.repo,self.commit(PARENT,[(path,b"drift","100644")],"drift"))
        with self.assertRaises(ValueError):g.render(self.repo,self.activate())
        with self.assertRaises((ValueError,sp.CalledProcessError)):g.render(self.repo,g.REVIEW)
        with self.assertRaises(ValueError):g.verify(self.repo,self.commit(PARENT,[],"wrong parent"),self.activate())
    def test_bounded_growth(self):
        parent=PARENT;tree=self.git("show","-s","--format=%T",parent)
        for _ in range(45):parent=self.git("commit-tree",tree,"-p",parent,"-m","offline bounded growth")
        raw=g.render(self.repo,parent);self.assertIn("--depth=512",raw);self.assertGreater(int(self.git("rev-list","--first-parent","--count","de2f9c57f752ec1bc0b961b2becc6a8107b866e5.."+parent)),255)
        head=self.commit(parent,[(g.NEW,raw.encode(),"100644")],g.MESSAGE);g.verify(self.repo,parent,head)
        self.git("update-ref","refs/heads/offline-duo-growth",head)
        run=yaml.safe_load(raw)["jobs"]["verify"]["steps"][0]["run"]
        script=run.split("export DEVELOPER_DIR=",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        for depth in (512,256):
            with tempfile.TemporaryDirectory() as folder:
                env=dict(os.environ,RUNNER_TEMP=folder,GITHUB_SHA=head);env.pop("RUNNER_DEBUG",None)
                result=sp.run(["bash","-c",script.replace("--depth=512","--depth="+str(depth))],env=env,text=True,capture_output=True,timeout=240)
                if depth==512:self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn("STAGE0_SYNTHETIC_GATES_OK",result.stdout)
                else:self.assertNotEqual(result.returncode,0);self.assertNotIn("STAGE0_SYNTHETIC_GATES_OK",result.stdout)
    def test_actual_shallow_pretoolchain(self):
        head=self.activate();self.git("update-ref","refs/heads/offline-duo-capability-hardened",head)
        raw=g.render(self.repo,PARENT);run=yaml.safe_load(raw)["jobs"]["verify"]["steps"][0]["run"]
        script=run.split("export DEVELOPER_DIR=",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        self.assertIn("--depth=512",script)
        for bad in (False,True):
            with tempfile.TemporaryDirectory() as folder:
                env=dict(os.environ,RUNNER_TEMP=folder,GITHUB_SHA=head);env.pop("RUNNER_DEBUG",None)
                result=sp.run(["bash","-c",script.replace("--depth=512","--depth=64") if bad else script],env=env,text=True,capture_output=True,timeout=240)
                if bad:self.assertNotEqual(result.returncode,0);self.assertNotIn("STAGE0_SYNTHETIC_GATES_OK",result.stdout)
                else:self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn("STAGE0_SYNTHETIC_GATES_OK",result.stdout);self.assertIn("STAGE0_SYNTHETIC_GATES_OK",result.stdout)
if __name__=="__main__":unittest.main()
