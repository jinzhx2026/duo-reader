"""Exact detached 31-source preparation and synthetic passive evidence negatives."""
import importlib.util,subprocess as sp,sys,tempfile,shutil,unittest,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import prepare as p,audit as a
REPO=Path(sys.argv.pop(1)).resolve()
REF="2328c449e210c8de31a6f86ebb4691db25a0a5af"
def git(root,*args):return sp.check_output(["git","--no-replace-objects","-C",str(root),*args],timeout=60)
I="0C482A3A-8B4D-45E7-B906-3B30B3F01A11";J="F0EA8C0E-506C-49D7-9F01-B9341CC02244"
def row(auth="denied",phase="true",ready="true",net="online",mainland="false",country="false",checking="false",request="false",instance=I,session=2,generation=4):
    d=locals();return ";".join(f"{k}={v}" for k,v in d.items())
def evidence():
    states=[("before",1,"本地典藏",row(auth="notDetermined",session=1,generation=2)),("denied",4,"本地典藏",row()),("english",5,"本地典藏",row()),("reopened",9,"中国大陆",row(instance=J,session=1,generation=3,mainland="true")),("recheck",10,"中国大陆",row(instance=J,session=1,generation=4,mainland="true"))]
    marks=[("permission-tap",2),("native-deny-tap",3),("first-close-tap",6),("first-close-returned",8),("second-close-tap",11),("second-close-returned",13)]
    log="\n".join([f"D06_PERMISSION_STATE {n} {t} {scope} {v}" for n,t,scope,v in states]+[f"D06_PERMISSION_MARK {n} {t}" for n,t in marks])
    audits=[(6.1,"D06_PERMISSION_CLOSE "+row(phase="false",ready="false",net="unknown",session=3,generation=5)),(6.2,"D06-return-action-true"),(6.3,"D06-store-disappeared"),(11.1,"D06_PERMISSION_CLOSE "+row(phase="false",ready="false",net="unknown",instance=J,session=2,generation=5)),(11.2,"D06-return-action-true"),(11.3,"D06-store-disappeared")]
    raw="\n".join(f"321\t{stamp}\t{stamp}\t{label}" for stamp,label in audits)
    return log,raw
class Tests(unittest.TestCase):
    def test_exact_actual30_and_passive_fixture(self):
        with tempfile.TemporaryDirectory(prefix="d06-permission-source-") as t:
            r=Path(t)/"repo";sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(r)],check=True,timeout=90);git(r,"checkout","-q","--detach",REF)
            dst=r/p.DIR;dst.mkdir()
            for n in ("prepare.py","D06PermissionTests.swift","audit.py"):shutil.copyfile(HERE/n,dst/n)
            git(r,"add",p.DIR);git(r,"-c","user.name=offline","-c","user.email=offline@example.invalid","commit","-qm","synthetic passive D06 permission candidate")
            ref=git(r,"rev-parse","HEAD").decode().strip()
            code=[sys.executable,"-I","-B",str(dst/"prepare.py"),"--ref",ref]
            sp.run(code,cwd=r,check=True,timeout=180)
            self.assertEqual(p.sha((r/p.SOURCE).read_bytes()),p.POST);self.assertEqual(p.sha((r/p.FIXTURE).read_bytes()),p.TEST_SHA)
            # Exact full postimage reconstruction in prepared tree; the
            # prior helper uses committed inputs, not injected fixture flags.
            script=f"""import sys
sys.path.insert(0,{str(dst)!r})
import prepare as p
from pathlib import Path
old,g,initial,final=p.reconstruct(Path.cwd(),{ref!r})
assert len(final)==31
assert p.canonical({{n:p.sha((Path.cwd()/n).read_bytes()) for n in final}})==p.FINAL_MAP
"""
            sp.run([sys.executable,"-I","-B","-c",script],cwd=r,check=True,timeout=180)
            self.assertNotEqual(sp.run(code,cwd=r,capture_output=True).returncode,0)
            source=(r/p.SOURCE).read_text()
            self.assertIn("guard accepts(manager), authorized, let fix",source)
            self.assertIn("guard accepts(manager), generation == request",source)
            self.assertIn("locator.clear()\n                #if targetEnvironment(simulator)\n                locator.d06PermissionClosed()",source)
            self.assertIn("guard phase == .active, locator.shopReady, !locator.checking else { return .local }",source)
            extra=source.split("func d06PermissionState",1)[1].split("func d06PermissionClosed",1)[0]
            self.assertNotIn("coordinate",extra);self.assertNotIn("requestLocation()",extra)
    def test_actual_test_route_no_fake_inputs(self):
        f=(HERE/"D06PermissionTests.swift").read_text()
        self.assertIn('app.launchArguments = ["-shelfAudit", "-d06PermissionAudit"]',f)
        for bad in ('-regionProof','-sourceChanges','-accountProof','-collection.region','simctl','UserDefaults','coordinate(with','-nosplash'):
            self.assertNotIn(bad,f)
        for good in ('com.apple.springboard','Don’t Allow','notDetermined','"denied", "denied"','"denied", "recheck"','app.buttons["library-store"]','app.buttons["source-language"]','try close("second-close")'):
            self.assertIn(good,f)
    def test_passive_scope_and_close_negative(self):
        log,raw=evidence();self.assertIn("NATIVE_RUNNER_STILL_REQUIRED",a.validate(log,raw))
        for l,r in ((log.replace("中国大陆","美国"),raw),(log.replace("country=false","country=true"),raw),(log.replace("auth=denied","auth=authorized"),raw),(log.replace("ready=true","ready=false"),raw),(log.replace("D06_PERMISSION_MARK native-deny-tap 3",""),raw),(log,raw.replace("session=3","session=2",1)),(log,raw.replace("D06-return-action-true","none",1)),(log,raw.replace("321\t11.2","777\t11.2"))):
            with self.assertRaises(RuntimeError):a.validate(l,r)
if __name__=="__main__":unittest.main()
