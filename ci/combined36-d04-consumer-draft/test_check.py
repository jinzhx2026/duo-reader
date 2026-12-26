"""Actual combined36 source-only prep, reversal, diagnostic/dirty/tamper negatives."""
import importlib.util,json,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=Path(sys.argv.pop(1)).resolve()
BASE="b9fdfefbada886a72b9609ea4cbcf94c7f96a150"
DESCENDANT="ddc343e7588b15163ce095b8be16c9a2234762ca"
def load():
    spec=importlib.util.spec_from_file_location("combined36",HERE/"check.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/"repo"
        sp.run(["git","clone","--shared","--no-checkout",str(REPO),str(self.root)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        self.git("checkout","--detach",BASE);self.m=load()
    def tearDown(self):self.tmp.cleanup()
    def git(self,*a):return sp.check_output(["git","--no-replace-objects","-C",str(self.root),*a],timeout=60)
    def cmd(self,mode,ref=BASE,ok=True):
        p=sp.run([sys.executable,"-I","-B",str(HERE/"check.py"),mode,"--ref",ref],cwd=self.root,text=True,capture_output=True,timeout=120)
        self.assertEqual(p.returncode==0,ok,p.stdout+p.stderr);return p
    def test_exact_36_source_and_reverse_to_previous35(self):
        m=self.m.manifest();self.cmd("check");self.cmd("prepare");self.cmd("verify")
        self.assertEqual(len(m["final"]),36)
        for n,h in m["final"].items():self.assertEqual(self.m.sha((self.root/n).read_bytes()),h,n)
        self.assertFalse((self.root/self.m.DIAGNOSTIC).exists())
        self.assertEqual(set(m["final"])-set(m["previous_combined35"]["final"]),{self.m.PRODUCT})
        self.assertEqual(m["new_host_checks"],[])
        # Prove actual consumer binding/clear path unchanged outside patch
        # scope and exact removal behavior without claiming real UI.
        source=(self.root/self.m.PRODUCT).read_text()
        self.assertIn("beforePersonalRack = selectedRackIdentity",source)
        self.assertIn("if let direction = collection.focus { visit(direction) }",source)
        self.assertIn("else if section != nil && (beforePersonalRack == nil || selectedRackIdentity != beforePersonalRack)",source)
        self.assertIn("defer { beforePersonalRack = nil }",source)
        self.assertIn("private func stopRotation()",source)
        self.assertIn("section = nil",source.split("private func stopRotation()",1)[1].split("private func liveTransit",1)[0])
        patch=self.root/m["step"]["path"]
        self.git("apply","--reverse",str(patch))
        for n,h in m["previous_combined35"]["final"].items():self.assertEqual(self.m.sha((self.root/n).read_bytes()),h,n)
        self.assertEqual(self.m.sha((self.root/self.m.PRODUCT).read_bytes()),m["step"]["pre"][self.m.PRODUCT])
        # Old combined35 gate still accepts reverted scope, not the new 36.
        script='''import importlib.util,sys
from pathlib import Path
p=Path("ci/combined35-compile-draft/check.py")
s=importlib.util.spec_from_file_location("old",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
_,_,old,follow,_,g,_=m.load(Path.cwd(),sys.argv[1]);assert len(old.verify_prepared(Path.cwd(),sys.argv[1],follow,g))==35'''
        sp.run([sys.executable,"-I","-B","-c",script,BASE],cwd=self.root,check=True)
        self.git("apply","--whitespace=error",str(patch));self.cmd("verify");self.cmd("prepare",ok=False)
        self.assertNotEqual(sp.run([sys.executable,"-I","-B","-c",script,BASE],cwd=self.root,capture_output=True).returncode,0)
    def test_exact_descendant_source_and_dirty_or_diagnostic_rejection(self):
        self.git("checkout","--detach",DESCENDANT)
        self.cmd("check",DESCENDANT);self.cmd("prepare",DESCENDANT);self.cmd("verify",DESCENDANT)
        diagnostic=self.root/self.m.DIAGNOSTIC
        diagnostic.write_text("synthetic unrelated diagnostic")
        self.cmd("verify",DESCENDANT,ok=False);diagnostic.unlink()
        path=self.root/self.m.PRODUCT;path.write_bytes(path.read_bytes()+b"\n")
        self.cmd("verify",DESCENDANT,ok=False)
    def test_tampered_consumer_and_prior_source_rejected(self):
        m=self.m.manifest();p=self.root/m["step"]["path"]
        raw=p.read_bytes();p.write_bytes(raw+b"\n")
        self.cmd("check",ok=False);p.write_bytes(raw)
        p=self.root/m["previous_combined35"]["manifest"];p.write_bytes(p.read_bytes()+b"\n")
        self.cmd("check",ok=False)
if __name__=="__main__":unittest.main()
