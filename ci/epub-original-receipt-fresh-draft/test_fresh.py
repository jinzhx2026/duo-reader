"""Offline exact one-time receipt successor, local shallow real source preflight."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import build_fresh as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=Path.cwd();cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True)
        os.chdir(cls.repo);cls.git("config","user.name","Offline EPUB");cls.git("config","user.email","offline@example.invalid")
    @classmethod
    def tearDownClass(cls):os.chdir(cls.old);cls.tmp.cleanup()
    @classmethod
    def git(cls,*args,data=None):return sp.check_output(["git","-C",str(cls.repo),*args],input=data,stderr=sp.DEVNULL).decode().strip()
    def commit(self,parent,files,msg):
        self.git("read-tree",parent)
        for path,raw,mode in files:
            oid=self.git("hash-object","-w","--stdin",data=raw);self.git("update-index","--add","--cacheinfo",f"{mode},{oid},{path}")
        return self.git("commit-tree",self.git("write-tree"),"-p",parent,"-m",msg)
    def activate(self,raw=None,extra=(),message=g.MESSAGE,mode="100644"):
        raw=g.render(PARENT)[0].encode() if raw is None else raw
        return self.commit(PARENT,[(g.NEW,raw,mode),*extra],message)
    def test_scope_and_exact_native(self):
        raw,pins,ancestry,depth=g.render(PARENT);g.verify(PARENT,self.activate())
        old=g.blob(g.ACT,g.OLD).decode()
        self.assertEqual(pins,{**g.ledger(old),g.OLD:g.OLD_SHA});self.assertEqual(len(pins),62)
        self.assertEqual(set(ancestry),set(g.BASELINES));self.assertEqual(depth,256)
        a,b=yaml.safe_load(old),yaml.safe_load(raw);x,y=a["jobs"]["verify"],b["jobs"]["verify"]
        self.assertEqual(b["on"]["push"],{"branches":["codex/shelf-atlas-273"],"paths":[g.NEW]})
        self.assertEqual(y["if"],x["if"].replace(g.OLD_PARENT,PARENT).replace(g.OLD_MESSAGE,g.MESSAGE))
        self.assertEqual((b["permissions"],b["concurrency"]),(a["permissions"],a["concurrency"]))
        self.assertEqual((y["runs-on"],y["timeout-minutes"],y["steps"][1:],y["steps"][0]["env"]),(x["runs-on"],x["timeout-minutes"],x["steps"][1:],x["steps"][0]["env"]))
        run=y["steps"][0]["run"];prior=x["steps"][0]["run"]
        self.assertEqual(run.split("phase=TOOLCHAIN",1)[1],prior.split("phase=TOOLCHAIN",1)[1])
        self.assertEqual(run.count(g.ROUTE),1);self.assertNotIn("ci/d09_original_gate.py --case",run)
        self.assertIn("github.run_attempt == '1'",y["if"])
        sp.run(["bash","-n"],input=run,text=True,check=True)
    def test_wrong_scope_and_repeat(self):
        raw=g.render(PARENT)[0]
        for kwargs in ({"message":g.OLD_MESSAGE},{"mode":"100755"},{"extra":[("extra.md",b"x","100644")]},{"raw":raw.replace("run-disposable","prepare-only").encode()}):
            with self.assertRaises(RuntimeError):g.verify(PARENT,self.activate(**kwargs))
        with self.assertRaises(RuntimeError):g.render(self.activate())
        for path in (g.OLD,"ci/epub-d09/run.sh","ci/epub-return-preflight-draft/preflight.py","ci/d09_original_gate.py","DuoReader/PersonalShelf.swift"):
            with self.subTest(path=path),self.assertRaises(RuntimeError):g.render(self.commit(PARENT,[(path,b"drift","100644")],"drift"))
        for path,data in ((".github/workflows/duo-epub-alternate.yml",b"no route"),(".github/workflows/other.yml",g.ROUTE.encode()),(".github/workflows/other.yml",g.CASE.encode())):
            with self.subTest(path=path),self.assertRaises(RuntimeError):g.render(self.commit(PARENT,[(path,data,"100644")],"later case attempt"))
    def test_real_shallow_pretoolchain(self):
        head=self.activate();self.git("update-ref","refs/heads/offline-epub-receipt-fresh",head)
        script=yaml.safe_load(g.render(PARENT)[0])["jobs"]["verify"]["steps"][0]["run"]
        pre=script.split("export DEVELOPER_DIR=",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        self.assertIn("--depth=256",pre)
        self.assertNotIn("phase=TOOLCHAIN",pre)
        for depth,ok in ((256,True),(128,False),(64,False)):
            with tempfile.TemporaryDirectory() as temp:
                env=dict(os.environ,RUNNER_TEMP=temp,GITHUB_SHA=head);env.pop("RUNNER_DEBUG",None)
                result=sp.run(["bash","-c",pre.replace("--depth=256",f"--depth={depth}")],env=env,text=True,capture_output=True,timeout=300)
                if ok:
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                    self.assertIn("EPUB_RETURN_PREFLIGHT_REGRESSIONS OK",result.stdout);self.assertIn("CANDIDATE OK",result.stdout)
                else:
                    self.assertNotEqual(result.returncode,0);self.assertNotIn("EPUB_RETURN_PREFLIGHT_REGRESSIONS OK",result.stdout)
if __name__=="__main__":unittest.main()
