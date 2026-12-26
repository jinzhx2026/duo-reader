"""Offline exact-parent generator/preparation tests. No Mac or network."""
import importlib.util, json, os, subprocess as sp, sys, tempfile, unittest, shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=Path(sys.argv.pop(1)).resolve()
BASE="816e5a55be785d58fbbc37e69ed9b46c3b039bc6"
DIR="ci/second-batch-run-draft"
def git(root,*args):return sp.check_output(["git","-C",str(root),*args],timeout=60)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(cls.root)],check=True)
        git(cls.root,"checkout","-q","--detach",BASE)
        dest=cls.root/DIR;dest.mkdir()
        for n in ("compile.py","build_wiring.py","test_wiring.py"):shutil.copyfile(HERE/n,dest/n)
        git(cls.root,"add",DIR)
        git(cls.root,"-c","user.name=test","-c","user.email=test@example.invalid","commit","-qm","Synthetic local second source draft")
        cls.parent=git(cls.root,"rev-parse","HEAD").decode().strip()
        cls.out=Path(cls.tmp.name)/"out"
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_generator_one_exact_workflow_shell(self):
        cmd=[sys.executable,"-I","-B",str(self.root/DIR/"build_wiring.py"),"--parent",self.parent,"--out",str(self.out)]
        sp.run(cmd,cwd=self.root,check=True)
        files=[p for p in self.out.rglob("*") if p.is_file()]
        self.assertEqual(len(files),1);s=files[0].read_text()
        for x in ("github.event.before == '"+self.parent+"'","runs-on: xcode-27","group: duo-d09-root-273","cancel-in-progress: false","permissions: {}","--depth=256","SECOND_BATCH_FIXTURES_AND_STRICT_COMPILE_ONLY OK","PRIOR_STRICT_FIRST_BATCH_RUN 51969990602 VERIFIED","USER=\"$runner_account\" LOGNAME=\"$runner_account\"","actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9","diagnostics.age","age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg"):
            self.assertIn(x,s)
        self.assertNotIn("workflow_dispatch",s);self.assertNotIn("pull_request",s)
        self.assertNotIn("simctl",s);self.assertNotIn("xcodebuild test",s)
        body=s.split("        run: |\n",1)[1].split("      - name: Transfer",1)[0]
        bash="\n".join(x[10:] for x in body.splitlines())+"\n"
        sp.run(["bash","-n"],input=bash,text=True,check=True)
        self.assertNotEqual(sp.run(cmd,cwd=self.root,capture_output=True).returncode,0)
    def test_source_checks_and_prepare_actual_30_paths(self):
        command=[sys.executable,"-I","-B",str(self.root/DIR/"compile.py")]
        sp.run([*command,"check","--ref",self.parent],cwd=self.root,check=True)
        sp.run([*command,"prepare","--ref",self.parent],cwd=self.root,check=True)
        try:
            m=json.loads((self.root/"ci/second-batch-compile-draft/manifest.json").read_text())
            self.assertEqual(len(m["final"]),30)
            import hashlib
            for path,want in m["final"].items():
                self.assertEqual(hashlib.sha256((self.root/path).read_bytes()).hexdigest(),want)
            self.assertNotEqual(sp.run([*command,"prepare","--ref",self.parent],cwd=self.root,capture_output=True).returncode,0)
            # Exercise the exact reused audit through the actual proxy wiring,
            # with synthetic XcodeGen outputs only; no host/UI/build executed.
            spec=importlib.util.spec_from_file_location("second_compile_test",self.root/DIR/"compile.py")
            mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
            prior_cwd=Path.cwd()
            try:
                os.chdir(self.root)
                second,m,g,first=mod.imports(self.root,self.parent)
            finally:os.chdir(prior_cwd)
            mod.toolchain=lambda *a:"synthetic-sdk"
            mod.fixture_run=lambda *a:None
            project=self.root/"DuoReader.xcodeproj";project.mkdir()
            (project/"project.pbxproj").write_text('INFOPLIST_FILE = "Config/Reader.plist";\nINFOPLIST_FILE = "Config/Share.plist";\n')
            import plistlib
            generated=[]
            for path,props in first.audit.EXPECTED.items():
                p=self.root/path;p.write_bytes(plistlib.dumps(props));generated.append(p)
            extra=self.root/"DuoReader/Unexpected.swift"
            def mock_first(rr,rf):
                # Before generation assertion needs source-only scope; actual
                # first compiler calls it before creating these two outputs.
                raw={p:p.read_bytes() for p in generated}
                for p in generated:p.unlink()
                self.assertEqual(len(first.gate.assert_prepared(rr,rf)),30)
                for p,b in raw.items():p.write_bytes(b)
                prior=first.audit.verify(rr,rf)
                self.assertEqual(first.audit.verify(rr,rf,prior),prior)
                extra.write_text("// unexpected")
                try:
                    with self.assertRaisesRegex(RuntimeError,"untracked product paths"):first.audit.verify(rr,rf,prior)
                finally:extra.unlink()
                generated[0].write_bytes(plistlib.dumps({**first.audit.EXPECTED["Config/Reader.plist"],"Injected":True}))
                try:
                    with self.assertRaisesRegex(RuntimeError,"unexpected generated plist semantics"):first.audit.verify(rr,rf,prior)
                finally:generated[0].write_bytes(raw[generated[0]])
            first.compiler=mock_first
            # Compiler wrapper calls verification before first.compiler.
            raw={p:p.read_bytes() for p in generated}
            for p in generated:p.unlink()
            # Generate staged outputs at the simulated point after pre-check.
            def mock_with_generated(rr,rf):
                for p,b in raw.items():p.write_bytes(b)
                mock_first(rr,rf)
            first.compiler=mock_with_generated
            mod.compiler(self.root,self.parent,second,m,g,first)
            for p in generated:p.unlink()
            shutil.rmtree(project)
        finally:
            git(self.root,"reset","--hard",self.parent);git(self.root,"clean","-fd","--","DuoReader","DuoReaderUITests")
if __name__=="__main__":unittest.main()
