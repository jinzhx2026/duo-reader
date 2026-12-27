"""Actual exact latest parent and bounded shallow source preflight; no hosted run."""
import hashlib,os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cwd=Path.cwd();cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True)
        os.chdir(cls.repo);cls.git("config","user.name","Offline E06 host only");cls.git("config","user.email","offline@example.invalid")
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
        self.assertEqual(len(pins),166);self.assertIn(g.TEMPLATE,pins);self.assertNotIn(g.NEW,pins)
        self.assertTrue({g.FREEZE,g.SOURCE_FREEZE,g.ACTUAL}<=set(values));self.assertLessEqual(max(values.values())+2,512)
        obj=yaml.safe_load(raw);job=obj["jobs"]["compile"];steps=job["steps"];run=steps[0]["run"]
        self.assertEqual(obj["on"]["push"],{"branches":["codex/shelf-atlas-273"],"paths":[g.NEW]})
        self.assertIn(PARENT,job["if"]);self.assertIn(g.MESSAGE,job["if"]);self.assertIn("github.run_attempt == '1'",job["if"])
        self.assertEqual(obj["permissions"],{});self.assertEqual(obj["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
        self.assertEqual(job["runs-on"],"xcode-27");self.assertEqual(job["timeout-minutes"],60)
        self.assertIn("--depth=512",run);self.assertIn("E06_CHAPTER_HOST_DEPENDENCY_SOURCE_ONLY_OK",run)
        self.assertIn(g.DIR+"/run.py host --ref",run);self.assertNotIn("/run.py compile --ref",run);self.assertNotIn("/run.py prepare --ref",run)
        self.assertIn("E06_CHAPTER_SNAPSHOT_PROVENANCE_HOST_OK",run);self.assertIn("E06_DEPENDENCY_REPAIR_HOST PASS",run);self.assertIn(g.MARKER,run)
        self.assertIn("E06_DEPENDENCY_REPAIR_HOST PASS",run)
        self.assertNotIn("COMBINED39_E06_B02_F05_A08_SOURCE_REGRESSIONS_OK",run);self.assertNotIn("COMBINED_HOST_FIXTURE",raw);self.assertNotIn("COMBINED39_NEW_HOST",raw);self.assertNotIn("COMBINED39_STRICT_APP",raw);self.assertNotIn("test-without-building",raw);self.assertNotIn("workflow_dispatch",raw)
        self.assertIn("exec >/dev/null 2>&1",run);self.assertIn("age --encrypt --recipient",run);self.assertIn("< ../host.log 3>&-",run);self.assertNotIn("middle omitted",run)
        self.assertEqual(steps[1]["with"]["path"],"${{ runner.temp }}/e06-chapter-host-repair-transfer/diagnostics.age")
        self.assertEqual(steps[1]["with"]["retention-days"],1);self.assertIn('test ! -e "$RUNNER_TEMP/e06-chapter-host-repair-failed"',steps[2]["run"])
        sp.run(["bash","-n"],input=run,text=True,check=True)
    def test_exact_child_and_pin_negatives(self):
        raw=g.render(PARENT)[0]
        for kw in ({"message":"wrong"},{"mode":"100755"},{"extra":[("extra.md",b"x","100644")]},{"raw":raw.replace("--depth=512","--depth=64").encode()}):
            with self.assertRaises(RuntimeError):g.verify(PARENT,self.activate(**kw))
        for path in list(g.PINS)+["ci/strict-swift-filelist-draft/filelist.py","ci/epub-chapter-provenance-v2-draft/make_fixtures.py","DuoReader/PersonalShelf.swift",g.DIR+"/extra.py"]:
            with self.subTest(path=path),self.assertRaises(RuntimeError):g.render(self.commit(PARENT,[(path,b"drift","100644")],"drift"))
        with self.assertRaises(RuntimeError):g.render(self.activate())
    def test_actual_shallow_pretoolchain(self):
        head=self.activate();self.git("update-ref","refs/heads/offline-e06-host-only",head)
        run=yaml.safe_load(g.render(PARENT)[0])["jobs"]["compile"]["steps"][0]["run"]
        script=run.split("phase=ENCRYPTOR",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        self.assertIn("--depth=512",script)
        for depth in (512,64,256):
            with tempfile.TemporaryDirectory() as temp:
                sentinel=Path(temp)/"pretoolchain-swift-ran";bin_=Path(temp)/"sentinel-bin";bin_.mkdir()
                for name in ("swiftc","swift","xcrun","xcodebuild","simctl"):
                    shim=bin_/name
                    shim.write_text('#!/bin/sh\nprintf "%s\\n" "unexpected pretoolchain native command" >> "$E06_SENTINEL"\nexit 87\n')
                    shim.chmod(0o700)
                env=dict(os.environ,RUNNER_TEMP=temp,GITHUB_SHA=head,E06_SENTINEL=str(sentinel),PATH=str(bin_)+os.pathsep+os.environ["PATH"]);env.pop("RUNNER_DEBUG",None)
                value=sp.run(["bash","-c",script.replace("--depth=512",f"--depth={depth}")],env=env,capture_output=True,text=True,timeout=360)
                self.assertFalse(sentinel.exists(),"source-only pretoolchain invoked a native Swift/toolchain command")
                if depth!=512:
                    self.assertNotEqual(value.returncode,0);self.assertNotIn("E06_CHAPTER_HOST_DEPENDENCY_SOURCE_ONLY_OK",value.stdout)
                else:
                    self.assertEqual(value.returncode,0,value.stdout+value.stderr)
                    self.assertIn("E06_HOST_REPAIR_REGRESSIONS OK",value.stdout)
                    self.assertIn("E06_CHAPTER_HOST_DEPENDENCY_SOURCE_ONLY_OK",value.stdout)
    def test_exact_synthetic_encrypted_host_outcome(self):
        age=os.environ.get("E06_TEST_AGE");keygen=os.environ.get("E06_TEST_AGE_KEYGEN")
        if not age or not keygen:self.skipTest("verified local age/keygen not supplied")
        age=Path(age).resolve();keygen=Path(keygen).resolve()
        self.assertEqual(sp.check_output([str(age),"--version"],text=True).strip(),"v1.3.1")
        run=yaml.safe_load(g.render(PARENT)[0])["jobs"]["compile"]["steps"][0]["run"]
        block="phase=E06_HOST_ONLY\n"+run.split("phase=E06_HOST_ONLY\n",1)[1]
        host=f'python3 -I -B {g.DIR}/run.py host --ref "$GITHUB_SHA"'
        labels=("E06-fixture-bytes","ZIP-source-init","ZIP-source-fetch","ZIP-source-checkout","ZIP-module","E06-dependency-repair-compile","E06-dependency-repair-fixture")
        with tempfile.TemporaryDirectory() as outer:
            outer=Path(outer).resolve();key=outer/"ephemeral.key"
            sp.run([str(keygen),"-o",str(key)],check=True,capture_output=True);recipient=sp.check_output([str(keygen),"-y",str(key)],text=True).strip()
            self.assertTrue(recipient.startswith("age1"))
            for case,expected in (("pass",True),("compile-fail",False),("missing-marker",False),("duplicate-marker",False),("late-fail",False)):
                with self.subTest(case=case):
                    top=outer/case;repo=top/"repo";repo.mkdir(parents=True);age_dir=top/"age";age_dir.mkdir();shutil.copy2(age,age_dir/"age")
                    script=top/"synthetic.py"
                    script.write_text("import sys\ncase=sys.argv[1]\nlabels="+repr(labels)+"\n"
                        "print('PRIVATE synthetic source bytes canary')\n"
                        "for label in labels:\n"
                        " print('MODULE '+label+' BEGIN')\n"
                        " if case=='compile-fail' and label=='E06-dependency-repair-compile':sys.exit(7)\n"
                        " print('MODULE '+label+' OK')\n"
                        "if case!='missing-marker':print('E06_CHAPTER_SNAPSHOT_PROVENANCE_HOST_OK')\n"
                        "if case=='duplicate-marker':print('E06_CHAPTER_SNAPSHOT_PROVENANCE_HOST_OK')\n"
                        "print('E06_DEPENDENCY_REPAIR_HOST PASS')\n"
                        "print('E06_CHAPTER_HOST_DEPENDENCY_REPAIR_OK')\n"
                        "if case=='late-fail':sys.exit(3)\n")
                    cmd=block.replace(host,'python3 -I -B '+str(script)+' '+case)
                    self.assertEqual(block.count(host),1)
                    env=dict(os.environ,RUNNER_TEMP=str(top),GITHUB_RUN_ID="12345",GITHUB_SHA=PARENT,RECIPIENT=recipient)
                    rc=sp.run(["bash","-c",'set -euo pipefail; umask 077; exec 3>&1; temp="$RUNNER_TEMP"; '+cmd],cwd=repo,env=env,capture_output=True,text=True,timeout=90)
                    self.assertEqual(rc.returncode,0,rc.stdout+rc.stderr)
                    self.assertNotIn("PRIVATE synthetic source bytes canary",rc.stdout)
                    cipher=top/"e06-chapter-host-repair-transfer"/"diagnostics.age";self.assertTrue(cipher.is_file())
                    raw=sp.check_output([str(age),"-d","-i",str(key),str(cipher)],timeout=30)
                    self.assertEqual(raw,(top/"host.log").read_bytes())
                    self.assertIn(("E06_HOST_ONLY_RUN 12345 COMMIT "+PARENT+"\n").encode(),raw)
                    self.assertTrue(raw.endswith(("E06_HOST_ONLY_OUTCOME "+("pass" if expected else "fail")+"\n").encode()))
                    self.assertIn("ENCRYPTED_E06_HOST_DIAGNOSTICS "+hashlib.sha256(cipher.read_bytes()).hexdigest(),rc.stdout)
                    self.assertEqual(g.MARKER in rc.stdout,expected)
                    step=yaml.safe_load(g.render(PARENT)[0])["jobs"]["compile"]["steps"][2]["run"]
                    terminal=sp.run(["bash","-c",step],env=env,capture_output=True,timeout=10)
                    self.assertEqual(terminal.returncode==0,expected)
if __name__=="__main__":unittest.main()
