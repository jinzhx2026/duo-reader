"""D05 exact child and real shallow pre-native source-only checks."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml,generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True)
        cls.git("config","user.name","Offline D05 depth");cls.git("config","user.email","offline@example.invalid")
        if not g.row(cls.repo,PARENT,g.DIR):
            cls.parent=cls.commit(PARENT,[(g.DIR+"/"+n,(HERE/n).read_bytes(),"100644") for n in g.FILES],"offline exact D05 successor package")
        else:cls.parent=PARENT
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    @classmethod
    def git(cls,*a,data=None):
        return sp.check_output(["git","-C",str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
    @classmethod
    def commit(cls,parent,files,msg):
        cls.git("read-tree",parent)
        for path,raw,mode in files:
            oid=cls.git("hash-object","-w","--stdin",data=raw);cls.git("update-index","--add","--cacheinfo",f"{mode},{oid},{path}")
        return cls.git("commit-tree",cls.git("write-tree"),"-p",parent,"-m",msg)
    def child(self,parent=None,raw=None,extra=(),message=g.MESSAGE,mode="100644"):
        p=self.parent if parent is None else parent
        raw=g.render(self.repo,p)[0].encode() if raw is None else raw
        return self.commit(p,[(g.NEW,raw,mode),*extra],message)
    def test_exact_scope(self):
        raw,pins,counts=g.render(self.repo,self.parent);head=self.child();g.verify(self.repo,self.parent,head)
        self.assertEqual(len(pins),40);self.assertGreater(max(counts.values())+1,512);self.assertLess(max(counts.values())+1+8,1024)
        wf=yaml.safe_load(raw);j=wf["jobs"]["verify"];steps=j["steps"];run=steps[0]["run"]
        self.assertEqual(wf["on"]["push"],{"branches":["codex/shelf-atlas-273"],"paths":[g.NEW]})
        self.assertEqual(wf["permissions"],{});self.assertEqual(wf["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
        self.assertEqual((j["runs-on"],j["timeout-minutes"]),("xcode-27",60))
        self.assertIn("github.event.repository.private == false",j["if"]);self.assertIn("github.run_attempt == '1'",j["if"])
        self.assertIn(self.parent,j["if"]);self.assertIn(g.MESSAGE,j["if"]);self.assertIn("--depth=1024",run)
        self.assertEqual(run.count("bash ci/d05-native-runner-v2-draft/run.sh 3>&- || result=fail"),1)
        self.assertIn('bash ci/d05-native-runner-v2-draft/seal.sh "$result"',run)
        self.assertIn("test_runner.py",run);self.assertIn("capture.py prepare",run);self.assertIn('RUNNER_TEMP="$temp"',run)
        self.assertNotIn("combined35-compile-draft",run);self.assertNotIn("workflow_dispatch",raw);self.assertNotIn("secrets.",raw)
        self.assertIn("exec >/dev/null 2>&1",run);self.assertNotIn("/Applications/Xcode-27.3.app",run)
        self.assertEqual(steps[1]["with"]["path"],"$"+"{{ runner.temp }}/d05-category-depth1024-transfer/object.age")
        self.assertEqual(steps[1]["with"]["retention-days"],1)
        self.assertEqual(steps[0]["env"]["RECIPIENT"],"age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg")
        self.assertIn('test ! -e "$RUNNER_TEMP/d05-category-depth1024-failed"',steps[2]["run"])
        for step in steps:
            if "run" in step:sp.run(["bash","-n"],input=step["run"],text=True,check=True)
    def test_exact_scope_and_pin_negatives(self):
        raw=g.render(self.repo,self.parent)[0]
        for kw in ({"message":"wrong"},{"mode":"100755"},{"extra":[("wrong.md",b"x","100644")]},{"raw":raw.replace("run.sh 3>&- || result=fail","other.sh 3>&- || result=fail").encode()}):
            with self.assertRaises(RuntimeError):g.verify(self.repo,self.parent,self.child(**kw))
        for p in (g.OLD_PATH,g.OLD+"/generate.py",g.DIR+"/extra.py","ci/d05-native-runner-v2-draft/capture.py","ci/group-draft-d05/group-draft.patch","DuoReader/GroupEditor.swift"):
            with self.subTest(path=p),self.assertRaises(RuntimeError):g.render(self.repo,self.commit(self.parent,[(p,b"drift","100644")],"drift"))
        with self.assertRaises(RuntimeError):g.render(self.repo,self.child())
    def test_real_shallow_pre_native(self):
        raw,_,dist=g.render(self.repo,self.parent);self.assertGreater(max(dist.values()),512)
        head=self.child();self.git("update-ref","refs/heads/offline-d05-depth1024",head)
        run=yaml.safe_load(raw)["jobs"]["verify"]["steps"][0]["run"]
        script=run.split("export DEVELOPER_DIR=",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        self.assertIn("--depth=1024",script);self.assertNotIn("simctl",script)
        for depth in (1024,512,256):
            with self.subTest(depth=depth),tempfile.TemporaryDirectory() as folder:
                root=Path(folder).resolve();fake=root/"fake";fake.mkdir();sent=root/"SENTINEL"
                # Independent real fetch confirms shallow history and missing
                # oldest exact ancestor, not merely arithmetic reserve.
                proof=root/"proof";sp.run(["git","init","-q",str(proof)],check=True)
                sp.run(["git","-C",str(proof),"-c","credential.helper=","fetch","-q","--no-tags","--depth="+str(depth),self.repo.as_uri(),head],check=True)
                self.assertEqual(sp.check_output(["git","-C",str(proof),"rev-parse","--is-shallow-repository"]).strip(),b"true")
                present=sp.run(["git","-C",str(proof),"cat-file","-e","1cede001a6f0767e31b81f4980e47b206ff31c60^{commit}"],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode==0
                self.assertEqual(present,depth==1024)
                for n in ("xcrun","xcodebuild","swiftc","simctl","age","curl","xcodegen"):
                    p=fake/n;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
                runner=root/"runner";runner.mkdir()
                env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,PATH=str(fake)+":"+os.environ["PATH"]);env.pop("RUNNER_DEBUG",None)
                result=sp.run(["bash","-c",script.replace("--depth=1024","--depth="+str(depth))],env=env,text=True,capture_output=True,timeout=360)
                self.assertEqual(result.returncode==0,depth==1024,result.stdout+result.stderr)
                self.assertEqual("D05_V2_SOURCE_REGRESSIONS OK" in result.stdout,depth==1024)
                self.assertEqual("CANDIDATE OK" in result.stdout,depth==1024)
                self.assertFalse(sent.exists(),"native/age before toolchain")
if __name__=="__main__":unittest.main()
