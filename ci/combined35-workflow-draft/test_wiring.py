"""Actual shallow combined35 preflight, no native tools or external action."""
import subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE="309772d881636411de67cb51c08b1f59875b6793"
NEW=".github/workflows/duo-combined35-e02-a06-a07-d04-a03-compile.yml"
def git(root,*a):return sp.check_output(["git","-C",str(root),*a],timeout=90)
class Tests(unittest.TestCase):
    def test_actual_depth256_114_pins_and_wrong_depth_scope_path(self):
        with tempfile.TemporaryDirectory(prefix="combined35-workflow-proof-") as t:
            t=Path(t);origin=t/"origin";out=t/"out"
            sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(origin)],check=True)
            git(origin,"checkout","-q","--detach",BASE)
            cmd=[sys.executable,"-I","-B",str(HERE/"build_wiring.py"),"--parent",BASE]
            sp.run([*cmd,"--out",str(out)],cwd=origin,check=True)
            raw=(out/NEW).read_bytes();text=raw.decode()
            self.assertEqual(len([p for p in out.rglob("*") if p.is_file()]),1)
            for x in ("github.event.before == '"+BASE+"'","runs-on: xcode-27","group: duo-d09-root-273","--depth=256","THIRD_F04_SOURCE_ONLY PASS","COMBINED35_D04_EXACT_EXTRACT_ONLY PASS","COMBINED35_SOURCE_ONLY_OK","COMBINED35_NEW_FIXTURES_AND_STRICT_COMPILE_ONLY OK","^COMBINED_HOST_FIXTURE (E02-annotation|A06-appearance|A07-progress|D04-removal-focus|A03-rtl-offset) (PASS|FAIL)$","^COMBINED_STRICT_APP (PASS|FAIL)$","PRIOR_FINAL_SECOND_BATCH_RUN 51983551374 ALL10_AND_STRICT_APP_PASS","diagnostics.age"):
                self.assertIn(x,text)
            self.assertNotIn("D07_STAGE_IDENTITY",text)
            old=git(origin,"show","f3452710e0748055f2738935a79a9ad3752800af:.github/workflows/duo-second-batch-final-d07-e06-rebind.yml")
            begin=b"          cat > ../inputs <<'END'\n";end=b"          END\n          printf"
            a=raw.split(begin,1)[1].split(end,1)[0];b=old.split(begin,1)[1].split(end,1)[0]
            self.assertEqual(len(a.splitlines()),114);self.assertTrue(set(b.splitlines())<=set(a.splitlines()))
            self.assertNotEqual(sp.run([*cmd,"--out",str(origin/"bad-out")],cwd=origin,capture_output=True).returncode,0)
            self.assertNotEqual(sp.run([*cmd,"--out",str(out)],cwd=origin,capture_output=True).returncode,0)
            shell=text.split("        run: |\n",1)[1].split("      - name: Transfer",1)[0]
            shell="\n".join(x[10:] for x in shell.splitlines())+"\n";sp.run(["bash","-n"],input=shell,text=True,check=True)
            pre="set -euo pipefail\nexec 3>&1\nGITHUB_SHA=$(git rev-parse HEAD)\n"+shell[shell.index("base="):shell.index("phase=ENCRYPTOR")]
            def commit(extra):
                git(origin,"reset","--hard",BASE);p=origin/NEW;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);git(origin,"add",NEW)
                if extra:
                    (origin/"COMBINED_SCOPE_TEST.txt").write_text("unapproved extra")
                    git(origin,"add","COMBINED_SCOPE_TEST.txt")
                git(origin,"-c","user.name=test","-c","user.email=test@example.invalid","commit","-qm","Compile combined 35 paths with corrected A03 RTL and five new host fixtures [duo-combined35-e02-a06-a07-d04-a03-compile]")
                return git(origin,"rev-parse","HEAD").decode().strip()
            activation=commit(False)
            def checkout(label,ref,depth):
                folder=t/label;folder.mkdir();root=folder/"repo";root.mkdir()
                git(root,"init","-q");git(root,"-c","credential.helper=","fetch","-q","--no-tags",f"--depth={depth}",origin.as_uri(),ref)
                git(root,"checkout","-q","--detach","FETCH_HEAD");self.assertEqual(git(root,"rev-parse","HEAD").decode().strip(),ref);return root
            valid=checkout("valid",activation,256)
            result=sp.run(["bash","-c",pre],cwd=valid,stdout=sp.PIPE,stderr=sp.STDOUT,check=True,timeout=180)
            for marker in (b"THIRD_F04_SOURCE_ONLY PASS",b"COMBINED35_D04_EXACT_EXTRACT_ONLY PASS",b"COMBINED35_SOURCE_ONLY_OK"):self.assertIn(marker,result.stdout)
            print("ACTUAL_LOCAL_DEPTH256_PREFLIGHT_OK 114 pins F04 source D04 extract 35 prepared paths")
            small=checkout("small",activation,128);self.assertNotEqual(sp.run(["bash","-c",pre],cwd=small,capture_output=True,timeout=120).returncode,0)
            wrong=checkout("wrong",commit(True),256);self.assertNotEqual(sp.run(["bash","-c",pre],cwd=wrong,capture_output=True,timeout=120).returncode,0)
if __name__=="__main__":unittest.main()
