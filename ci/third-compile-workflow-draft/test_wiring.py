"""Actual local shallow third pre-toolchain/scope and path checks; no native."""
import hashlib,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
SOURCE=Path(sys.argv.pop(1)).resolve() if len(sys.argv)>1 and not sys.argv[1].startswith("-") else Path("/tmp/third-batch-compile-draft")
BASE="2282afc772a103686954acb87d4cbf9ed4d37fc6"
NEW=".github/workflows/duo-third-batch-e02-a06-f04-compile.yml"
DIR="ci/third-batch-compile-draft"
def git(root,*args):return sp.check_output(["git","-C",str(root),*args],timeout=90)
class Tests(unittest.TestCase):
    def test_exact_98_pins_depth256_and_reject_wrong_scope_depth_path(self):
        with tempfile.TemporaryDirectory(prefix="third-workflow-proof-") as t:
            t=Path(t);origin=t/"origin";out=t/"out"
            sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(origin)],check=True)
            git(origin,"checkout","-q","--detach",BASE)
            dest=origin/DIR
            for n in ("manifest.json","check.py","run.py"):
                self.assertEqual((dest/n).read_bytes(),(SOURCE/n).read_bytes())
            parent=git(origin,"rev-parse","HEAD").decode().strip()
            cmd=[sys.executable,"-I","-B",str(HERE/"build_wiring.py"),"--parent",parent]
            sp.run([*cmd,"--out",str(out)],cwd=origin,check=True)
            raw=(out/NEW).read_bytes();text=raw.decode()
            self.assertEqual(len([p for p in out.rglob("*") if p.is_file()]),1)
            for x in ("github.event.before == '"+parent+"'","runs-on: xcode-27","group: duo-d09-root-273","--depth=256","THIRD_F04_SOURCE_ONLY PASS","THIRD_SOURCE_ONLY_34_PATHS OK","THIRD_BATCH_NEW_FIXTURES_AND_STRICT_COMPILE_ONLY OK","^THIRD_HOST_FIXTURE (E02-annotation|A06-appearance) (PASS|FAIL)$","^THIRD_STRICT_APP (PASS|FAIL)$","PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS","diagnostics.age"):
                self.assertIn(x,text)
            self.assertNotIn("D07_STAGE_IDENTITY",text)
            old=git(origin,"show","f3452710e0748055f2738935a79a9ad3752800af:.github/workflows/duo-second-batch-final-d07-e06-rebind.yml")
            begin=b"          cat > ../inputs <<'END'\n";end=b"          END\n          printf"
            a=raw.split(begin,1)[1].split(end,1)[0];b=old.split(begin,1)[1].split(end,1)[0]
            self.assertEqual(len(a.splitlines()),98);self.assertTrue(set(b.splitlines())<=set(a.splitlines()))
            self.assertNotEqual(sp.run([*cmd,"--out",str(origin/"bad-out")],cwd=origin,capture_output=True).returncode,0)
            self.assertNotEqual(sp.run([*cmd,"--out",str(out)],cwd=origin,capture_output=True).returncode,0)
            shell=text.split("        run: |\n",1)[1].split("      - name: Transfer",1)[0]
            shell="\n".join(x[10:] for x in shell.splitlines())+"\n"
            sp.run(["bash","-n"],input=shell,text=True,check=True)
            pre="set -euo pipefail\nexec 3>&1\nGITHUB_SHA=$(git rev-parse HEAD)\n"+shell[shell.index("base="):shell.index("phase=ENCRYPTOR")]
            def commit(extra):
                git(origin,"reset","--hard",parent)
                p=origin/NEW;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);git(origin,"add",NEW)
                if extra:
                    (origin/"THIRD_SCOPE_TEST.txt").write_text("unapproved extra")
                    git(origin,"add","THIRD_SCOPE_TEST.txt")
                git(origin,"-c","user.name=test","-c","user.email=test@example.invalid","commit","-qm","Compile third batch E02 A06 F04 with two new host fixtures and strict audit [duo-third-batch-e02-a06-f04-compile]")
                return git(origin,"rev-parse","HEAD").decode().strip()
            activation=commit(False)
            def checkout(label,ref,depth):
                folder=t/label;folder.mkdir();root=folder/"repo";root.mkdir()
                git(root,"init","-q");git(root,"-c","credential.helper=","fetch","-q","--no-tags",f"--depth={depth}",origin.as_uri(),ref)
                git(root,"checkout","-q","--detach","FETCH_HEAD");self.assertEqual(git(root,"rev-parse","HEAD").decode().strip(),ref)
                return root
            valid=checkout("valid",activation,256)
            p=sp.run(["bash","-c",pre],cwd=valid,stdout=sp.PIPE,stderr=sp.STDOUT,check=True,timeout=180)
            self.assertIn(b"THIRD_F04_SOURCE_ONLY PASS",p.stdout);self.assertIn(b"THIRD_SOURCE_ONLY_34_PATHS OK",p.stdout)
            print("ACTUAL_LOCAL_DEPTH256_PREFLIGHT_OK 98 pins F04 4 source regressions 34 prepared paths")
            small=checkout("small",activation,128);self.assertNotEqual(sp.run(["bash","-c",pre],cwd=small,capture_output=True,timeout=120).returncode,0)
            wrong=checkout("wrong",commit(True),256);self.assertNotEqual(sp.run(["bash","-c",pre],cwd=wrong,capture_output=True,timeout=120).returncode,0)
if __name__=="__main__":unittest.main()
