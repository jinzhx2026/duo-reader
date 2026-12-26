"""Combined35 actual shallow source reconstruction and aggregate control."""
import hashlib,importlib.util,json,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE="6de13c6a7ae7135fe54632882576ddf5e7022f81"
DIR="ci/combined35-compile-draft"
def git(root,*a):return sp.check_output(["git","-C",str(root),*a],timeout=90)
spec=importlib.util.spec_from_file_location("combined_runner",HERE/"run.py");runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
class Tests(unittest.TestCase):
    def test_exact_detached_depth256_source_f04_and_d04_extract(self):
        with tempfile.TemporaryDirectory(prefix="combined35-proof-") as t:
            t=Path(t);origin=t/"origin";root=t/"shallow";root.mkdir()
            sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(origin)],check=True)
            git(origin,"checkout","-q","--detach",BASE)
            dest=origin/DIR;dest.mkdir()
            for n in ("manifest.json","check.py","run.py"):shutil.copyfile(HERE/n,dest/n)
            git(origin,"add",DIR);git(origin,"-c","user.name=test","-c","user.email=test@example.invalid","commit","-qm","Synthetic combined35 source")
            ref=git(origin,"rev-parse","HEAD").decode().strip()
            git(root,"init","-q");git(root,"-c","credential.helper=","fetch","-q","--depth=256","--no-tags",origin.as_uri(),ref)
            git(root,"checkout","-q","--detach","FETCH_HEAD")
            cmd=[sys.executable,"-I","-B",str(root/DIR/"run.py")]
            p=sp.run([*cmd,"check","--ref",ref],cwd=root,stdout=sp.PIPE,stderr=sp.STDOUT,check=True,timeout=180)
            self.assertIn(b"THIRD_F04_SOURCE_ONLY PASS",p.stdout)
            self.assertIn(b"COMBINED35_D04_EXACT_EXTRACT_ONLY PASS",p.stdout)
            self.assertIn(b"COMBINED35_SOURCE_REGRESSIONS OK",p.stdout)
            sp.run([*cmd,"prepare","--ref",ref],cwd=root,check=True,timeout=120)
            m=json.loads((HERE/"manifest.json").read_text());self.assertEqual(len(m["final"]),35)
            for n,h in m["final"].items():self.assertEqual(hashlib.sha256((root/n).read_bytes()).hexdigest(),h)
            self.assertNotEqual(sp.run([*cmd,"prepare","--ref",ref],cwd=root,capture_output=True).returncode,0)
            print("ACTUAL_LOCAL_DEPTH256_COMBINED_F04_D04_PREPARE35_OK")
    def test_independent_failures_do_not_skip_later_groups_or_app(self):
        calls=[]
        class Dummy:
            APP_MARKER="app"
            def toolchain(self,*a):return "/sdk"
            def verify_prepared(self,*a):pass
            def phase(self,*a):
                label=a[2];calls.append(label)
                return label not in ("E02-annotation-compile","D04-removal-focus-extract")
            def need(self,ok,msg):
                if not ok:raise RuntimeError(msg)
        d=Dummy();m=json.loads((HERE/"manifest.json").read_text())
        with self.assertRaisesRegex(RuntimeError,"combined new fixture"):
            runner.aggregate(REPO,BASE,None,d,d,None,m,d,None)
        self.assertEqual(calls,["E02-annotation-compile","A06-appearance-compile","A06-appearance-fixture","A07-progress-compile","A07-progress-fixture","D04-removal-focus-extract","A03-rtl-offset-compile","A03-rtl-offset-fixture","strict-app-execution"])
    def test_manifest_and_d04_exact_extract_scope(self):
        m=json.loads((HERE/"manifest.json").read_text())
        self.assertEqual(len(m["previous_third"]["final"]),34);self.assertEqual(len(m["final"]),35)
        self.assertEqual([x["id"] for x in m["steps"]],["A07","D04","A03-phone","A03-imported"])
        self.assertEqual(set(m["d04_extracts"]),{"Rules.swift","Index.swift","Book.swift"})
        self.assertEqual(m["host_checks"][3]["marker"],"D04_REMOVAL_FOCUS_CHECKS_OK")
        self.assertEqual(m["source_checks"][0]["count"],4)
        self.assertNotIn("DuoReaderUITests/ProgressRotationTests.swift",m["final"])
        self.assertNotIn("DuoReaderUITests/DecisionFailClosedTests.swift",m["final"])
if __name__=="__main__":unittest.main()
