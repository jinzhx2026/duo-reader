import contextlib,io,json,os,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
import yaml
import generate_persistence_workflow as g
SOURCE=Path(sys.argv.pop(1)).resolve()
PARENT=sys.argv.pop(1)
OLD_PUBLIC="https://github.com/jinzhx2026/duo-reader.git"

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.repo=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True)
        # Latest public object was fetched into isolated source, not shared
        # root; private clone accesses it through the local alternate.
        cls.git("cat-file","-e",PARENT+"^{commit}")
        cls.git("config","user.name","Offline Persistence Workflow Test")
        cls.git("config","user.email","offline@example.invalid")
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    @classmethod
    def git(cls,*args,data=None):
        return sp.check_output(["git","-C",str(cls.repo),*args],input=data,stderr=sp.DEVNULL).decode().strip()
    def commit(self,parent,files,message,extra_parent=None):
        self.git("read-tree",parent)
        for path,data,mode in files:
            oid=self.git("hash-object","-w","--stdin",data=data)
            self.git("update-index","--add","--cacheinfo",f"{mode},{oid},{path}")
        cmd=["commit-tree",self.git("write-tree"),"-p",parent]
        if extra_parent:cmd+=["-p",extra_parent]
        return self.git(*cmd,"-m",message)
    def activation(self,route,parent=PARENT,extra=(),mode="100644",message=None,override=None,extra_parent=None):
        _,path,expected=g.ROUTES[route]
        data=g.render(self.repo,parent,route).encode() if override is None else override
        return self.commit(parent,[(path,data,mode),*extra],message or expected,extra_parent=extra_parent)
    def test_distinct_workflows_and_full_pins(self):
        for route in g.ROUTES:
            title,path,message=g.ROUTES[route]
            raw=g.render(self.repo,PARENT,route)
            y=yaml.safe_load(raw);job=y["jobs"]["verify"];steps=job["steps"];run=steps[0]["run"]
            base,depth=g.validate_parent(self.repo,PARENT,route)
            self.assertEqual(y["on"],{"push":{"branches":["codex/shelf-atlas-273"],"paths":[path]}})
            self.assertEqual(y["permissions"],{})
            self.assertEqual(y["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
            for condition in (PARENT,message,"github.run_attempt == '1'","github.event.repository.private == false"):
                self.assertIn(condition,job["if"])
            self.assertEqual(job["runs-on"],"xcode-27")
            self.assertEqual(steps[0]["env"],{"RECIPIENT":base.RECIPIENT})
            self.assertEqual(steps[1]["with"]["name"],f"d09-{route}-txt-cold-${{{{ github.run_id }}}}")
            self.assertEqual(steps[1]["with"]["path"],"${{ runner.temp }}/d09-transfer/object.age")
            self.assertEqual(len([s for s in steps if "upload-artifact" in s.get("uses","")]),1)
            self.assertIn("--depth="+str(depth),run)
            self.assertIn(g.ANCHOR,run)
            self.assertIn("run_persistence.sh "+route+" 3>&- || result=fail",run)
            self.assertNotIn("ci/d09_original_gate.py --case",run)
            self.assertIn("python3 -I -B - "+route+" "+base.GATE_CASES[route]+" "+g.OBSERVERS[route],run)
            self.assertIn("actual-txt-share-open-cold-v1",run)
            self.assertIn("PERSIST_RECEIPT_BINDING",run)
            self.assertIn("ci/d09/seal.py \"$result\" \"$GITHUB_RUN_ID\" \"$GITHUB_SHA\"",run)
            self.assertEqual(run.count("age/age --encrypt"),1)
            self.assertNotIn("workflow_dispatch",raw);self.assertNotIn("secrets.",raw)
            self.assertNotIn(base.ROUTES[route][1],raw)
            sp.run(["bash","-n"],input=run,text=True,check=True)
            tree=run.split("cat > ../trees <<'TREE_PINS'\n")[1].split("\nTREE_PINS")[0]
            support=base.support_paths(True)+tuple(g.EXTRA_TREES)
            actual=self.git("ls-tree",PARENT,"--",*(base.PRODUCT+support))
            self.assertEqual(tree,"\n".join(sorted(actual.splitlines(),key=lambda row:row.split("\t")[1])))
            inputs=run.split("cat > ../inputs <<'INPUTS'\n")[1].split("\nINPUTS")[0].splitlines()
            self.assertEqual(inputs,g.pins(self.repo,PARENT,support))
            for name,sha in g.SIX.items():self.assertIn(sha+"  ci/share-persistence-draft/"+name,inputs)
    def test_actual_sequential_one_time_routes(self):
        first=self.activation("share")
        g.verify_activation(self.repo,PARENT,first,"share")
        with self.assertRaisesRegex(ValueError,"one-time"):g.render(self.repo,first,"share")
        second=self.activation("open",first)
        g.verify_activation(self.repo,first,second,"open")
        with self.assertRaisesRegex(ValueError,"one-time"):g.render(self.repo,second,"open")
    def test_wrong_route_parent_experiment_or_old_trigger(self):
        good=self.activation("share")
        with self.assertRaises(ValueError):g.verify_activation(self.repo,PARENT,good,"open")
        note=self.commit(PARENT,[("offline-note.md",b"note","100644")],"note")
        with self.assertRaises(ValueError):g.verify_activation(self.repo,note,good,"share")
        base=g.base_generator(self.repo)
        old=self.activation("share",message=base.ROUTES["share"][2])
        with self.assertRaises(ValueError):g.verify_activation(self.repo,PARENT,old,"share")
        raw=g.render(self.repo,PARENT,"share").replace(g.EXPERIMENT,"old-unrelated-experiment").encode()
        with self.assertRaises(ValueError):g.verify_activation(self.repo,PARENT,self.activation("share",override=raw),"share")
        for kwargs in ({"extra":[("extra.md",b"x","100644")]},{"mode":"100755"},{"mode":"120000","override":b"target"},{"override":b"wrong"},{"extra_parent":note}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):g.verify_activation(self.repo,PARENT,self.activation("share",**kwargs),"share")
    def test_reviewed_dependency_drift(self):
        paths=["ci/share-persistence-draft/"+n for n in g.SIX]
        paths+=["ci/share-format-matrix/matrix.py","ci/duo-files-picker-draft/picker_prepare.py","ci/docx-sdk273/Harbor.b64","ci/pdf-d09/HarborMixed.pdf","ci/d09_original_gate.py","ci/share-workflow-draft/generate_share_workflow.py","DuoReader/LibraryView.swift"]
        for path in paths:
            with self.subTest(path=path),self.assertRaises(ValueError):
                g.render(self.repo,self.commit(PARENT,[(path,b"drift","100644")],"drift"),"open")
    def test_real_fresh_shallow_pretoolchain_and_depth64_rejection(self):
        for route in g.ROUTES:
            head=self.activation(route)
            self.git("update-ref","refs/heads/offline-persistence-"+route,head)
            raw=g.render(self.repo,PARENT,route)
            run=yaml.safe_load(raw)["jobs"]["verify"]["steps"][0]["run"]
            script=run.split("export DEVELOPER_DIR=",1)[0].replace(OLD_PUBLIC,self.repo.as_uri())
            for shallow in (False,True):
                with tempfile.TemporaryDirectory() as tmp:
                    env=dict(os.environ,RUNNER_TEMP=tmp,GITHUB_SHA=head);env.pop("RUNNER_DEBUG",None)
                    depth=g.validate_parent(self.repo,PARENT,route)[1]
                    script2=script.replace("--depth="+str(depth),"--depth=64") if shallow else script
                    result=sp.run(["bash","-c",script2],env=env,text=True,capture_output=True,timeout=180)
                    if shallow:
                        self.assertNotEqual(result.returncode,0);self.assertNotIn("CANDIDATE OK",result.stdout)
                    else:
                        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                        self.assertIn("PERSISTENCE_REGRESSIONS OK",result.stdout)
                        self.assertIn("CANDIDATE OK",result.stdout)
    def test_binding_synthetic_negatives_no_native_claim(self):
        base=g.base_generator(self.repo);route="share";case=base.GATE_CASES[route]
        valid_gate={"mode":"pre-seal","originals":{name:{"count":3,"timescale":600,"codec":"hvc1"} for name in ("01-export","02-import")}}
        class FakeNative:
            def __init__(self,log,*,native_ok=True,exp=g.EXPERIMENT,observe=g.OBSERVERS["share"],manifest=False):
                self.EXPERIMENT=exp;self.TEST_SHA=g.TEST_SHA;self.OBSERVERS={"share":(None,observe)}
                self.m=types.SimpleNamespace(case=lambda r,f:case)
                self.d09=types.SimpleNamespace(absent=lambda path:not manifest,evidence_file=lambda path,n:log.encode(),unique_pairs=lambda pairs:dict(pairs))
                self.native_ok=native_ok
            def need(self,ok,msg):
                if not ok:raise RuntimeError(msg)
            def validate(self,r):self.need(self.native_ok and r=="share","native rejected")
        line="D09 ORIGINAL SAMPLE GATE OK "+json.dumps(valid_gate)+"\n"
        scenarios=[(FakeNative(line),case,True),
            (FakeNative(line,native_ok=False),case,False),
            (FakeNative(line,exp="obsolete"),case,False),
            (FakeNative(line,observe="wrong"),case,False),
            (FakeNative(line,manifest=True),case,False),
            (FakeNative(line),"wrong-case",False),
            (FakeNative(line+line),case,False),
            (FakeNative("D09 ORIGINAL SAMPLE GATE REJECTED\n"),case,False),
            (FakeNative(line+"PERSIST_RECEIPT_BINDING old\n"),case,False),
            (FakeNative(line.replace('"pre-seal"','"manifest-bound-replay"')),case,False)]
        for native,caseid,ok in scenarios:
            with self.subTest(ok=ok,caseid=caseid),patch.dict(sys.modules,{"persistence":native}),patch.object(sys,"argv",["-","share",caseid,g.OBSERVERS["share"]]),patch.dict(os.environ,{"GITHUB_RUN_ID":"123","GITHUB_SHA":PARENT}),patch("subprocess.check_output",return_value=PARENT+"\n"),contextlib.redirect_stdout(io.StringIO()) as out:
                if ok:
                    exec(compile(g.FINAL_BIND,"offline-binding","exec"),{})
                    self.assertIn('"run": "123"',out.getvalue());self.assertIn('"commit": "'+PARENT+'"',out.getvalue())
                else:
                    with self.assertRaises(RuntimeError):exec(compile(g.FINAL_BIND,"offline-binding","exec"),{})
            # Embedded receipt gate changes private identity only, never
            # fabricates a native success in the actual workflow.
    def test_old_smoke_path_cannot_be_reused_and_256_wrapper(self):
        base=g.base_generator(self.repo)
        old_path=base.ROUTES["share"][1]
        old_parent=self.commit(PARENT,[(old_path,b"name: historical smoke\n","100644")],"old smoke")
        raw=g.render(self.repo,old_parent,"share")
        self.assertNotIn(old_path,raw)
        self.assertIn("$(printf '%s\\t%s' A "+g.ROUTES["share"][1]+")",raw)
        parent=old_parent
        tree=self.git("show","-s","--format=%T",parent)
        while int(self.git("rev-list","--count",base.COMBINED+".."+parent))<119:
            parent=self.git("commit-tree",tree,"-p",parent,"-m","offline depth expansion")
        self.assertIn("--depth=256",g.render(self.repo,parent,"open"))
    def test_history_bound_and_exact_parent_hard_fail(self):
        base=g.base_generator(self.repo)
        self.assertEqual(base.choose_depth(118),128);self.assertEqual(base.choose_depth(119),256)
        with self.assertRaises(ValueError):base.choose_depth(247)
        with self.assertRaises(ValueError):g.render(self.repo,PARENT[:8],"share")

if __name__=="__main__":unittest.main()
