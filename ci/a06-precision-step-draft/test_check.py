"""Exact isolated source replay and actual Swift host optional; no native/UI."""
import os,pathlib,subprocess as sp,sys,tempfile,unittest,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent; REPO=Path(sys.argv.pop(1)).resolve()
DIR="ci/a06-precision-step-draft"
BASE="ebebb89d2495f2d0f2f57829ce53d0ff07421347"
def git(root,*a):return sp.check_output(["git","-C",str(root),*a],timeout=120)
class Tests(unittest.TestCase):
    def test_exact_source_and_optional_swift(self):
        with tempfile.TemporaryDirectory() as td:
            top=Path(td);root=top/"repo"
            sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(root)],check=True)
            git(root,"checkout","-q","--detach",BASE);dest=root/DIR;dest.mkdir()
            for n in ("check.py","manifest.json","precision.patch","Fixture.swift.in"):shutil.copyfile(HERE/n,dest/n)
            git(root,"add",DIR);git(root,"-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","isolated precision candidate")
            ref=git(root,"rev-parse","HEAD").decode().strip()
            cmd=[sys.executable,"-B",str(dest/"check.py"),"--repo",str(root),"--ref",ref]
            out=top/"precision.swift";sp.run([*cmd,"--out",str(out)],check=True,timeout=240)
            self.assertIn("private enum PaperBrightnessPrecision",out.read_text())
            self.assertIn("for p in 64...100",out.read_text())
            self.assertNotEqual(sp.run([*cmd,"--out",str(out)],capture_output=True).returncode,0)
            if shutil.which("swiftc"):
                exe=top/"precision";sp.run(["swiftc",str(out),"-o",str(exe)],check=True,timeout=120)
                self.assertEqual(sp.check_output([str(exe)],timeout=30).decode().strip(),"A06_PAPER_BRIGHTNESS_PRECISION_HOST_OK")
            else: print("Swift host not available; actual fixture not executed")
            with (dest/"precision.patch").open("ab") as f:f.write(b"\n")
            self.assertNotEqual(sp.run(cmd,capture_output=True).returncode,0)
    def test_projection_only(self):
        def percent(dim):return round((1-min(.36,max(0,dim)))*100)
        def step(dim,up):return (100-min(100,max(64,percent(dim)+(1 if up else -1))))/100
        for p in range(64,101):
            dim=(100-p)/100
            self.assertEqual(percent(step(dim,True)),min(p+1,100))
            self.assertEqual(percent(step(dim,False)),max(p-1,64))
        for initial in (80,81,87):
            dim=(100-initial)/100
            for _ in range(abs(82-initial)):dim=step(dim,initial<82)
            self.assertEqual(dim,.18)
if __name__=="__main__":unittest.main()
