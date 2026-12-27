"""Read-only generator checks and synthetic Bash early failure boundaries."""
import hashlib,importlib.util,os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("group39_v3",HERE/"generate.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def shell(text):
    body=text.split("        run: |\n",1)[1].split("      - name: Transfer",1)[0]
    return "\n".join(x[10:] if x.startswith("          ") else x for x in body.splitlines())+"\n"
def git(root,*args):return sp.check_output(["git","--no-replace-objects","-C",str(root),*args],timeout=90,umask=0o022)
class Tests(unittest.TestCase):
    def test_render_scope_and_actual_gates(self):
        with tempfile.TemporaryDirectory() as t:
            clone=Path(t)/"repo";git(REPO,"clone","-q","--shared","--no-checkout",str(REPO),str(clone));git(clone,"checkout","-q","--detach",PARENT)
            saved=Path.cwd()
            try:
                os.chdir(clone)
                text,pins,values=m.render(PARENT)
                self.assertEqual(len(pins),171);self.assertLessEqual(max(values.values())+2,512)
                self.assertIn("export TMPDIR=\"$temp\"",text)
                self.assertIn("temp=$(cd \"$temp\" && pwd -P)",text)
                self.assertLess(text.index("stage ENCRYPTOR"),text.index("stage FETCH"))
                for a,b in zip(("FETCH","ANCESTRY","PINS","PACKAGE_TREES","GROUP_REGRESSIONS","CLOSURE_REGRESSIONS","SOURCE_CHECK"),("ANCESTRY","PINS","PACKAGE_TREES","GROUP_REGRESSIONS","CLOSURE_REGRESSIONS","SOURCE_CHECK","PREPARE")):
                    self.assertLess(text.index("stage "+a),text.index("stage "+b))
                self.assertIn("PY_EARLY",text)
                self.assertEqual(text.count("group39-b compile --ref"),1)
                old=git(clone,"show",m.BASE+":"+m.OLD).decode()
                old_compile=old.split("          phase=FIXTURES_AND_COMPILE\n",1)[1].replace("combined39-b-host-closure-v2-","combined39-b-host-closure-v3-").replace("COMBINED39_D01_E01_E04_E05_HOST_CLOSURE_V2_STRICT_COMPILE_OK",m.OUTER)
                self.assertEqual(text.split("          phase=FIXTURES_AND_COMPILE\n",1)[1],old_compile)
                sp.run(["bash","-n"],input=shell(text).encode(),check=True)
                out=clone/m.NEW;out.parent.mkdir(parents=True,exist_ok=True);out.write_text(text);out.chmod(0o644)
                git(clone,"add",m.NEW);git(clone,"-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm",m.MESSAGE)
                head=git(clone,"rev-parse","HEAD").decode().strip();m.verify(PARENT,head)
                git(clone,"commit","--amend","-qm","wrong trigger")
                with self.assertRaises(RuntimeError):m.verify(PARENT,git(clone,"rev-parse","HEAD").decode().strip())
            finally:os.chdir(saved)
    def test_early_failure_shell(self):
        # Real source handler except no network/download: simulated age consumes
        # synthetic plaintext, verifies structure privately, emits a digest blob.
        # This is not a real age encryption test.
        boot=(HERE/"bootstrap.txt").read_text()
        prefix=boot.split("          encryptor_ready=0\n",1)[0]
        script="\n".join(x[10:] for x in prefix.splitlines())+"\n"
        fake='''#!/usr/bin/env python3
import hashlib,json,sys
from pathlib import Path
raw=sys.stdin.buffer.read();data=json.loads(raw.splitlines()[0])
assert data["schema"]=="COMBINED39-B-V3-EARLY-1" and data["status"]=="fail"
assert data["phase"]==sys.argv[sys.argv.index("--recipient")+1]
assert data["exit"]==1 and b"synthetic-private-line" in raw
assert b"FILE closure-regressions.log MISSING" in raw and b"FILE input-journal" in raw
Path(sys.argv[sys.argv.index("-o")+1]).write_bytes(hashlib.sha256(raw).digest())
'''
        for phase,mode in (("FETCH","ok"),("GROUP_REGRESSIONS","ok"),("PREPARE","ok"),("SOURCE_CHECK","bad-age"),("PINS","not-ready")):
            with self.subTest(phase=phase,mode=mode),tempfile.TemporaryDirectory() as t:
                root=Path(t);real=root/"physical";real.mkdir();alias=root/"alias";alias.symlink_to(real,target_is_directory=True)
                fakefile=root/"fake";fakefile.write_text(fake if mode!="bad-age" else "#!/bin/sh\nexit 9\n");fakefile.chmod(0o700)
                addition='''encryptor_ready=1
mkdir "$temp/age"
cp "$FAKE" "$temp/age/age"
chmod 700 "$temp/age/age"
trap 'early_fail "$?" "$LINENO"' ERR
stage "$RECIPIENT"
printf '%s\n' synthetic-private-line
test "$(python3 -c 'import tempfile, pathlib; print(pathlib.Path(tempfile.gettempdir()).resolve())')" = "$TMPDIR"
'''
                if mode=="not-ready":addition+="encryptor_ready=0\n"
                addition+="false\nprintf 'must-not-continue\\n' >&3\n"
                env={**os.environ,"RUNNER_TEMP":str(alias),"FAKE":str(fakefile),"RECIPIENT":phase,"GITHUB_SHA":"a"*40,"GITHUB_RUN_ID":"123"}
                result=sp.run(["bash"],input=("set -euo pipefail\numask 077\nexec 3>&1\nexec >/dev/null 2>&1\n"+script+addition).encode(),stdout=sp.PIPE,stderr=sp.PIPE,env=env,timeout=20)
                self.assertNotIn(b"synthetic-private-line",result.stdout+result.stderr)
                self.assertNotIn(b"must-not-continue",result.stdout);self.assertIn((phase+" FAIL").encode(),result.stdout)
                transfer=real/"combined39-b-host-closure-v3-transfer";fail=real/"combined39-b-host-closure-v3-failed"
                if mode=="ok":
                    self.assertEqual(result.returncode,0);self.assertTrue(fail.is_file());self.assertEqual([x.name for x in transfer.iterdir()],["diagnostics.age"])
                    self.assertIn(b"ENCRYPTED_COMPILE_DIAGNOSTICS",result.stdout)
                    self.assertNotEqual(sp.run(["bash","-c",'test ! -e "$RUNNER_TEMP/combined39-b-host-closure-v3-failed"'],env=env).returncode,0)
                else:
                    self.assertEqual(result.returncode,1);self.assertFalse(fail.exists());self.assertFalse((transfer/"diagnostics.age").exists())
                self.assertFalse(any(p.name.startswith("modules.") for p in real.iterdir()))
if __name__=="__main__":
    REPO=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);unittest.main()
