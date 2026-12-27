"""Real shallow512 static A02 midpoint outer preflight and synthetic native-outcome control."""
import os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
HERE=Path(__file__).resolve().parent
def git(repo,*a):return sp.check_output(["git","-C",str(repo),*a],stderr=sp.DEVNULL).decode().strip()
def commit(repo,message,*paths):
    git(repo,"add",*paths);git(repo,"-c","user.name=Offline A02","-c","user.email=offline@example.invalid","commit","-qm",message);return git(repo,"rev-parse","HEAD")
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.top=Path(cls.tmp.name).resolve();cls.repo=cls.top/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True)
        git(cls.repo,"checkout","-q","--detach",PARENT)
        folder=cls.repo/g.DIR
        if folder.exists():
            for n in ("README.md","generate.py","test_wiring.py"):
                assert (folder/n).read_bytes()==(HERE/n).read_bytes()
            cls.parent=PARENT
        else:
            folder.mkdir()
            for p in HERE.iterdir():
                if p.is_file():shutil.copy(p,folder/p.name)
            cls.parent=commit(cls.repo,"Synthetic source-only A02 midpoint outer",g.DIR)
        cls.text,cls.pins,cls.counts=g.render(cls.repo,cls.parent)
        cls.wf=yaml.safe_load(cls.text);cls.script=cls.wf["jobs"]["verify"]["steps"][0]["run"]
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_exact_scope_and_private_native_only(self):
        wf=self.wf;job=wf["jobs"]["verify"];steps=job["steps"];script=self.script
        self.assertEqual(wf["on"]["push"],{"branches":["codex/shelf-atlas-273"],"paths":[g.NEW]})
        self.assertEqual(wf["permissions"],{})
        self.assertEqual(wf["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
        self.assertEqual(job["runs-on"],"xcode-27");self.assertEqual(job["timeout-minutes"],120)
        self.assertIn("github.run_attempt == '1'",job["if"]);self.assertIn("!cancelled()",job["if"]);self.assertIn(self.parent,job["if"]);self.assertIn(g.MESSAGE,job["if"])
        self.assertEqual(script.count("bash "+g.RUNNER+"/run.sh"),1);self.assertEqual(script.count("bash "+g.RUNNER+"/seal.sh"),1)
        self.assertNotIn("swiftc",script.split("phase=TOOLCHAIN",1)[0]);self.assertNotIn("f05-direct-topic-receipt",script)
        self.assertIn('RUNNER_TEMP="$temp"',script);self.assertIn("A02MID_NATIVE_STRUCTURAL_PASS",script)
        self.assertIn("A02MID ORIGINAL SAMPLE GATE OK",script);self.assertIn("A02MID CIPHERTEXT SHA256",script)
        self.assertIn("test -d \"$DEVELOPER_DIR\"",script);self.assertNotIn("Xcode-27.3.app",script)
        self.assertEqual(steps[1]["with"]["path"],"${{ runner.temp }}/a02midpoint-transfer-${{ github.run_id }}/object.age")
        self.assertEqual(steps[1]["id"],"transfer_ciphertext");self.assertEqual(steps[1]["timeout-minutes"],3)
        self.assertIn("steps.transfer_ciphertext.outputs",steps[2]["env"]["TRANSFER_DIGEST"])
        self.assertIn("a02midpoint-transfer-$GITHUB_RUN_ID/object.age",steps[3]["run"])
        self.assertLess(max(self.counts.values()),512);self.assertGreater(len(self.pins),126)
        self.assertIn(g.RUNNER+"/runner.py",self.pins);self.assertIn(g.TEMPLATE,self.pins)
        sp.run(["bash","-n"],input=script.encode(),check=True)
        (self.repo/g.NEW).write_text(self.text)
        head=commit(self.repo,g.MESSAGE,g.NEW);g.verify(self.repo,self.parent,head)
        with self.assertRaises(ValueError):g.render(self.repo,head)
        git(self.repo,"reset","--hard",self.parent)
        (self.repo/g.NEW).write_text(self.text)
        p=self.repo/g.RUNNER/"receipt.py";p.write_bytes(p.read_bytes()+b"\n")
        wrong=commit(self.repo,g.MESSAGE,g.NEW,g.RUNNER+"/receipt.py")
        with self.assertRaises(ValueError):g.verify(self.repo,self.parent,wrong)
        with self.assertRaises(ValueError):g.render(self.repo,wrong)
        git(self.repo,"reset","--hard",self.parent)
        (self.repo/g.NEW).write_text(self.text)
        (self.repo/g.NEW).chmod(0o755)
        wrong=commit(self.repo,g.MESSAGE,g.NEW)
        with self.assertRaises(ValueError):g.verify(self.repo,self.parent,wrong)
        git(self.repo,"reset","--hard",self.parent)
        (self.repo/g.NEW).write_text(self.text)
        (self.repo/g.NEW).chmod(0o644)
        wrong=commit(self.repo,"Wrong A02 midpoint trigger",g.NEW)
        with self.assertRaises(ValueError):g.verify(self.repo,self.parent,wrong)
        git(self.repo,"reset","--hard",self.parent)
    def test_real_shallow512_source_only_no_swift(self):
        git(self.repo,"reset","--hard",self.parent);(self.repo/g.NEW).write_text(self.text);head=commit(self.repo,g.MESSAGE,g.NEW)
        body=self.script.split("phase=TOOLCHAIN\n",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        with tempfile.TemporaryDirectory(dir=self.top) as d:
            top=Path(d).resolve();real=top/"real";real.mkdir(mode=0o700);alias=top/"alias";alias.symlink_to(real,target_is_directory=True)
            fake=top/"fake";fake.mkdir();sentinel=top/"NATIVE_WAS_RUN"
            for n in ("swiftc","xcrun","xcodebuild"):
                p=fake/n;p.write_text("#!/bin/sh\ntouch '"+str(sentinel)+"'\nexit 97\n");p.chmod(0o700)
            for depth,expected in ((512,True),(64,False)):
                with tempfile.TemporaryDirectory(dir=real) as t:
                    env={**os.environ,"RUNNER_TEMP":t,"GITHUB_SHA":head,"GITHUB_RUN_ID":"123","TMPDIR":str(alias),"PATH":str(fake)+":"+os.environ["PATH"]}
                    env.pop("RUNNER_DEBUG",None)
                    z=sp.run(["bash","-c",body.replace("--depth=512","--depth="+str(depth))],env=env,text=True,capture_output=True,timeout=360)
                    self.assertEqual(z.returncode==0,expected,z.stdout+z.stderr)
                    self.assertFalse(sentinel.exists())
                    if expected:
                        self.assertEqual(z.stdout.count(" PASS exit=0"),3);self.assertIn("A02 MIDPOINT UI AND NATIVE SOURCE REGRESSIONS OK",z.stdout);self.assertEqual(z.stderr,"")
                    else:self.assertNotIn("A02 MIDPOINT UI AND NATIVE SOURCE REGRESSIONS OK",z.stdout)
        git(self.repo,"reset","--hard",self.parent)
    def test_private_failure_and_seal_downgrade(self):
        script=self.script;prefix=script.split("phase=SOURCE_STATIC\n",1)[1].split("run_regression UI",1)[0]
        with tempfile.TemporaryDirectory() as d:
            z=sp.run(["bash","-s"],input=("set -euo pipefail\numask 077\nexec 3>&1\nexec >/dev/null 2>&1\ntemp="+str(Path(d).resolve())+"\n"+prefix+"run_regression PROBE test.py bash -c 'echo RAW_PRIVATE_SENTINEL; echo RAW_PRIVATE_SENTINEL >&2; exit 7'\n").encode(),capture_output=True)
            self.assertEqual(z.returncode,7);self.assertIn(b"FAIL exit=7",z.stdout);self.assertNotIn(b"RAW_PRIVATE_SENTINEL",z.stdout+z.stderr)
        native="phase=NATIVE\n"+script.split("phase=NATIVE\n",1)[1].split("phase=SEALED\n",1)[0]
        for succeeds in (False,True):
            with tempfile.TemporaryDirectory() as d:
                top=Path(d).resolve();folder=top/g.RUNNER;folder.mkdir(parents=True);transfer=top/"transfer";transfer.mkdir()
                command='mkdir -m 700 citation-proof\nprintf "%s\\n" "A02MID_NATIVE_STRUCTURAL_PASS" "A02MID ORIGINAL SAMPLE GATE OK {}" "A02MID_OBSERVED initial h" "A02MID_OBSERVED midpoint h" "A02MID_OBSERVED stopped h" "A02MID_OBSERVED cold h" "A02MID_OBSERVED final h" > citation-proof/run.log' if succeeds else 'echo RAW_PRIVATE_FAILURE; exit 7'
                (folder/"run.sh").write_text(command+"\n")
                (folder/"seal.sh").write_text('if [[ "$1" == pass ]]; then exit 8; fi\nprintf "%s" "$1" > "$3/object.age"\n')
                env={**os.environ,"GITHUB_RUN_ID":"123","GITHUB_SHA":"a"*40}
                head='set -euo pipefail\numask 077\nexec 3>&1\nexec >/dev/null 2>&1\n'+f'temp="{top}"\ntransfer="{transfer}"\nrunner_account=offline\nDEVELOPER_DIR=/fake\n'
                check='test "$result" = fail\nprintf "%s" "$result" >&3\n'
                z=sp.run(["bash","-s"],input=(head+native+check).encode(),cwd=top,env=env,capture_output=True)
                self.assertEqual(z.returncode,0,z.stdout+z.stderr);self.assertEqual(z.stdout,b"fail");self.assertEqual((transfer/"object.age").read_text(),"fail")
                if not succeeds:self.assertIn("RAW_PRIVATE_FAILURE",(top/"citation-proof/run.log").read_text())
if __name__=="__main__":unittest.main()
