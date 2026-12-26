from pathlib import Path
import subprocess as sp, sys, tempfile, unittest
import yaml
import generate_share_workflow as g
SOURCE=Path(sys.argv.pop(1)).resolve()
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
    def activation(self,route,parent=g.BASELINE,extra=(),mode="100644",msg=None,override=None):
        _,path,label=g.ROUTES[route]
        data=g.render(self.repo,parent,route).encode() if override is None else override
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
if __name__=="__main__":unittest.main()
