"""Exact local shallow allocation preflight; no native/network/activation."""
import hashlib, subprocess as sp, sys, tempfile, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=Path(sys.argv.pop(1)).resolve()
BASE="0e410406aa3b8551312cddfd6262a6a0a6ec976f"
NEW=".github/workflows/duo-second-batch-final-d07-e06-rebind.yml"
def git(root,*args):return sp.check_output(["git","-C",str(root),*args],timeout=90)
class Tests(unittest.TestCase):
    def test_exact_84_pins_depth256_wrong_scope_and_depth(self):
        with tempfile.TemporaryDirectory(prefix="final-rebind-proof-") as t:
            t=Path(t);root=t/"origin";out=t/"out"
            sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(root)],check=True)
            git(root,"checkout","-q","--detach",BASE)
            sp.run([sys.executable,"-I","-B",str(HERE/"build_wiring.py"),"--parent",BASE,"--out",str(out)],cwd=root,check=True)
            generated=out/NEW;raw=generated.read_bytes();old=git(root,"show","b8d13731ef26871b412385d8c021d0c816edcc21:.github/workflows/duo-second-batch-final-d07-e06-aggregate.yml")
            begin=b"          cat > ../inputs <<'END'\n";end=b"          END\n          printf"
            a=raw.split(begin,1)[1].split(end,1)[0];b=old.split(begin,1)[1].split(end,1)[0]
            self.assertEqual(a,b);self.assertEqual(len(a.splitlines()),84)
            script=raw.decode().split("        run: |\n",1)[1].split("      - name: Transfer",1)[0]
            shell="\n".join(line[10:] for line in script.splitlines())+"\n"
            sp.run(["bash","-n"],input=shell,text=True,check=True)
            pre="set -euo pipefail\nexec 3>&1\nGITHUB_SHA=$(git rev-parse HEAD)\n"+shell[shell.index("base="):shell.index("phase=ENCRYPTOR")]
            def commit(extra):
                git(root,"reset","--hard",BASE)
                target=root/NEW;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
                git(root,"add",NEW)
                if extra:
                    (root/"REBINDSCOPE_TEST.txt").write_text("unapproved synthetic extra")
                    git(root,"add","REBINDSCOPE_TEST.txt")
                git(root,"-c","user.name=test","-c","user.email=test@example.invalid","commit","-qm","Rebind final second batch in new allocation window [duo-second-batch-final-d07-e06-rebind]")
                return git(root,"rev-parse","HEAD").decode().strip()
            activation=commit(False)
            def checkout(label,ref,depth):
                folder=t/label;folder.mkdir();repo=folder/"repo";repo.mkdir()
                git(repo,"init","-q")
                git(repo,"-c","credential.helper=","fetch","-q","--no-tags",f"--depth={depth}",root.as_uri(),ref)
                git(repo,"checkout","-q","--detach","FETCH_HEAD")
                self.assertEqual(git(repo,"rev-parse","HEAD").decode().strip(),ref)
                return repo
            ok=checkout("ok",activation,256)
            sp.run(["bash","-c",pre],cwd=ok,check=True,timeout=120)
            small=checkout("small",activation,128)
            self.assertNotEqual(sp.run(["bash","-c",pre],cwd=small,capture_output=True,timeout=120).returncode,0)
            bad=checkout("wrong-scope",commit(True),256)
            self.assertNotEqual(sp.run(["bash","-c",pre],cwd=bad,capture_output=True,timeout=120).returncode,0)
if __name__=="__main__":unittest.main()
