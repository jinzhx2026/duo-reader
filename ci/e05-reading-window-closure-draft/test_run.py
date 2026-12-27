"""Actual isolated restored product maps, exact host command and closure negatives."""
import contextlib,io,os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import run as r
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
BASE=r.PINS[r.GROUP][1]
class Tests(unittest.TestCase):
    def test_both_actual_source_maps_and_exact_host_commands(self):
        for scope in r.SCOPES:
            with self.subTest(scope=scope),tempfile.TemporaryDirectory() as td:
                work=Path(td);root=work/"repo"
                sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(root)],check=True)
                git=lambda *a:sp.check_output(["git","-C",str(root),*a],timeout=100)
                git("checkout","-q","--detach",BASE);dest=root/r.DIR;dest.mkdir()
                for n in HERE.iterdir():
                    if n.is_file():shutil.copy(n,dest/n.name)
                git("add",r.DIR);git("-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","Synthetic host dependency closure source")
                ref=git("rev-parse","HEAD").decode().strip()
                cmd=[sys.executable,"-I","-B",str(dest/"run.py"),scope]
                for mode in ("check","prepare"):sp.run([*cmd,mode,"--ref",ref],cwd=root,check=True,timeout=300)
                saved=Path.cwd();os.chdir(root)
                try:
                    m,ctx,e05=r.load(root,ref,scope);base,prior,old,follow,finalmap,g,first,filelist=ctx[:8]
                    self.assertEqual(r.mapsha(finalmap),r.SCOPES[scope]["map"])
                    self.assertEqual(len(old.verify_prepared(root,ref,follow,g)),r.SCOPES[scope]["count"])
                    self.assertEqual(e05.HOST_INPUTS,r.OLD_INPUTS)
                    self.assertEqual(finalmap[r.LAYOUT],r.LAYOUT_SHA)
                    if scope=="group39-b":self.assertEqual(m.HOSTS,("D01","E01","E04","E05"))
                    original=r.bind_host(e05);calls=[]
                    class Fake:
                        def phase(self,rr,ww,label,cmd,*args):
                            calls.append((label,[str(x) for x in cmd],args))
                            return self.ok
                    fake=Fake();fake.ok=False
                    try:
                        hostdir=work/"host";hostdir.mkdir()
                        self.assertFalse(e05.host(root,ref,fake,g,"synthetic-sdk",hostdir))
                        self.assertEqual(len(calls),1)
                        expected=["xcrun","--sdk","macosx","swiftc","-swift-version","5","-sdk","synthetic-sdk","-parse-as-library",
                                  *[str(root/n) for n in r.CLOSED_INPUTS],str(root/r.FIXTURE),"-o",str(hostdir/"e05-scope")]
                        self.assertEqual(calls[0],("E05-scope-compile",expected,(300,)))
                        self.assertEqual(e05.HOST_INPUTS,r.OLD_INPUTS)
                        calls.clear();fake.ok=True
                        self.assertTrue(e05.host(root,ref,fake,g,"synthetic-sdk",hostdir))
                        self.assertEqual(calls,[
                            ("E05-scope-compile",expected,(300,)),
                            ("E05-scope-fixture",[str(hostdir/"e05-scope")],(120,r.HOST_MARKER)),
                        ])
                        self.assertEqual(e05.HOST_INPUTS,r.OLD_INPUTS)
                        calls.clear()
                        for n in (r.LAYOUT,r.WINDOW):
                            file=root/n;raw=file.read_bytes();file.write_bytes(raw+b"\n")
                            with self.assertRaisesRegex(RuntimeError,"exact prepared host closure member"):e05.host(root,ref,fake,g,"synthetic-sdk",hostdir)
                            file.write_bytes(raw)
                        self.assertEqual(calls,[])
                        self.assertEqual(e05.HOST_INPUTS,r.OLD_INPUTS)
                    finally:e05.host=original
                    # Existing strict gate still owns exact application source scope.
                    self.assertEqual(len(old.verify_prepared(root,ref,follow,g)),r.SCOPES[scope]["count"])
                finally:os.chdir(saved)
    def test_fix_does_not_change_other_group_or_fixture_contract(self):
        root=REPO;ref=BASE
        self.assertEqual(set(r.CLOSED_INPUTS)-set(r.OLD_INPUTS),{r.LAYOUT})
        self.assertEqual({n:r.CLOSED_INPUTS[n] for n in r.OLD_INPUTS},r.OLD_INPUTS)
        self.assertNotEqual(r.SCOPES["e05"]["map"],r.SCOPES["group39-b"]["map"])
        e05=r.module(root,ref,r.EO);r.e05_identity(e05)
        e05.HOST_INPUTS={**e05.HOST_INPUTS,r.LAYOUT:r.LAYOUT_SHA}
        with self.assertRaises(RuntimeError):r.e05_identity(e05)
        with self.assertRaises(RuntimeError):r.dependency_proof(b"bad",b"bad")
if __name__=="__main__":unittest.main()
