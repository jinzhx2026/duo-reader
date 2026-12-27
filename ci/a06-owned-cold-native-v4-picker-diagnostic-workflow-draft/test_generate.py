"""Exact direct child and actual shallow source-only V4 passive diagnostic preflight; no hosted run."""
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
        os.chdir(cls.repo);cls.git("config","user.name","Offline A06 V4 picker diagnostic");cls.git("config","user.email","offline@example.invalid")
    @classmethod
    def tearDownClass(cls):os.chdir(cls.old);cls.tmp.cleanup()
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
    def test_exact_scope_and_one_gated_new_host(self):
        raw,pins,anc=g.render(PARENT);g.verify(PARENT,self.activate())
        self.assertEqual(len(pins),146);self.assertIn(g.TEMPLATE,pins);self.assertNotIn(g.NEW,pins)
        self.assertTrue({g.FAILED,g.FREEZE,g.PRECISION_FREEZE,g.V4_FREEZE}<=set(anc));self.assertLessEqual(max(anc.values())+2,512)
        obj=yaml.safe_load(raw);job=obj["jobs"]["verify"];steps=job["steps"];run=steps[0]["run"]
        self.assertEqual(obj["on"]["push"],{"branches":["codex/shelf-atlas-273"],"paths":[g.NEW]})
        self.assertIn("github.run_attempt == '1'",job["if"]);self.assertIn(PARENT,job["if"]);self.assertIn(g.MESSAGE,job["if"])
        self.assertEqual(obj["permissions"],{});self.assertEqual(obj["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
        self.assertEqual(job["runs-on"],"xcode-27");self.assertEqual(job["timeout-minutes"],60)
        self.assertIn('ci/a06-owned-cold-native-v4-picker-diagnostic-draft/run.sh "$GITHUB_SHA"',run)
        self.assertIn('ci/d09/seal.py "$result" "$GITHUB_RUN_ID" "$GITHUB_SHA"',run)
        self.assertIn("python3 -B ci/a06-owned-cold-native-v4-picker-diagnostic-draft/test_diag.py . -q",run);self.assertNotIn("test_v4.py . Tests.",run)
        self.assertNotIn("test_pure_actual_feedback_swift",run);self.assertNotIn("test_v2.py . -q",run);self.assertNotIn("test_v3.py . Tests.",run);self.assertNotIn("swiftc",run.split("export DEVELOPER_DIR=",1)[0])
        self.assertIn("source_diag.py prepare --ref",run);self.assertIn("A06_V4_PICKER_DIAGNOSTIC_SOURCE_REGRESSIONS OK",run)
        self.assertIn("/Applications/Xcode-27.3.app/Contents/Developer",run)
        self.assertIn(g.MARKER,run);self.assertIn(g.HOST,run);self.assertIn(g.HOST_SOURCE,run);self.assertIn(g.FAIL_LEDGER,run)
        self.assertIn("A06 ORIGINAL SPAN PLAUSIBILITY OK",run);self.assertIn("A06 PRECISION STEP GATE OK",run)
        self.assertIn("A06_EXACT_SOURCE_SCOPE 31_PRODUCT_2_TEST_OBSERVER_2_CAPTURE OK",run)
        self.assertNotIn("workflow_dispatch",raw);self.assertNotIn("secrets.",raw)
        self.assertIn('exec >/dev/null 2>&1',run);self.assertIn('test ! -e "$RUNNER_TEMP/a06-cold-v4-picker-diagnostic-failed"',steps[2]["run"])
        self.assertEqual(steps[1]["with"]["path"],"${{ runner.temp }}/a06-cold-v4-picker-diagnostic-transfer/object.age")
        self.assertEqual(steps[1]["with"]["retention-days"],1);self.assertEqual(steps[1]["id"],"transfer_ciphertext");self.assertEqual(steps[1]["timeout-minutes"],3);self.assertIn("steps.transfer_ciphertext.outputs",steps[2]["env"]["TRANSFER_DIGEST"])
        sp.run(["bash","-n"],input=run,text=True,check=True)
    def test_wrong_scope_and_pin_drift(self):
        raw=g.render(PARENT)[0]
        for kwargs in ({"message":"wrong"},{"mode":"100755"},{"extra":[("extra.md",b"x","100644")]},{"raw":raw.replace("--depth=512","--depth=64").encode()}):
            with self.assertRaises(RuntimeError):g.verify(PARENT,self.activate(**kwargs))
        for path in list(g.PINS)+[g.DIR+"/extra.py",g.PRECISION+"/extra.py",g.OLD+"/extra.py","ci/a06-owned-cold-native-v2-draft/v2.py","ci/d09_original_gate.py","DuoReader/ReaderScreen.swift"]:
            with self.subTest(path=path),self.assertRaises(RuntimeError):g.render(self.commit(PARENT,[(path,b"drift","100644")],"drift"))
        with self.assertRaises(RuntimeError):g.render(self.activate())
    def test_actual_shallow_pretoolchain(self):
        head=self.activate();self.git("update-ref","refs/heads/offline-a06-v4-picker-diagnostic",head)
        run=yaml.safe_load(g.render(PARENT)[0])["jobs"]["verify"]["steps"][0]["run"]
        script=run.split("export DEVELOPER_DIR=",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        self.assertIn("--depth=512",script)
        for bad in (False,True):
            with tempfile.TemporaryDirectory() as temp:
                fake=Path(temp)/"fake-bin";fake.mkdir();sentinel=Path(temp)/"NATIVE_RAN"
                for name in ("swift","swiftc","xcrun","xcodebuild","simctl","age"):
                    p=fake/name;p.write_text("#!/bin/sh\ntouch '"+str(sentinel)+"'\nexit 97\n");p.chmod(0o700)
                env=dict(os.environ,RUNNER_TEMP=temp,GITHUB_SHA=head,PATH=str(fake)+":"+os.environ["PATH"]);env.pop("RUNNER_DEBUG",None)
                result=sp.run(["bash","-c",script.replace("--depth=512","--depth=64") if bad else script],env=env,text=True,capture_output=True,timeout=360)
                self.assertFalse(sentinel.exists(),"pretoolchain native execution")
                if bad:
                    self.assertNotEqual(result.returncode,0);self.assertNotIn("CANDIDATE OK",result.stdout)
                else:
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn("A06_V4_PICKER_DIAGNOSTIC_SOURCE_REGRESSIONS OK",result.stdout);self.assertIn("CANDIDATE OK",result.stdout)
    def test_failure_only_outer_gate_cannot_turn_positive(self):
        run=yaml.safe_load(g.render(PARENT)[0])["jobs"]["verify"]["steps"][0]["run"]
        guard=run.split("phase=A06_NATIVE_GATE\n",1)[1].split("printf 'A06_NATIVE_OUTCOME",1)[0]
        rows=[g.MARKER,g.HOST,g.HOST_SOURCE,"D09 ORIGINAL SAMPLE GATE OK {}", "A06 ORIGINAL SPAN PLAUSIBILITY OK {}",g.TRACE+"{}"]
        with tempfile.TemporaryDirectory() as tmp:
            proof=Path(tmp)/"citation-proof";proof.mkdir();log=proof/"run.log"
            for initial,lines,wanted in (("pass",rows,"pass"),("pass",rows+[g.FAIL_LEDGER+"{}"],"fail"),("pass",[x.replace(g.MARKER,"A06_REAL_FILES_COLD_APPEARANCE_V4_PASS") for x in rows],"fail"),("fail",rows,"fail")):
                log.write_text("\n".join(lines)+"\n")
                output=sp.check_output(["bash","-c","set -euo pipefail\nresult="+initial+"\n"+guard+"\nprintf '%s' \"$result\""],cwd=tmp,text=True)
                self.assertEqual(output,wanted)
if __name__=="__main__":unittest.main()
