"""Actual shallow D04 producer pretoolchain, exact one-path child and pin negatives."""
import os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();INPUT_PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent;PARENT=INPUT_PARENT
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global PARENT
        cls.old=Path.cwd();cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True)
        os.chdir(cls.repo)
        cls.git("config","user.name","Offline D04");cls.git("config","user.email","offline@example.invalid")
        cls.git("checkout","-q","--detach",INPUT_PARENT);folder=cls.repo/g.FOLDER;folder.mkdir(exist_ok=True)
        for n in ("README.md","generate.py","test_generate.py"):shutil.copyfile(HERE/n,folder/n)
        if cls.git("status","--porcelain","--untracked-files=all","--",g.FOLDER):cls.git("add","--",g.FOLDER);cls.git("commit","-qm","offline D04 producer V2 generator source only")
        PARENT=cls.git("rev-parse","HEAD")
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
        self.assertEqual(len(pins),g.EXPECTED_PIN_COUNT);self.assertIn(g.FROZEN,anc);self.assertIn(g.UI_FREEZE,anc)
        obj=yaml.safe_load(raw);job=obj["jobs"]["verify"];steps=job["steps"];run=steps[0]["run"]
        self.assertEqual(obj["on"]["push"],{"branches":["codex/shelf-atlas-273"],"paths":[g.NEW]})
        self.assertIn("github.run_attempt == '1'",job["if"]);self.assertIn(PARENT,job["if"]);self.assertIn(g.MESSAGE,job["if"])
        self.assertEqual(obj["permissions"],{});self.assertEqual(obj["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
        self.assertIn('ci/d04-producer-v2-draft/run.sh',run);self.assertIn('seal.sh "$result"',run)
        self.assertIn('test_runner.py',run);self.assertIn('sys.path.insert(0,str(p.parent))',run);self.assertIn('RUNNER_TEMP="$temp"',run);self.assertIn('ci/combined35-compile-draft/run.py check --ref',run)
        self.assertNotIn('ci/combined35-compile-draft/run.py compile',run);self.assertNotIn('ci/combined35-compile-draft/run.py prepare',run)
        self.assertNotIn("workflow_dispatch",raw);self.assertNotIn("secrets.",raw)
        self.assertNotIn("/Applications/Xcode-27.3.app",run)
        self.assertNotIn("testDuoCoverRemoveSelectedRackAndCollapse",run)
        self.assertEqual(run.count("bash ci/d04-producer-v2-draft/run.sh 3>&- || result=fail"),1)
        self.assertIn('D04 PRODUCER V2 CIPHERTEXT SHA256',run);self.assertIn('cipher_sha.py',run);self.assertIn('export TMPDIR="$temp"',run)
        self.assertIn('exec >/dev/null 2>&1',run);self.assertIn('test ! -e "$RUNNER_TEMP/d04-removal-v2-failed"',steps[2]["run"])
        self.assertEqual(steps[1]["with"]["path"],"${{ runner.temp }}/d04-removal-v2-transfer/object.age")
        self.assertEqual(steps[1]["with"]["retention-days"],1);self.assertEqual(job["runs-on"],"xcode-27")
        sp.run(["bash","-n"],input=run,text=True,check=True)
    def test_wrong_scope_input_and_future_combined(self):
        raw=g.render(PARENT)[0]
        for kwargs in ({"message":"wrong"},{"mode":"100755"},{"extra":[("extra.md",b"x","100644")]},{"raw":raw.replace("ci/d04-producer-v2-draft/run.sh","ci/d04-producer-v2-draft/other.sh").encode()}):
            with self.assertRaises(RuntimeError):g.verify(PARENT,self.activate(**kwargs))
        for path in list(g.PINS)+["ci/d04-native-ui-draft/extra.py","ci/d04-producer-v2-draft/extra.py","ci/combined35-compile-draft/manifest.json","ci/d09_original_gate.py","ci/reader-tools-draft/reader-tools.patch","DuoReader/ReaderScreen.swift"]:
            with self.subTest(path=path),self.assertRaises(RuntimeError):g.render(self.commit(PARENT,[(path,b"drift","100644")],"drift"))
        with self.assertRaises(RuntimeError):g.render(self.activate())
        # The separately reviewed combined compile may be activated later;
        # that path alone must not consume this independent native route.
        later=self.commit(PARENT,[(".github/workflows/duo-combined35-e02-a06-a07-d04-a03-compile.yml",b"synthetic unrelated workflow","100644")],"synthetic combined activation")
        self.assertIn(later,g.render(later)[0])
    def test_actual_shallow_pretoolchain(self):
        head=self.activate();self.git("update-ref","refs/heads/offline-d04-native",head)
        run=yaml.safe_load(g.render(PARENT)[0])["jobs"]["verify"]["steps"][0]["run"]
        script=run.split("export DEVELOPER_DIR=",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        self.assertIn("--depth=256",script)
        real=Path(self.tmp.name).resolve()/"real";real.mkdir();alias=Path(self.tmp.name).resolve()/"alias";alias.symlink_to(real,target_is_directory=True)
        for bad in (False,True):
            with tempfile.TemporaryDirectory(dir=alias) as folder:
                env=dict(os.environ,RUNNER_TEMP=folder,GITHUB_SHA=head,TMPDIR=str(alias));env.pop("RUNNER_DEBUG",None)
                result=sp.run(["bash","-c",script.replace("--depth=256","--depth=64") if bad else script],env=env,text=True,capture_output=True,timeout=300)
                if bad:self.assertNotEqual(result.returncode,0);self.assertNotIn("CANDIDATE OK",result.stdout)
                else:self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn("D04_PRODUCER_V2_SOURCE_REGRESSIONS OK",result.stdout);self.assertIn("CANDIDATE OK",result.stdout)
if __name__=="__main__":unittest.main()
