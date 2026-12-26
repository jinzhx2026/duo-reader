import argparse,contextlib,io,json,os,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
import yaml
import generate_share_help_workflow as g

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True)
        cls.git("cat-file","-e",PARENT+"^{commit}");cls.git("config","user.name","Offline Share Help")
        cls.git("config","user.email","offline@example.invalid")
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    @classmethod
    def git(cls,*args,data=None):return sp.check_output(["git","-C",str(cls.repo),*args],input=data,stderr=sp.DEVNULL).decode().strip()
    def commit(self,parent,files,msg):
        self.git("read-tree",parent)
        for path,data,mode in files:
            oid=self.git("hash-object","-w","--stdin",data=data);self.git("update-index","--add","--cacheinfo",f"{mode},{oid},{path}")
        return self.git("commit-tree",self.git("write-tree"),"-p",parent,"-m",msg)
    def activate(self,extra=(),mode="100644",msg=g.MESSAGE,override=None):
        data=g.render(self.repo,PARENT).encode() if override is None else override
        return self.commit(PARENT,[(g.WORKFLOW,data,mode),*extra],msg)
    def test_exact_render_and_scope(self):
        raw=g.render(self.repo,PARENT);y=yaml.safe_load(raw);jobs=y["jobs"]["verify"];run=jobs["steps"][0]["run"]
        self.assertEqual(y["on"]["push"],{"branches":["codex/shelf-atlas-273"],"paths":[g.WORKFLOW]})
        self.assertEqual(jobs["runs-on"],"xcode-27");self.assertEqual(y["permissions"],{})
        self.assertEqual(y["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
        self.assertIn("github.run_attempt == '1'",jobs["if"]);self.assertIn(PARENT,jobs["if"])
        self.assertEqual(jobs["steps"][1]["with"]["name"],g.ARTIFACT)
        self.assertEqual(run.count("age/age --encrypt"),1)
        p=g.pinned(self.repo);base=p.base_generator(self.repo);original=yaml.safe_load(p.render(self.repo,PARENT,"share"))["jobs"]["verify"]["steps"][0]["run"]
        self.assertEqual(run.split("phase=NATIVE",1)[1].split("phase=HOST_HELP_ADJUNCT",1)[0],original.split("phase=NATIVE",1)[1].split("phase=SEAL",1)[0])
        self.assertEqual(run.split("phase=SEAL",1)[1],original.split("phase=SEAL",1)[1])
        self.assertIn("python3 -I -B - 3>&- <<'HOST_HELP_ONLY' || true",run)
        self.assertIn("subprocess.DEVNULL",run);self.assertIn("limit=8<<20",run)
        sp.run(["bash","-n"],input=run,text=True,check=True)
        head=self.activate();g.verify_activation(self.repo,PARENT,head)
        with self.assertRaises(ValueError):g.render(self.repo,head)
    def test_wrong_scope_and_pin(self):
        for kwargs in ({"extra":[("extra.md",b"x","100644")]},{"mode":"100755"},{"msg":"wrong"},{"override":b"wrong"}):
            with self.assertRaises(ValueError):g.verify_activation(self.repo,PARENT,self.activate(**kwargs))
        for path in g.REVIEWED:
            head=self.commit(PARENT,[(path,b"drift","100644")],"drift")
            with self.assertRaises(ValueError):g.render(self.repo,head)
    def test_actual_shallow_pretoolchain(self):
        head=self.activate();self.git("update-ref","refs/heads/offline-share-help",head)
        raw=yaml.safe_load(g.render(self.repo,PARENT))["jobs"]["verify"]["steps"][0]["run"]
        stage=raw.split("export DEVELOPER_DIR=",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        p=g.pinned(self.repo);_,depth=p.validate_parent(self.repo,PARENT,"share")
        for bad in (False,True):
            with tempfile.TemporaryDirectory() as tmp:
                env=dict(os.environ,RUNNER_TEMP=tmp,GITHUB_SHA=head);env.pop("RUNNER_DEBUG",None)
                script=stage.replace("--depth="+str(depth),"--depth=64") if bad else stage
                r=sp.run(["bash","-c",script],env=env,text=True,capture_output=True,timeout=180)
                if bad:self.assertNotEqual(r.returncode,0);self.assertNotIn("CANDIDATE OK",r.stdout)
                else:self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn("PERSISTENCE_REGRESSIONS OK",r.stdout);self.assertIn("CANDIDATE OK",r.stdout)
    def test_adjunct_private_and_capacity(self):
        for kind in ("ok","fail","capacity","missing","public"):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as temp:
                old=Path.cwd();os.chdir(temp)
                try:
                    root=Path("citation-proof");root.mkdir(mode=0o700)
                    log=root/"run.log";original=b"STRICT NATIVE BINDER\n"
                    if kind=="capacity": original=b"x"*((8<<20)-2)
                    if kind!="missing":log.write_bytes(original);log.chmod(0o644 if kind=="public" else 0o600)
                    calls=[]
                    def fake(argv,**kw):
                        self.assertEqual(kw["stdout"],sp.DEVNULL);self.assertEqual(kw["stderr"],sp.DEVNULL);self.assertEqual(kw["timeout"],53)
                        stage=Path(argv[-1]);calls.append(stage);stage.write_bytes(b'COREDEVICE_HOST_HELP_V1 {"complete":false}\n')
                        return types.SimpleNamespace(returncode=2 if kind=="fail" else 0)
                    with patch("subprocess.run",side_effect=fake),contextlib.redirect_stdout(io.StringIO()) as console:
                        exec(compile(g.ADJUNCT,"offline-adjunct","exec"),{})
                    self.assertEqual(console.getvalue(),"")
                    if kind in ("missing","public"):self.assertFalse(calls)
                    else:
                        self.assertEqual(len(calls),1);self.assertFalse(calls[0].exists());self.assertTrue(log.read_bytes().startswith(original))
                        self.assertLessEqual(log.stat().st_size,8<<20)
                        if kind=="capacity":self.assertEqual(log.read_bytes(),original)
                        else:self.assertIn(b"HOST_HELP_ADJUNCT_V1",log.read_bytes());self.assertIn(b"COREDEVICE_HOST_HELP_V1",log.read_bytes())
                finally:os.chdir(old)
if __name__=="__main__":
    SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);unittest.main()
