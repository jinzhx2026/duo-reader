from pathlib import Path
import os, subprocess as sp, sys, tempfile, unittest
import yaml
import generate_share_workflow as g
SOURCE=Path(sys.argv.pop(1)).resolve()
LATEST=sp.check_output(["git","-C",str(SOURCE),"rev-parse","HEAD"]).decode().strip()
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.repo=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True)
        cls.git("config","user.name","Offline Scope Test")
        cls.git("config","user.email","offline-test@example.invalid")
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    @classmethod
    def git(cls,*args,data=None):
        return sp.check_output(["git","-C",str(cls.repo),*args],input=data,stderr=sp.DEVNULL).decode().strip()
    def commit(self,parent,files,msg,extra_parent=None):
        self.git("read-tree",parent)
        for path,data,mode in files:
            oid=self.git("hash-object","-w","--stdin",data=data)
            self.git("update-index","--add","--cacheinfo",f"{mode},{oid},{path}")
        cmd=["commit-tree",self.git("write-tree"),"-p",parent]
        if extra_parent: cmd+=["-p",extra_parent]
        return self.git(*cmd,"-m",msg)
    def activation(self,route,parent=g.BASELINE,extra=(),mode="100644",msg=None,override=None,gated=False):
        _,path,label=g.ROUTES[route]
        data=g.render(self.repo,parent,route,gated).encode() if override is None else override
        return self.commit(parent,[(path,data,mode),*extra],msg or label)
    def test_structure_pins_and_syntax(self):
        for route in g.ROUTES:
            _,path,label=g.ROUTES[route]
            raw=g.render(self.repo,g.BASELINE,route)
            y=yaml.safe_load(raw)
            self.assertEqual(y["on"],{"push":{"branches":["codex/shelf-atlas-273"],"paths":[path]}})
            self.assertEqual(y["permissions"],{})
            self.assertEqual(y["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
            j=y["jobs"]["verify"];steps=j["steps"];run=steps[0]["run"]
            for condition in (g.BASELINE,label,"github.run_attempt == '1'","github.event.repository.private == false"):
                self.assertIn(condition,j["if"])
            self.assertEqual(j["runs-on"],"xcode-27")
            self.assertEqual(steps[0]["env"],{"RECIPIENT":g.RECIPIENT})
            self.assertEqual(steps[1]["uses"],"actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9")
            self.assertEqual(steps[1]["with"]["path"],"${{ runner.temp }}/d09-transfer/object.age")
            self.assertEqual(steps[1]["with"]["retention-days"],1)
            self.assertEqual(steps[1]["with"]["name"],f"d09-{route}-${{{{ github.run_id }}}}")
            for literal in (f"run_native.sh {route} 3>&- || result=fail", "exec >/dev/null 2>&1","ci/d09/seal.py \"$result\""):
                self.assertIn(literal,run)
            self.assertEqual(run.count("age/age --encrypt"),1)
            self.assertNotIn("workflow_dispatch",raw);self.assertNotIn("secrets.",raw)
            sp.run(["bash","-n"],input=run,text=True,check=True)
            tree_body=run.split("cat > ../trees <<'TREE_PINS'\n")[1].split("\nTREE_PINS")[0]
            actual=self.git("ls-tree",g.BASELINE,"--",*(g.PRODUCT+g.SUPPORT))
            self.assertEqual(tree_body,"\n".join(sorted(actual.splitlines(),key=lambda row:row.split("\t")[1])))
            support_body=run.split("cat > ../inputs <<'INPUTS'\n")[1].split("\nINPUTS")[0]
            self.assertEqual(support_body.splitlines(),g.pins(self.repo,g.BASELINE))
    def test_valid_sequential_routes_and_retry(self):
        share=self.activation("share")
        g.verify_activation(self.repo,g.BASELINE,share,"share")
        note=self.commit(share,[("offline-note.md",b"benign","100644")],"note")
        for route in ("open","share"):
            head=self.activation(route,note)
            g.verify_activation(self.repo,note,head,route)
    def test_scope_mode_message_and_content_rejected(self):
        for kw in ({"extra":[("extra.md",b"x","100644")]},{"mode":"100755"},{"mode":"120000","override":b"target"},{"msg":"wrong"},{"override":b"wrong"}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                g.verify_activation(self.repo,g.BASELINE,self.activation("share",**kw),"share")
    def test_exact_parent_and_route(self):
        head=self.activation("share")
        with self.assertRaises(ValueError): g.verify_activation(self.repo,g.BASELINE,head,"open")
        note=self.commit(g.BASELINE,[("note.md",b"x","100644")],"note")
        with self.assertRaises(ValueError): g.verify_activation(self.repo,note,head,"share")
        with self.assertRaises(ValueError): g.render(self.repo,g.BASELINE[:7],"share")
        _,path,label=g.ROUTES["share"]
        merge=self.commit(g.BASELINE,[(path,g.render(self.repo,g.BASELINE,"share").encode(),"100644")],label,extra_parent=note)
        with self.assertRaises(ValueError): g.verify_activation(self.repo,g.BASELINE,merge,"share")
    def test_sensitive_parent_drift(self):
        for path in ("DuoReader/LibraryView.swift","ci/share-route-draft/route.patch","ci/share-route-draft/extra.py","ci/d09/seal.py","ci/record_phone_layout.py","Config/Groups.entitlements"):
            with self.subTest(path=path),self.assertRaises(ValueError):
                g.render(self.repo,self.commit(g.BASELINE,[(path,b"drift","100644")],"drift"),"share")

    def test_depth_bounds_and_actual_current_parent(self):
        for distance,depth in ((0,128),(64,128),(118,128),(119,256),(246,256)):
            self.assertEqual(g.choose_depth(distance),depth)
        for d in (-1,247,1.0,True):
            with self.assertRaises(ValueError):g.choose_depth(d)
        distance=max(int(self.git("rev-list","--count",a+".."+LATEST)) for a in g.ancestors(True))
        self.assertEqual(g.validate_parent(self.repo,LATEST,True),g.choose_depth(distance))
        # Create an actual complete ancestry path beyond the near-boundary
        # depth. No shared repo/remote write: commit-tree in private clone.
        parent=LATEST
        tree=self.git("show","-s","--format=%T",parent)
        while int(self.git("rev-list","--count",g.COMBINED+".."+parent))<119:
            parent=self.git("commit-tree",tree,"-p",parent,"-m","offline depth boundary")
        self.assertIn("--depth=256",g.render(self.repo,parent,"share",True))
    def test_optional_gate_exact_case_and_pins(self):
        for route in ("share","open"):
            plain=g.render(self.repo,LATEST,route)
            gated=g.render(self.repo,LATEST,route,True)
            self.assertNotIn("ci/d09_original_gate.py --case",plain)
            y=yaml.safe_load(gated)
            run=y["jobs"]["verify"]["steps"][0]["run"]
            self.assertIn(g.ORIGINAL_GATE_BASE,run)
            self.assertIn("test_d09_original_gate.py -q",run)
            self.assertIn("git cat-file -e",run)
            self.assertIn('test "$distance" -le '+str(g.validate_parent(self.repo,LATEST,True)-1-g.DEPTH_RESERVE),run)
            for path,meta in g.GATE_TREES.items():
                self.assertIn(meta+"\t"+path,run)
                self.assertIn(g.digest(g.git(self.repo,"show",LATEST+":"+path))+"  "+path,run)
            self.assertEqual(run.count("ci/d09_original_gate.py --case"),1)
            self.assertIn("--case "+g.GATE_CASES[route]+" >> citation-proof/run.log 2>&1 3>&- || result=fail",run)
            self.assertLess(run.index("run_native.sh "+route),run.index("ci/d09_original_gate.py --case"))
            self.assertLess(run.index("ci/d09_original_gate.py --case"),run.index("ci/d09/seal.py \"$result\""))
            self.assertIn('if [[ "$result" == pass ]]',run)
            sp.run(["bash","-n"],input=run,text=True,check=True)
            head=self.activation(route,LATEST,gated=True)
            g.verify_activation(self.repo,LATEST,head,route,True)
            with self.assertRaises(ValueError):g.verify_activation(self.repo,LATEST,head,route,False)
        with self.assertRaises(ValueError):g.render(self.repo,g.BASELINE,"share",True)
        for path in g.GATE_TREES:
            parent=self.commit(LATEST,[(path,b"drift","100644")],"drift")
            with self.assertRaises(ValueError):g.render(self.repo,parent,"open",True)
    def test_local_fresh_shallow_clone_pretoolchain(self):
        # Exercise actual generated INPUTS/CANDIDATE shell before any Mac
        # requirement. Replace only the public fetch URL with our private
        # offline clone's file URI; no external fetch. Exact child is local.
        for route in ("share","open"):
            head=self.activation(route,LATEST,gated=True)
            self.git("update-ref","refs/heads/offline-pretoolchain-"+route,head)
            run=yaml.safe_load(g.render(self.repo,LATEST,route,True))["jobs"]["verify"]["steps"][0]["run"]
            script=run.split("export DEVELOPER_DIR=",1)[0]
            script=script.replace("https://github.com/jinzhx2026/duo-reader.git",self.repo.as_uri())
            with tempfile.TemporaryDirectory() as tmp:
                env=dict(os.environ,RUNNER_TEMP=tmp,GITHUB_SHA=head)
                env.pop("RUNNER_DEBUG",None)
                done=sp.run(["bash","-c",script],env=env,text=True,capture_output=True,timeout=120)
                self.assertEqual(done.returncode,0,done.stdout+done.stderr)
                self.assertIn("SHARE_ROUTE_REGRESSIONS OK",done.stdout)
                self.assertIn("CANDIDATE OK",done.stdout)
            with tempfile.TemporaryDirectory() as tmp:
                env=dict(os.environ,RUNNER_TEMP=tmp,GITHUB_SHA=head);env.pop("RUNNER_DEBUG",None)
                shallow=script.replace("--depth="+str(g.validate_parent(self.repo,LATEST,True)),"--depth=64")
                done=sp.run(["bash","-c",shallow],env=env,text=True,capture_output=True,timeout=120)
                self.assertNotEqual(done.returncode,0)
                self.assertNotIn("CANDIDATE OK",done.stdout)
    def test_generator_refuses_incomplete_local_history(self):
        self.git("update-ref","refs/heads/offline-shallow-parent",LATEST)
        with tempfile.TemporaryDirectory() as tmp:
            shallow=Path(tmp)/"shallow"
            sp.run(["git","clone","-q","--depth=128","--no-checkout","--branch","offline-shallow-parent",self.repo.as_uri(),str(shallow)],check=True)
            with self.assertRaisesRegex(ValueError,"complete local ancestry"):
                g.render(shallow,LATEST,"share",True)
    def test_gate_control_flow_with_offline_stub_only(self):
        run=yaml.safe_load(g.render(self.repo,LATEST,"share",True))["jobs"]["verify"]["steps"][0]["run"]
        block=run.split("phase=ORIGINAL_SAMPLE_GATE\n",1)[1].split("phase=SEAL",1)[0]
        for initial,stub_rc,expected,invokes in (("pass",0,"pass",True),("pass",1,"fail",True),("fail",0,"fail",False)):
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)
                (path/"citation-proof").mkdir();(path/"citation-proof/run.log").write_text("offline test log\n")
                stub=path/"python3";stub.write_text("#!/bin/sh\necho OFFLINE-GATE-STUB\nexit "+str(stub_rc)+"\n");stub.chmod(0o700)
                script='set -euo pipefail\nexec 3>&1\nresult='+initial+'\ntemp="$PWD"\nDEVELOPER_DIR=dummy\n'+block+'\nprintf "FINAL %s\n" "$result"\n'
                done=sp.run(["bash","-c",script],cwd=path,env=dict(os.environ,PATH=tmp+":"+os.environ["PATH"]),text=True,capture_output=True,check=True)
                self.assertIn("FINAL "+expected,done.stdout)
                self.assertEqual("OFFLINE-GATE-STUB" in (path/"citation-proof/run.log").read_text(),invokes)

if __name__=="__main__":unittest.main()
