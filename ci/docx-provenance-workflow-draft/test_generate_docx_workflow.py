"""Offline generator adversarial tests in anonymous local clones, no remote operation."""
from pathlib import Path
import subprocess as sp, sys, tempfile, unittest
import yaml
import generate_docx_workflow as g
SOURCE=Path(sys.argv.pop(1)).resolve()
CANDIDATE=None
if "--candidate-native" in sys.argv:
    at=sys.argv.index("--candidate-native");CANDIDATE=Path(sys.argv[at+1]).resolve()
    del sys.argv[at:at+2]
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.repo=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True)
        cls.git("config","user.name","Offline Scope Test")
        cls.git("config","user.email","offline-test@example.invalid")
        cls.parent=cls.git("rev-parse","HEAD")
        if CANDIDATE is not None:
            # Local test-only commit from the pinned pre-tree and exact
            # reviewed candidate files; no dynamic source pin derivation.
            cls.git("read-tree",g.BASELINE)
            for name in ("receipt.py","test_receipt.py","README.md"):
                raw=(CANDIDATE/name).read_bytes()
                oid=cls.git("hash-object","-w","--stdin",data=raw)
                cls.git("update-index","--add","--cacheinfo",f"100644,{oid},{g.NATIVE_SCOPE}/{name}")
            cls.parent=cls.git("commit-tree",cls.git("write-tree"),"-p",g.BASELINE,"-m","offline reviewed source tree")
        g.validate_parent(cls.repo,cls.parent)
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
    def activation(self,parent=None,extra=(),mode="100644",msg=None,override=None):
        parent=parent or self.parent
        data=g.render(self.repo,parent).encode() if override is None else override
        return self.commit(parent,[(g.PATH,data,mode),*extra],msg or g.MESSAGE)
    def test_structure_pin_and_syntax(self):
        raw=g.render(self.repo,self.parent);y=yaml.safe_load(raw)
        self.assertEqual(y["on"],{"push":{"branches":["codex/shelf-atlas-273"],"paths":[g.PATH]}})
        self.assertEqual(y["permissions"],{})
        self.assertEqual(y["concurrency"],{"group":"duo-d09-root-273","cancel-in-progress":False})
        j=y["jobs"]["verify"];steps=j["steps"];run=steps[0]["run"]
        self.assertEqual(j["runs-on"],"xcode-27")
        for s in (self.parent,g.MESSAGE,"github.run_attempt == '1'","github.event.repository.private == false"):
            self.assertIn(s,j["if"])
        self.assertEqual(steps[1]["uses"],"actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9")
        self.assertEqual(steps[1]["with"]["path"],"${{ runner.temp }}/d09-transfer/object.age")
        self.assertEqual(steps[1]["with"]["retention-days"],1)
        self.assertEqual(steps[1]["with"]["name"],"d09-docx-provenance-${{ github.run_id }}")
        for s in (g.RECIPIENT,"ci/original_sample_table.py","exec >/dev/null 2>&1","DOCX_PROVENANCE_DISPOSABLE_ROOT", "private-run.sh",
                  "$runner_temp/d09-transfer/object.age","git apply --check --whitespace=error"):
            self.assertIn(s,run)
        self.assertNotIn("age1qjs",raw);self.assertNotIn("workflow_dispatch",raw);self.assertNotIn("secrets.",raw)
        self.assertNotIn("ci/d09/seal.py \"$result\"",run) # wrapper alone encrypts
        self.assertNotIn("Phone.xcresult",steps[1]["with"]["path"])
        sp.run(["bash","-n"],input=run,text=True,check=True)
        trees=run.split("cat > ../trees <<'TREE_PINS'\n")[1].split("\nTREE_PINS")[0]
        actual=self.git("ls-tree",self.parent,"--",*(g.PRODUCT+g.SUPPORT))
        self.assertEqual(trees,"\n".join(sorted(actual.splitlines(),key=lambda row:row.split("\t")[1])))
        self.assertEqual(run.split("cat > ../inputs <<'INPUTS'\n")[1].split("\nINPUTS")[0].splitlines(),g.pins(self.repo,self.parent))
    def test_exact_activation_and_retry(self):
        head=self.activation();g.verify_activation(self.repo,self.parent,head)
        note=self.commit(head,[("offline-note.md",b"benign","100644")],"note")
        retried=self.activation(note);g.verify_activation(self.repo,note,retried)
        self.assertEqual(g.status(self.repo,note),"M")
    def test_wrong_scope_mode_message_bytes(self):
        for kw in ({"extra":[("extra.md",b"x","100644")]},{"mode":"100755"},{"mode":"120000","override":b"target"},{"msg":"wrong"},{"override":b"wrong"}):
            with self.subTest(kw=kw),self.assertRaises(ValueError):
                g.verify_activation(self.repo,self.parent,self.activation(**kw))
    def test_parent_and_merge_reject(self):
        head=self.activation()
        note=self.commit(self.parent,[("offline-note.md",b"x","100644")],"note")
        with self.assertRaises(ValueError):g.verify_activation(self.repo,note,head)
        with self.assertRaises(ValueError):g.render(self.repo,self.parent[:7])
        merge=self.commit(self.parent,[(g.PATH,g.render(self.repo,self.parent).encode(),"100644")],g.MESSAGE,extra_parent=note)
        with self.assertRaises(ValueError):g.verify_activation(self.repo,self.parent,merge)
    def test_sensitive_parent_drift(self):
        for p in ("DuoReader/LibraryView.swift","ci/docx-provenance-native/private-run.sh",
                  "ci/docx-provenance-native/extra.py","ci/docx-provenance-draft/provenance.patch",
                  "ci/docx-d09/DOCXRootTests.swift","ci/docx-sdk273/Harbor.b64","ci/receipt/verify.py",
                  "ci/d09/seal.py","ci/start-ab/ab.py","ci/record_phone_layout.py","ci/original_sample_table.py","Config/Groups.entitlements"):
            with self.subTest(p=p),self.assertRaises(ValueError):
                g.render(self.repo,self.commit(self.parent,[(p,b"drift","100644")],"drift"))
    def test_unsafe_existing_workflow(self):
        bad=self.commit(self.parent,[(g.PATH,b"target","120000")],"bad")
        with self.assertRaises(ValueError):g.render(self.repo,bad)
    def test_pre_sample_tree_cannot_activate(self):
        with self.assertRaises(ValueError):g.render(self.repo,g.BASELINE)
    def test_exact_allowlist_and_recipient(self):
        g.validate_parent(self.repo,self.parent)
        self.assertEqual(g.members(g.blob(self.repo,self.parent,"ci/docx-provenance-native/receipt.py"),"ALLOWED"),g.ALLOW)
        self.assertEqual(g.members(g.blob(self.repo,self.parent,"ci/receipt/verify.py"),"DOCX_PROVENANCE"),g.ALLOW)
if __name__=="__main__":unittest.main()
