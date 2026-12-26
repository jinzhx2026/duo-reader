import contextlib,hashlib,io,json,os,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
import yaml
import generate_root_workflow as g
SOURCE=Path(sys.argv.pop(1)).resolve()
PARENT=sys.argv.pop(1)
PUBLIC="https://github.com/jinzhx2026/duo-reader.git"

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.repo=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True)
        cls.git("cat-file","-e",PARENT+"^{commit}")
        cls.git("config","user.name","Offline Root Workflow Test")
        cls.git("config","user.email","offline@example.invalid")
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    @classmethod
    def git(cls,*args,data=None):
        return sp.check_output(["git","-C",str(cls.repo),*args],input=data,stderr=sp.DEVNULL).decode().strip()
    def commit(self,parent,files,msg,extra_parent=None):
        self.git("read-tree",parent)
        for path,data,mode in files:
            oid=self.git("hash-object","-w","--stdin",data=data)
            self.git("update-index","--add","--cacheinfo",f"{mode},{oid},{path}")
        cmd=["commit-tree",self.git("write-tree"),"-p",parent]
        if extra_parent:cmd+=["-p",extra_parent]
        return self.git(*cmd,"-m",msg)
    def activation(self,parent=PARENT,extra=(),mode="100644",message=g.MESSAGE,override=None,extra_parent=None):
        data=g.render(self.repo,parent).encode() if override is None else override
        return self.commit(parent,[(g.WORKFLOW,data,mode),*extra],message,extra_parent=extra_parent)
    def test_structure_scope_identity_and_gate(self):
        raw=g.render(self.repo,PARENT);y=yaml.safe_load(raw);job=y["jobs"]["verify"];steps=job["steps"];run=steps[0]["run"]
        base=g.validate_parent(self.repo,PARENT)
        self.assertEqual(y["on"],{"push":{"branches":["codex/shelf-atlas-273"],"paths":[g.WORKFLOW]}})
        self.assertEqual(y["permissions"],{});self.assertEqual(y["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
        for guard in (PARENT,g.MESSAGE,"github.run_attempt == '1'","github.event.repository.private == false"):
            self.assertIn(guard,job["if"])
        self.assertEqual(job["runs-on"],"xcode-27")
        self.assertEqual(steps[0]["env"],{"RECIPIENT":base.RECIPIENT})
        self.assertEqual(steps[1]["with"]["name"],g.ARTIFACT)
        self.assertEqual(steps[1]["with"]["path"],"${{ runner.temp }}/d09-transfer/object.age")
        self.assertIn("bash ci/txt-passage-root-draft/run_root.sh --combined-hevc",run)
        self.assertEqual(run.count("ci/d09_original_gate.py --case "+g.CASE),1)
        self.assertLess(run.index("run_root.sh --combined-hevc"),run.index("ci/d09_original_gate.py --case"))
        self.assertLess(run.index("ci/d09_original_gate.py --case"),run.index("phase=TXT_PASSAGE_RECEIPT_BINDING"))
        self.assertIn(g.GENERATED_SHA,run)
        self.assertIn("TXT_PASSAGE_ROOT_REGRESSIONS OK",run)
        self.assertIn("source_revision",run)
        self.assertIn("ci/d09/seal.py \"$result\" \"$GITHUB_RUN_ID\" \"$GITHUB_SHA\"",run)
        self.assertEqual(run.count("age/age --encrypt"),1)
        self.assertNotIn("workflow_dispatch",raw);self.assertNotIn("secrets.",raw)
        self.assertNotIn(".github/workflows/duo-txt-passage-d09.yml",raw)
        for path,sha in g.EXTRA.items():self.assertIn(sha+"  "+path,run)
        sp.run(["bash","-n"],input=run,text=True,check=True)
    def test_exact_one_time_child_and_old_trigger_rejection(self):
        child=self.activation()
        g.verify_activation(self.repo,PARENT,child)
        with self.assertRaisesRegex(ValueError,"one-time"):g.render(self.repo,child)
        old_message="Verify real TXT literal search source and note [duo-txt-passage]"
        with self.assertRaises(ValueError):g.verify_activation(self.repo,PARENT,self.activation(message=old_message))
    def test_wrong_scope_parent_mode_experiment(self):
        good=self.activation()
        parent=self.commit(PARENT,[("offline-note.md",b"note","100644")],"note")
        with self.assertRaises(ValueError):g.verify_activation(self.repo,parent,good)
        bad_experiment=g.render(self.repo,PARENT).replace(g.EXPERIMENT,"old-txt-smoke").encode()
        for kwargs in ({"extra":[("extra.md",b"x","100644")]},{"mode":"100755"},{"mode":"120000","override":b"target"},{"override":bad_experiment},{"extra_parent":parent}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):g.verify_activation(self.repo,PARENT,self.activation(**kwargs))
    def test_all_new_dependencies_and_shared_gate_drift(self):
        paths=list(g.EXTRA)+["ci/txt-passage-d09/FilesPassageTests.swift","ci/d09/Donor/Courier.swift","ci/d09_original_gate.py","DuoReader/LibraryView.swift"]
        for path in paths:
            with self.subTest(path=path),self.assertRaises((ValueError,RuntimeError)):
                g.render(self.repo,self.commit(PARENT,[(path,b"drift","100644")],"drift"))
    def test_real_shallow_pretoolchain_and_depth64_rejection(self):
        head=self.activation()
        self.git("update-ref","refs/heads/offline-passage-root",head)
        run=yaml.safe_load(g.render(self.repo,PARENT))["jobs"]["verify"]["steps"][0]["run"]
        script=run.split("export DEVELOPER_DIR=",1)[0].replace(PUBLIC,self.repo.as_uri())
        depth=g.validate_parent(self.repo,PARENT).ancestor_plan(PARENT)[0]
        for shallow in (False,True):
            with tempfile.TemporaryDirectory() as tmp:
                env=dict(os.environ,RUNNER_TEMP=tmp,GITHUB_SHA=head);env.pop("RUNNER_DEBUG",None)
                script2=script.replace("--depth="+str(depth),"--depth=64") if shallow else script
                result=sp.run(["bash","-c",script2],env=env,text=True,capture_output=True,timeout=180)
                if shallow:
                    self.assertNotEqual(result.returncode,0);self.assertNotIn("CANDIDATE OK",result.stdout)
                else:
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                    self.assertIn("TXT_PASSAGE_ROOT_REGRESSIONS OK",result.stdout)
                    self.assertIn("CANDIDATE OK",result.stdout)
    def test_private_binding_synthetic_negatives(self):
        ledger={"mode":"pre-seal","originals":{n:{"count":3,"timescale":600,"codec":"hvc1"} for n in ("01-export","02-import")}}
        fixture=b"offline synthetic"
        digest=hashlib.sha256(fixture).hexdigest()
        class FakeRoot:
            def __init__(self,log,*,experiment=g.EXPERIMENT,ready=True,persist=True,manifest=False,revision="import-1:"+digest):
                self.EXPERIMENT=experiment;self.GENERATED_SHA=g.GENERATED_SHA;self.ready=ready
                def storage(checks):self.need(persist,"stored note absent")
                self.passage=types.SimpleNamespace(CASE=g.CASE,successful_checks=storage,REVISION=revision,QUOTE="synthetic",NOTE="synthetic")
                self.d09=types.SimpleNamespace(absent=lambda path:not manifest,read_json=lambda path:{"fresh_catalog":persist,"source_position":persist,"persisted_annotation":persist},
                    evidence_file=lambda path,n:log.encode(),unique_pairs=lambda pairs:dict(pairs),DIGEST=digest,EXPECTED=fixture)
            def need(self,ok,msg):
                if not ok:raise RuntimeError(msg)
            def validate(self):self.need(self.ready,"actual source readiness absent")
        line="D09 ORIGINAL SAMPLE GATE OK "+json.dumps(ledger)+"\n"
        scenarios=[(FakeRoot(line),True),(FakeRoot(line,ready=False),False),(FakeRoot(line,persist=False),False),
                   (FakeRoot(line,experiment="old"),False),(FakeRoot(line,manifest=True),False),(FakeRoot(line,revision="wrong"),False),
                   (FakeRoot(line+line),False),(FakeRoot("D09 ORIGINAL SAMPLE GATE REJECTED\n"),False),
                   (FakeRoot(line+"TXT_PASSAGE_RECEIPT_BINDING old\n"),False),
                   (FakeRoot(line.replace('"pre-seal"','"manifest-bound-replay"')),False)]
        for module,ok in scenarios:
            with self.subTest(ok=ok),patch.dict(sys.modules,{"root_ready":module}),patch.dict(os.environ,{"GITHUB_RUN_ID":"123","GITHUB_SHA":PARENT}),patch("subprocess.check_output",return_value=PARENT+"\n"),contextlib.redirect_stdout(io.StringIO()) as out:
                if ok:
                    exec(compile(g.FINAL_BIND,"offline-binder","exec"),{})
                    self.assertIn('"source_paragraph": 1',out.getvalue());self.assertIn('"commit": "'+PARENT+'"',out.getvalue())
                    self.assertIn('"source_revision": "import-1:'+digest+'"',out.getvalue())
                else:
                    with self.assertRaises(RuntimeError):exec(compile(g.FINAL_BIND,"offline-binder","exec"),{})
    def test_native_or_original_gate_failure_never_binds_pass(self):
        run=yaml.safe_load(g.render(self.repo,PARENT))["jobs"]["verify"]["steps"][0]["run"]
        block=run.split("phase=ORIGINAL_SAMPLE_GATE\n",1)[1].split("phase=SEAL",1)[0]
        for native,gate,binder,expected,gates,binds in (("fail",0,0,"fail",False,False),("pass",1,0,"fail",True,False),("pass",0,1,"fail",True,True),("pass",0,0,"pass",True,True)):
            with self.subTest(native=native,gate=gate,binder=binder),tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp);(path/"citation-proof").mkdir();log=path/"citation-proof/run.log";log.write_text("offline synthetic log\n")
                stub=path/"python3"
                stub.write_text('#!/bin/sh\ncase "$*" in\n *"d09_original_gate.py --case "*) echo OFFLINE-GATE; exit '+str(gate)+';;\n *"-I -B -") echo OFFLINE-BIND; exit '+str(binder)+';;\n *) exit 99;;\nesac\n')
                stub.chmod(0o700)
                script="set -euo pipefail\nexec 3>&1\nresult="+native+"\n"+block+'\nprintf "FINAL %s\\n" "$result"\n'
                done=sp.run(["bash","-c",script],cwd=path,env=dict(os.environ,PATH=tmp+":"+os.environ["PATH"]),text=True,capture_output=True,check=True)
                self.assertIn("FINAL "+expected,done.stdout)
                self.assertEqual("OFFLINE-GATE" in log.read_text(),gates)
                self.assertEqual("OFFLINE-BIND" in log.read_text(),binds)
    def test_history_limit_and_old_workflow_path_separate(self):
        base=g.validate_parent(self.repo,PARENT)
        self.assertEqual(base.fetch_depth([127]),128);self.assertEqual(base.fetch_depth([128]),256)
        with self.assertRaises(RuntimeError):base.fetch_depth([256])
        old=".github/workflows/duo-txt-passage-d09.yml"
        parent=self.commit(PARENT,[(old,b"name: old workflow\n","100644")],"old trigger")
        self.assertNotIn(old,g.render(self.repo,parent))
        tree=self.git("show","-s","--format=%T",parent)
        while int(self.git("rev-list","--first-parent","--count",base.COMBINED_BASE+".."+parent))<127:
            parent=self.git("commit-tree",tree,"-p",parent,"-m","offline depth boundary")
        self.assertIn("--depth=256",g.render(self.repo,parent))
        with self.assertRaises(ValueError):g.render(self.repo,PARENT[:8])

if __name__=="__main__":unittest.main()
