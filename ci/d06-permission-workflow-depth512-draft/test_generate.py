"""Actual shallow512 D06 pretoolchain, one-path scope, private transfer negatives."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=Path.cwd();cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True)
        os.chdir(cls.repo)
        cls.git("config","user.name","Offline D06");cls.git("config","user.email","offline@example.invalid")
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
        self.assertEqual(len(pins),117);self.assertLess(max(anc.values())+8,512);self.assertIn(g.FREEZE,anc);self.assertIn(g.SOURCE_FREEZE,anc)
        obj=yaml.safe_load(raw);job=obj["jobs"]["verify"];steps=job["steps"];run=steps[0]["run"]
        self.assertEqual(obj["on"]["push"],{"branches":["codex/shelf-atlas-273"],"paths":[g.NEW]})
        self.assertIn("github.run_attempt == '1'",job["if"]);self.assertIn(PARENT,job["if"]);self.assertIn(g.MESSAGE,job["if"])
        self.assertEqual(obj["permissions"],{});self.assertEqual(obj["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
        self.assertIn('ci/d06-permission-runner-v2-draft/native.py run-disposable "$GITHUB_SHA"',run)
        self.assertIn('ci/d06-permission-runner-v2-draft/seal.sh phone "$result"',run)
        self.assertIn('ci/d06-permission-native-draft/test_candidate.py . -q',run)
        self.assertIn('ci/d06-permission-runner-v2-draft/test_native.py . -q',run)
        self.assertIn('D06 ORIGINAL SAMPLE GATE OK',run);self.assertIn('D06 ORIGINAL SPAN PLAUSIBILITY OK',run)
        self.assertNotIn('run.py compile',run);self.assertIn('D06_EXACT_31_SOURCE_AND_CAPTURE_PREPARED OK',run)
        self.assertNotIn("workflow_dispatch",raw);self.assertNotIn("secrets.",raw)
        self.assertIn('exec >/dev/null 2>&1',run);self.assertIn('test ! -e "$runner_temp/d06-permission-depth512-failed-$GITHUB_RUN_ID"',steps[2]["run"]);self.assertIn('TRANSFER_DIGEST',steps[2]["run"])
        self.assertEqual(steps[1]["with"]["path"],"${{ runner.temp }}/d06-permission-depth512-transfer-${{ github.run_id }}/object.age")
        self.assertEqual(steps[1]["with"]["retention-days"],1);self.assertEqual(job["runs-on"],"xcode-27")
        for step in (steps[0],steps[2],steps[3]):sp.run(["bash","-n"],input=step["run"],text=True,check=True)
    def test_wrong_scope_input_and_future_combined(self):
        raw=g.render(PARENT)[0]
        for kwargs in ({"message":"wrong"},{"mode":"100755"},{"extra":[("extra.md",b"x","100644")]},{"raw":raw.replace("run-disposable","decode").encode()}):
            with self.assertRaises(RuntimeError):g.verify(PARENT,self.activate(**kwargs))
        for path in list(g.PINS)+list(g.OLD_PINS)+[g.DIR+"/extra.py"]+["ci/d06-permission-native-draft/extra.py","ci/d06-permission-runner-v2-draft/extra.py","ci/second-batch-compile-draft/manifest.json","ci/d09_original_gate.py","ci/reader-tools-draft/reader-tools.patch","DuoReader/ReaderScreen.swift"]:
            with self.subTest(path=path),self.assertRaises(RuntimeError):g.render(self.commit(PARENT,[(path,b"drift","100644")],"drift"))
        with self.assertRaises(RuntimeError):g.render(self.activate())
        # The separately reviewed combined compile may be activated later;
        # that path alone must not consume this independent native route.
        later=self.commit(PARENT,[(".github/workflows/duo-combined36-d04-consumer-strict-compile.yml",b"synthetic unrelated workflow","100644")],"synthetic combined activation")
        self.assertIn(later,g.render(later)[0])
    def test_actual_shallow_pretoolchain(self):
        head=self.activate();self.git("update-ref","refs/heads/offline-d06-native-depth512",head)
        run=yaml.safe_load(g.render(PARENT)[0])["jobs"]["verify"]["steps"][0]["run"]
        script=run.split("export DEVELOPER_DIR=",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        self.assertIn("--depth=512",script);self.assertIn('runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"',script)
        for depth in (512,256,64):
            with tempfile.TemporaryDirectory() as folder:
                root=Path(folder);physical=root/"physical";physical.mkdir();runner=root/"runner";runner.symlink_to(physical,target_is_directory=True);fake=root/"fake";fake.mkdir();sent=root/"sentinel"
                for tool in ("xcrun","xcodebuild","swiftc","simctl","age","curl","xcodegen"):
                    q=fake/tool;q.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");q.chmod(0o700)
                env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,GITHUB_RUN_ID="123",PATH=str(fake)+":"+os.environ["PATH"]);env.pop("RUNNER_DEBUG",None)
                result=sp.run(["bash","-c",script.replace("--depth=512","--depth="+str(depth))],env=env,text=True,capture_output=True,timeout=420)
                self.assertFalse(sent.exists());self.assertFalse(any(x.name.startswith("d06-permission-depth512.") for x in physical.iterdir()))
                if depth!=512:self.assertNotEqual(result.returncode,0);self.assertNotIn("CANDIDATE OK",result.stdout)
                else:self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn("D06_SOURCE_AND_RECEIPT_REGRESSIONS OK",result.stdout);self.assertIn("CANDIDATE OK",result.stdout)
    def test_transfer_scope(self):
        steps=yaml.safe_load(g.render(PARENT)[0])["jobs"]["verify"]["steps"]
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);owned=root/"d06-permission-depth512-transfer-123";owned.mkdir();(owned/"object.age").write_bytes(b"synthetic")
            other=root/"d06-permission-depth512-transfer-456";other.mkdir();(other/"object.age").write_bytes(b"untouched")
            mark=root/"d06-permission-depth512-failed-123";othermark=root/"d06-permission-depth512-failed-456";othermark.touch()
            for outcome,ident,digest,failed,want in (("success","123","a"*64,False,0),("success","123","a"*64,True,1),("failure","123","a"*64,False,1),("success","","a"*64,False,1),("success","123","bad",False,1)):
                mark.unlink(missing_ok=True)
                if failed:mark.touch()
                env=dict(os.environ,RUNNER_TEMP=folder,GITHUB_RUN_ID="123",TRANSFER_OUTCOME=outcome,TRANSFER_ID=ident,TRANSFER_DIGEST=digest)
                self.assertEqual(sp.run(["bash","-c",steps[2]["run"]],env=env).returncode==0,want==0)
            mark.touch()
            sp.run(["bash","-c",steps[3]["run"]],env=dict(os.environ,RUNNER_TEMP=folder,GITHUB_RUN_ID="123"),check=True)
            self.assertFalse(owned.exists());self.assertFalse(mark.exists());self.assertTrue(othermark.exists());self.assertEqual((other/"object.age").read_bytes(),b"untouched")
if __name__=="__main__":unittest.main()
