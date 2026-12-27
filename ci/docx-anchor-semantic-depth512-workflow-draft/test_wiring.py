"""Real exact local shallow512/256/64 pretoolchain and native-tail identity; no Mac."""
from pathlib import Path
import os,shutil,subprocess as sp,sys,tempfile,unittest,re
import yaml
import generate as g
REPO=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
def git(repo,*a):return sp.check_output(["git","-C",str(repo),*a],stderr=sp.DEVNULL).decode().strip()
def commit(repo,msg,*paths):
    git(repo,"add",*paths);git(repo,"-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm",msg);return git(repo,"rev-parse","HEAD")
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.top=Path(cls.temp.name).resolve();cls.repo=cls.top/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(cls.repo)],check=True)
        git(cls.repo,"checkout","-q","--detach",PARENT)
        folder=cls.repo/g.DIR
        if not folder.exists():
            folder.mkdir()
            for n in g.FILES:shutil.copy(HERE/n,folder/n)
            cls.parent=commit(cls.repo,"source-only offline DOCX depth512",g.DIR)
        else:
            for n in g.FILES:assert (folder/n).read_bytes()==(HERE/n).read_bytes()
            cls.parent=PARENT
        cls.saved=Path.cwd();os.chdir(cls.repo)
        cls.text,cls.pins=g.render(cls.parent)
        cls.wf=yaml.safe_load(cls.text);cls.script=cls.wf["jobs"]["verify"]["steps"][0]["run"]
    @classmethod
    def tearDownClass(cls):
        os.chdir(cls.saved);cls.temp.cleanup()
    def reset(self):git(self.repo,"reset","--hard",self.parent)
    def child(self,mode=0o644,message=g.MESSAGE):
        p=self.repo/g.NEW;p.write_text(self.text);p.chmod(mode)
        return commit(self.repo,message,g.NEW)
    def test_exact_old_tail_and_new_scope(self):
        self.reset();wf=self.wf;job=wf["jobs"]["verify"];steps=job["steps"];script=self.script
        self.assertEqual(wf["on"]["push"],{"branches":["codex/shelf-atlas-273"],"paths":[g.NEW]})
        self.assertEqual(wf["permissions"],{});self.assertEqual(wf["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
        self.assertEqual(job["runs-on"],"xcode-27");self.assertEqual(job["timeout-minutes"],180)
        self.assertIn("github.run_attempt == '1'",job["if"]);self.assertIn(self.parent,job["if"]);self.assertIn(g.MESSAGE,job["if"])
        self.assertEqual(len(self.pins),96);self.assertIn("--depth=512 ",script)
        self.assertEqual(script.count("D09 ORIGINAL SAMPLE GATE OK "),1)
        self.assertEqual(script.count("python3 -I -B "+g.OLD+"/run.py 3>&-"),1)
        self.assertIn('ci/d09/seal.py "$result"',script);self.assertIn('age --encrypt --recipient "$RECIPIENT"',script)
        self.assertIn('D09 DOCX ANCHOR PARSER_DECODER_BINDING_OK',script)
        self.assertEqual(steps[1]["id"],"transfer");self.assertEqual(steps[1]["timeout-minutes"],3);self.assertIn("steps.transfer.outputs.artifact-digest",steps[2]["env"]["TRANSFER_DIGEST"])
        sp.run(["bash","-n"],input=script.encode(),check=True)
        # Independently render old exact semantic source using a depth-only
        # temporary function transform; compare native/receipt shell bytes.
        b=g.module(g.blob(self.parent,g.GEN),g.GEN,"offline_prior")
        old=b.old_generator
        def load(ref):
            old(ref)
            raw=g.blob(ref,g.BASE_GEN).decode()
            return g.module(g.once(raw,"for n in (128,256)","for n in (512,)"),g.BASE_GEN,"offline_prior_depth")
        b.old_generator=load
        oldtext=b.render(self.parent)
        marker="          phase=NATIVE\n";end="      - name: Transfer one ciphertext\n"
        self.assertEqual(oldtext.split(marker)[1].split(end)[0],self.text.split(marker)[1].split(end)[0])
        child=self.child();g.verify(self.parent,child)
        with self.assertRaises(RuntimeError):g.render(child)
        self.reset();bad=self.child(mode=0o755)
        with self.assertRaises(RuntimeError):g.verify(self.parent,bad)
        self.reset();bad=self.child(message="Wrong trigger")
        with self.assertRaises(RuntimeError):g.verify(self.parent,bad)
        self.reset();p=self.repo/g.PICKER/"picker.py";p.write_bytes(p.read_bytes()+b"\n");bad=commit(self.repo,"tampered frozen picker",g.PICKER)
        with self.assertRaises(RuntimeError):g.render(bad)
        self.reset()
    def test_real_shallow512_pretoolchain(self):
        self.reset();head=self.child();body=self.script.split("phase=TOOLCHAIN\n",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        for depth,expected in ((512,True),(256,False),(64,False)):
            top=self.top/("fetch"+str(depth));top.mkdir();temp=top/"runner";temp.mkdir();fake=top/"fake";fake.mkdir();sentinel=top/"NATIVE_WAS_RUN"
            alias=top/"tmpalias";alias.symlink_to(temp,target_is_directory=True)
            for n in ("swiftc","xcodebuild","xcrun","age"):
                p=fake/n;p.write_text("#!/bin/sh\ntouch '"+str(sentinel)+"'\nexit 97\n");p.chmod(0o700)
            env={**os.environ,"RUNNER_TEMP":str(temp),"TMPDIR":str(alias),"GITHUB_SHA":head,"GITHUB_RUN_ID":"123","PATH":str(fake)+":"+os.environ["PATH"]}
            env.pop("RUNNER_DEBUG",None)
            proc=sp.run(["bash","-c",body.replace("--depth=512","--depth="+str(depth))],env=env,text=True,capture_output=True,timeout=360)
            self.assertEqual(proc.returncode==0,expected,proc.stdout+proc.stderr)
            self.assertFalse(sentinel.exists())
            if expected:
                self.assertEqual(proc.stdout.count(" PASS exit=0"),14);self.assertIn("CANDIDATE OK",proc.stdout);self.assertEqual(proc.stderr,"")
            else:self.assertNotIn("CANDIDATE OK",proc.stdout)
        self.reset()
if __name__=="__main__":unittest.main()
