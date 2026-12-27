"""Actual exact latest parent and bounded shallow source preflight; no hosted run."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cwd=Path.cwd();cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True)
        os.chdir(cls.repo);cls.git("config","user.name","Offline A06 precision");cls.git("config","user.email","offline@example.invalid")
    @classmethod
    def tearDownClass(cls):os.chdir(cls.cwd);cls.tmp.cleanup()
    @classmethod
    def git(cls,*args,data=None):
        return sp.check_output(["git","-C",str(cls.repo),*args],input=data,stderr=sp.DEVNULL).decode().strip()
    def commit(self,parent,files,message):
        self.git("read-tree",parent)
        for path,raw,mode in files:
            oid=self.git("hash-object","-w","--stdin",data=raw);self.git("update-index","--add","--cacheinfo",f"{mode},{oid},{path}")
        return self.git("commit-tree",self.git("write-tree"),"-p",parent,"-m",message)
    def activate(self,raw=None,extra=(),message=g.MESSAGE,mode="100644"):
        data=g.render(PARENT)[0].encode() if raw is None else raw
        return self.commit(PARENT,[(g.NEW,data,mode),*extra],message)
    def test_exact_scope_and_no_old_host_rerun(self):
        raw,pins,values=g.render(PARENT);g.verify(PARENT,self.activate())
        self.assertEqual(len(pins),136);self.assertIn(g.TEMPLATE,pins);self.assertNotIn(g.NEW,pins)
        self.assertTrue({g.FREEZE,g.SOURCE_FREEZE,g.ACTUAL}<=set(values));self.assertLessEqual(max(values.values())+2,512)
        obj=yaml.safe_load(raw);job=obj["jobs"]["compile"];steps=job["steps"];run=steps[0]["run"]
        self.assertEqual(obj["on"]["push"],{"branches":["codex/shelf-atlas-273"],"paths":[g.NEW]})
        self.assertIn(PARENT,job["if"]);self.assertIn(g.MESSAGE,job["if"]);self.assertIn("github.run_attempt == '1'",job["if"])
        self.assertEqual(obj["permissions"],{});self.assertEqual(obj["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
        self.assertEqual(job["runs-on"],"xcode-27");self.assertEqual(job["timeout-minutes"],150)
        self.assertIn("--depth=512",run);self.assertIn("A06_BRIGHTNESS_PRECISION_36_SOURCE_REGRESSIONS OK",run)
        self.assertIn(g.DIR+"/run.py compile --ref",run);self.assertNotIn(g.OLD+"/run.py compile --ref",run)
        self.assertIn("A06_PAPER_BRIGHTNESS_PRECISION_HOST_OK",run);self.assertIn("A06_PRECISION_STRICT_APP PASS",run);self.assertIn(g.MARKER,run)
        self.assertIn("PRIOR_ACTUAL_COMBINED36_RUN 52008882181 ALL5_AND_STRICT_APP_PASS",run)
        self.assertNotIn("test_check.py . -q",run);self.assertNotIn("COMBINED_HOST_FIXTURE",raw);self.assertNotIn("test-without-building",raw);self.assertNotIn("workflow_dispatch",raw)
        self.assertIn("exec >/dev/null 2>&1",run);self.assertIn("age --encrypt --recipient",run)
        self.assertEqual(steps[1]["with"]["path"],"${{ runner.temp }}/a06-precision36-transfer/diagnostics.age")
        self.assertEqual(steps[1]["with"]["retention-days"],1);self.assertIn('test ! -e "$RUNNER_TEMP/a06-precision36-failed"',steps[2]["run"])
        sp.run(["bash","-n"],input=run,text=True,check=True)
    def test_exact_child_and_pin_negatives(self):
        raw=g.render(PARENT)[0]
        for kw in ({"message":"wrong"},{"mode":"100755"},{"extra":[("extra.md",b"x","100644")]},{"raw":raw.replace("--depth=512","--depth=64").encode()}):
            with self.assertRaises(RuntimeError):g.verify(PARENT,self.activate(**kw))
        for path in list(g.PINS)+["ci/strict-swift-filelist-draft/filelist.py","ci/epub-chapter-provenance-v2-draft/make_fixtures.py","DuoReader/PersonalShelf.swift",g.SOURCE+"/extra.swift",g.DIR+"/extra.py"]:
            with self.subTest(path=path),self.assertRaises(RuntimeError):g.render(self.commit(PARENT,[(path,b"drift","100644")],"drift"))
        with self.assertRaises(RuntimeError):g.render(self.activate())
    def test_actual_shallow_pretoolchain(self):
        head=self.activate();self.git("update-ref","refs/heads/offline-a06-precision36",head)
        run=yaml.safe_load(g.render(PARENT)[0])["jobs"]["compile"]["steps"][0]["run"]
        script=run.split("phase=ENCRYPTOR",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        self.assertIn("--depth=512",script)
        for depth in (512,64,256):
            with tempfile.TemporaryDirectory() as temp:
                sentinel=Path(temp)/"pretoolchain-swift-ran";bin_=Path(temp)/"sentinel-bin";bin_.mkdir()
                for name in ("swiftc","swift","xcrun","xcodebuild","simctl"):
                    shim=bin_/name
                    shim.write_text('#!/bin/sh\nprintf "%s\\n" "unexpected pretoolchain native command" >> "$A06_SENTINEL"\nexit 87\n')
                    shim.chmod(0o700)
                env=dict(os.environ,RUNNER_TEMP=temp,GITHUB_SHA=head,A06_SENTINEL=str(sentinel),PATH=str(bin_)+os.pathsep+os.environ["PATH"]);env.pop("RUNNER_DEBUG",None)
                value=sp.run(["bash","-c",script.replace("--depth=512",f"--depth={depth}")],env=env,capture_output=True,text=True,timeout=360)
                self.assertFalse(sentinel.exists(),"source-only pretoolchain invoked a native Swift/toolchain command")
                if depth!=512:
                    self.assertNotEqual(value.returncode,0);self.assertNotIn("A06_BRIGHTNESS_PRECISION_36_SOURCE_ONLY_OK",value.stdout)
                else:
                    self.assertEqual(value.returncode,0,value.stdout+value.stderr)
                    self.assertIn("A06_PRECISION_NEW_SOURCE_AND_RUNNER_REGRESSIONS OK",value.stdout)
                    self.assertIn("A06_BRIGHTNESS_PRECISION_36_SOURCE_REGRESSIONS OK",value.stdout)
                    self.assertIn("A06_BRIGHTNESS_PRECISION_36_SOURCE_ONLY_OK",value.stdout)
if __name__=="__main__":unittest.main()
