import hashlib,importlib.util,json,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE="8a10d83ba17c743df801d50c269ecde4689b5c1e"
DIR="ci/third-batch-compile-draft"
def git(root,*a):return sp.check_output(["git","-C",str(root),*a],timeout=90)
spec=importlib.util.spec_from_file_location("third_runner_test",HERE/"run.py");runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
class Tests(unittest.TestCase):
    def test_exact_detached_depth256_source_and_f04(self):
        with tempfile.TemporaryDirectory(prefix="third-source-proof-") as t:
            t=Path(t);origin=t/"origin";root=t/"shallow";root.mkdir()
            sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(origin)],check=True)
            git(origin,"checkout","-q","--detach",BASE)
            dest=origin/DIR;dest.mkdir()
            for n in ("manifest.json","check.py","run.py"):shutil.copyfile(HERE/n,dest/n)
            git(origin,"add",DIR)
            git(origin,"-c","user.name=test","-c","user.email=test@example.invalid","commit","-qm","Synthetic third batch source draft")
            ref=git(origin,"rev-parse","HEAD").decode().strip()
            git(root,"init","-q")
            git(root,"-c","credential.helper=","fetch","-q","--depth=256","--no-tags",origin.as_uri(),ref)
            git(root,"checkout","-q","--detach","FETCH_HEAD")
            cmd=[sys.executable,"-I","-B",str(root/DIR/"run.py")]
            sp.run([*cmd,"check","--ref",ref],cwd=root,check=True,timeout=180)
            sp.run([*cmd,"prepare","--ref",ref],cwd=root,check=True,timeout=120)
            m=json.loads((HERE/"manifest.json").read_text());self.assertEqual(len(m["final"]),34)
            for p,h in m["final"].items():self.assertEqual(hashlib.sha256((root/p).read_bytes()).hexdigest(),h)
            self.assertNotEqual(sp.run([*cmd,"prepare","--ref",ref],cwd=root,capture_output=True).returncode,0)
    def test_independent_two_new_fixture_failures_and_app_attempt(self):
        calls=[]
        class Dummy:
            APP_MARKER="app"
            def toolchain(self,*a):return "/sdk"
            def verify_prepared(self,*a):pass
            def phase(self,*a):
                label=a[2];calls.append(label)
                return label!="E02-annotation-compile"
            def need(self,ok,msg):
                if not ok:raise RuntimeError(msg)
        d=Dummy();m=json.loads((HERE/"manifest.json").read_text())
        with self.assertRaisesRegex(RuntimeError,"third actual fixture"):
            runner.aggregate(REPO,BASE,d,d,None,m,d,None)
        self.assertEqual(calls,["E02-annotation-compile","A06-appearance-compile","A06-appearance-fixture","strict-app-execution"])
    def test_manifest_only_frozen_scope(self):
        m=json.loads((HERE/"manifest.json").read_text())
        self.assertEqual(len(m["actual_second"]["pins"]),84)
        self.assertEqual(len(m["actual_second"]["final"]),30)
        self.assertEqual(len(m["final"]),34)
        self.assertEqual([s["id"] for s in m["steps"]],["E02","A06","F04"])
        self.assertEqual([p["id"] for p in m["host_checks"]],["E02-annotation","A06-appearance"])
        self.assertEqual(m["source_checks"][0]["count"],4)
        self.assertNotIn("DuoReader/DecisionFileFaultControls.swift",m["final"])
        self.assertNotIn("DuoReaderUITests/DecisionFailClosedTests.swift",m["final"])
if __name__=="__main__":unittest.main()
