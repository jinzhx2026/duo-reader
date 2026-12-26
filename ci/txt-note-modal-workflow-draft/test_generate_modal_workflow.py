import contextlib,hashlib,io,json,os,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
import yaml
import generate_modal_workflow as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True)
        cls.git("config","user.name","Offline Modal Workflow Test")
        cls.git("config","user.email","offline@example.invalid")
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    @classmethod
    def git(cls,*args,data=None):return sp.check_output(["git","-C",str(cls.repo),*args],input=data,stderr=sp.DEVNULL).decode().strip()
    def commit(self,parent,files,msg,extra_parent=None):
        self.git("read-tree",parent)
        for path,data,mode in files:
            blob=self.git("hash-object","-w","--stdin",data=data)
            self.git("update-index","--add","--cacheinfo",f"{mode},{blob},{path}")
        cmd=["commit-tree",self.git("write-tree"),"-p",parent]
        if extra_parent:cmd+=["-p",extra_parent]
        return self.git(*cmd,"-m",msg)
    def activation(self,parent=PARENT,extra=(),mode="100644",message=g.MESSAGE,override=None,extra_parent=None):
        data=g.render(self.repo,parent).encode() if override is None else override
        return self.commit(parent,[(g.WORKFLOW,data,mode),*extra],message,extra_parent=extra_parent)
    def test_structure_exact_gate_and_scope(self):
        raw=g.render(self.repo,PARENT);y=yaml.safe_load(raw);job=y["jobs"]["verify"];steps=job["steps"];run=steps[0]["run"]
        self.assertEqual(y["on"],{"push":{"branches":["codex/shelf-atlas-273"],"paths":[g.WORKFLOW]}})
        self.assertEqual(y["permissions"],{});self.assertEqual(y["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
        for guard in (PARENT,g.MESSAGE,"github.run_attempt == '1'","github.event.repository.private == false"):
            self.assertIn(guard,job["if"])
        self.assertEqual(job["runs-on"],"xcode-27")
        self.assertEqual(steps[1]["with"]["name"],g.ARTIFACT)
        self.assertEqual(steps[1]["with"]["path"],"${{ runner.temp }}/d09-transfer/object.age")
        self.assertIn("bash ci/txt-note-modal-draft/run_modal.sh --combined-hevc",run)
        self.assertEqual(run.count("ci/d09_original_gate.py --case "+g.CASE),1)
        self.assertLess(run.index("run_modal.sh --combined-hevc"),run.index("ci/d09_original_gate.py --case"))
        self.assertLess(run.index("ci/d09_original_gate.py --case"),run.index("phase=TXT_NOTE_MODAL_RECEIPT_BINDING"))
        self.assertIn(g.POST,run);self.assertIn("modal.validate()",run);self.assertIn("source_revision",run)
        self.assertIn("ci/d09/seal.py \"$result\" \"$GITHUB_RUN_ID\" \"$GITHUB_SHA\"",run)
        self.assertEqual(run.count("age/age --encrypt"),1);self.assertNotIn("host-help",raw)
        self.assertNotIn(".github/workflows/duo-txt-passage-root-d09.yml",raw)
        for path,sha in g.EXTRA.items():self.assertIn(sha+"  "+path,run)
        sp.run(["bash","-n"],input=run,text=True,check=True)
    def test_exact_one_time_scope_and_old_trigger(self):
        child=self.activation();g.verify_activation(self.repo,PARENT,child)
        with self.assertRaises((ValueError,RuntimeError)):g.render(self.repo,child)
        old="Verify real TXT literal source and annotation with semantic Files readiness [duo-txt-passage-root]"
        with self.assertRaises(ValueError):g.verify_activation(self.repo,PARENT,self.activation(message=old))
        note=self.commit(PARENT,[("offline-note.md",b"note","100644")],"note")
        with self.assertRaises(ValueError):g.verify_activation(self.repo,note,child)
        for kw in ({"extra":[("extra.md",b"x","100644")]},{"mode":"100755"},{"mode":"120000","override":b"x"},{"override":g.render(self.repo,PARENT).replace(g.EXPERIMENT,"old").encode()},{"extra_parent":note}):
            with self.subTest(kw=kw),self.assertRaises(ValueError):g.verify_activation(self.repo,PARENT,self.activation(**kw))
    def test_pinned_dependency_drift(self):
        for path in list(g.EXTRA)+["ci/txt-passage-root-draft/root_ready.py","ci/d09_original_gate.py","DuoReader/PersonalShelf.swift"]:
            with self.subTest(path=path),self.assertRaises((RuntimeError,ValueError)):
                g.render(self.repo,self.commit(PARENT,[(path,b"changed","100644")],"drift"))
    def test_real_shallow_pretoolchain_and_depth64_rejection(self):
        head=self.activation();self.git("update-ref","refs/heads/offline-modal",head)
        run=yaml.safe_load(g.render(self.repo,PARENT))["jobs"]["verify"]["steps"][0]["run"]
        script=run.split("export DEVELOPER_DIR=",1)[0].replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
        depth=g.root_generator(self.repo).validate_parent(self.repo,PARENT).ancestor_plan(PARENT)[0]
        for shallow in (False,True):
            with tempfile.TemporaryDirectory() as tmp:
                env=dict(os.environ,RUNNER_TEMP=tmp,GITHUB_SHA=head);env.pop("RUNNER_DEBUG",None)
                result=sp.run(["bash","-c",script.replace("--depth="+str(depth),"--depth=64") if shallow else script],env=env,text=True,capture_output=True,timeout=180)
                if shallow:self.assertNotEqual(result.returncode,0);self.assertNotIn("CANDIDATE OK",result.stdout)
                else:self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn("TXT_NOTE_MODAL_REGRESSIONS OK",result.stdout);self.assertIn("CANDIDATE OK",result.stdout)
    def test_modal_binder_synthetic_negatives(self):
        root=g.root_generator(self.repo);bind=root.FINAL_BIND
        fixture=b"offline synthetic";digest=hashlib.sha256(fixture).hexdigest()
        ledger={"mode":"pre-seal","originals":{n:{"count":3,"timescale":600,"codec":"hvc1"} for n in ("01-export","02-import")}}
        line="D09 ORIGINAL SAMPLE GATE OK "+json.dumps(ledger)+"\n"
        class FakeRoot:
            def __init__(self,log,source=True):
                self.EXPERIMENT=root.EXPERIMENT;self.GENERATED_SHA=root.GENERATED_SHA
                self.passage=types.SimpleNamespace(CASE=g.CASE,successful_checks=lambda c:None,REVISION="import-1:"+digest,QUOTE="synthetic",NOTE="synthetic")
                self.d09=types.SimpleNamespace(absent=lambda p:True,read_json=lambda p:{"fresh_catalog":source,"source_position":source,"persisted_annotation":source},evidence_file=lambda p,n:log.encode(),unique_pairs=lambda pairs:dict(pairs),DIGEST=digest,EXPECTED=fixture)
            def need(self,ok,msg):
                if not ok:raise RuntimeError(msg)
        class FakeModal:
            def __init__(self,valid=True,experiment=g.EXPERIMENT):self.EXPERIMENT=experiment;self.POST=g.POST;self.valid=valid
            def need(self,ok,msg):
                if not ok:raise RuntimeError(msg)
            def validate(self):self.need(self.valid,"missing initial/reopened modal quote")
        for log,source,valid,exp,ok in ((line,True,True,g.EXPERIMENT,True),(line,True,False,g.EXPERIMENT,False),(line,False,True,g.EXPERIMENT,False),(line,True,True,"old",False),(line+line,True,True,g.EXPERIMENT,False),(line+"TXT_PASSAGE_RECEIPT_BINDING old\n",True,True,g.EXPERIMENT,False),("D09 ORIGINAL SAMPLE GATE REJECTED\n",True,True,g.EXPERIMENT,False)):
            with self.subTest(ok=ok),patch.dict(sys.modules,{"root_ready":FakeRoot(log,source),"modal_note":FakeModal(valid,exp)}),patch.dict(os.environ,{"GITHUB_RUN_ID":"123","GITHUB_SHA":PARENT}),patch("subprocess.check_output",return_value=PARENT+"\n"),contextlib.redirect_stdout(io.StringIO()) as out:
                if ok:
                    exec(compile(bind,"offline-binder","exec"),{})
                    self.assertIn("TXT_NOTE_MODAL_RECEIPT_BINDING",out.getvalue());self.assertIn('"source_revision": "import-1:'+digest+'"',out.getvalue());self.assertIn('"test": "'+g.POST+'"',out.getvalue())
                else:
                    with self.assertRaises(RuntimeError):exec(compile(bind,"offline-binder","exec"),{})
if __name__=="__main__":unittest.main()
