"""Offline exact one-case child, pinned encrypted-only route and real shallow test."""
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
        os.chdir(cls.repo);cls.git("config","user.name","Offline import");cls.git("config","user.email","offline@example.invalid")
    @classmethod
    def tearDownClass(cls):os.chdir(cls.old);cls.tmp.cleanup()
    @classmethod
    def git(cls,*args,data=None):return sp.check_output(["git","--no-replace-objects","-C",str(cls.repo),*args],input=data,stderr=sp.DEVNULL).decode().strip()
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
        self.assertEqual(len(pins),151);self.assertIn(g.FROZEN,anc);self.assertIn(g.SOURCE_REF,anc);self.assertIn(g.SOURCE_ANCHOR,anc)
        obj=yaml.safe_load(raw);job=obj["jobs"]["verify"];steps=job["steps"];run=steps[0]["run"]
        self.assertEqual(obj["on"]["push"],{"branches":["codex/shelf-atlas-273"],"paths":[g.NEW]})
        self.assertIn("github.run_attempt == '1'",job["if"]);self.assertIn(PARENT,job["if"]);self.assertIn(g.MESSAGE,job["if"])
        self.assertEqual(obj["permissions"],{});self.assertEqual(obj["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
        self.assertEqual(run.count("bash "+g.RUNNER+"/run-and-seal.sh"),1)
        self.assertIn('"$GITHUB_SHA" "$GITHUB_RUN_ID" "$temp/age.tgz" "$cipher"',run)
        self.assertIn('C_INTENT_NATIVE_SEALED $result $digest',run);self.assertIn('LOGNAME="$account"',run)
        self.assertNotIn('python3 -I -B ci/d09/seal.py',run)
        self.assertIn(g.SOURCE+"/test_candidate.py . -q",run);self.assertIn(g.RUNNER+"/test_native.py . -q",run);self.assertIn("source.py prepare --ref",run);self.assertIn("native.py donor --ref",run)
        self.assertIn("C_INTENT_EXACT_SOURCE_SCOPE 37_PRODUCT_OBSERVER_TEST_2_CAPTURE_1_DONOR OK",run)
        self.assertNotIn("workflow_dispatch",raw);self.assertNotIn("secrets.",raw);self.assertNotIn("run.py compile",run)
        self.assertIn("exec >/dev/null 2>&1",run);self.assertIn('test ! -e "$RUNNER_TEMP/c-listening-intent-failed"',steps[2]["run"])
        self.assertEqual(steps[1]["with"]["path"],"${{ runner.temp }}/c-listening-intent-transfer/object.age")
        self.assertEqual(steps[1]["with"]["retention-days"],1);self.assertEqual(job["runs-on"],"xcode-27")
        old=yaml.safe_load(g.blob(g.TEMPLATE_REF,g.TEMPLATE).decode())["jobs"]["verify"]["steps"][0]["run"]
        self.assertEqual(run.split("phase=TOOLCHAIN",1)[1].split("phase=NATIVE_AND_SEAL",1)[0],old.split("phase=TOOLCHAIN",1)[1].split("phase=NATIVE",1)[0])
        sp.run(["bash","-n"],input=run,text=True,check=True)
    def test_wrong_scope_and_frozen_inputs(self):
        raw=g.render(PARENT)[0]
        for kwargs in ({"message":"wrong"},{"mode":"100755"},{"extra":[("extra.md",b"x","100644")]},{"raw":raw.replace("run-and-seal.sh","run.sh").encode()}):
            with self.assertRaises(RuntimeError):g.verify(PARENT,self.activate(**kwargs))
        for path in list(g.PINS)+[g.RUNNER+"/extra.py",g.SOURCE+"/extra.py","ci/combined35-compile-draft/manifest.json","ci/strict-swift-filelist-draft/filelist.py","ci/d09_original_gate.py","ci/reader-tools-draft/reader-tools.patch","DuoReader/PersonalShelf.swift"]:
            with self.subTest(path=path),self.assertRaises(RuntimeError):g.render(self.commit(PARENT,[(path,b"drift","100644")],"drift"))
        with self.assertRaises(RuntimeError):g.render(self.activate())
        other=self.commit(PARENT,[(".github/workflows/other-c-intent.yml",(g.RUNNER+"/run-and-seal.sh").encode(),"100644")],"alternate same case")
        with self.assertRaises(RuntimeError):g.render(other)
        later=self.commit(PARENT,[(".github/workflows/duo-a06-owned-real-files-cold.yml",b"synthetic independent route","100644")],"other native route")
        self.assertIn(later,g.render(later)[0])
    def test_actual_shallow_pretoolchain(self):
        head=self.activate();self.git("update-ref","refs/heads/offline-c-intent",head)
        run=yaml.safe_load(g.render(PARENT)[0])["jobs"]["verify"]["steps"][0]["run"]
        script=run.split("export DEVELOPER_DIR=",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        self.assertIn("--depth=256",script)
        for depth,ok in ((256,True),(128,False),(64,False)):
            with tempfile.TemporaryDirectory() as folder:
                env=dict(os.environ,RUNNER_TEMP=folder,GITHUB_SHA=head);env.pop("RUNNER_DEBUG",None)
                result=sp.run(["bash","-c",script.replace("--depth=256",f"--depth={depth}")],env=env,text=True,capture_output=True,timeout=300)
                if ok:self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn("C_INTENT_SOURCE_RUNNER_REGRESSIONS OK",result.stdout);self.assertIn("CANDIDATE OK",result.stdout)
                else:self.assertNotEqual(result.returncode,0);self.assertNotIn("CANDIDATE OK",result.stdout)
if __name__=="__main__":unittest.main()
