"""Offline actual shallow exact workflow gate and adversarial scope tests."""
import argparse,subprocess as sp,tempfile,shutil,re
from pathlib import Path
import yaml
import build_wiring as b
def git(repo,*a):return sp.check_output(["git","-C",str(repo),*a],stderr=sp.DEVNULL).decode().strip()
def commit(repo,*paths):
    git(repo,"add",*paths)
    git(repo,"-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","--no-verify","-m",b.MESSAGE)
    return git(repo,"rev-parse","HEAD")
def run(repo,body,ok=True):
    p=sp.run(["bash","-s"],cwd=repo,input=body.encode(),stdout=sp.PIPE,stderr=sp.PIPE)
    if (p.returncode==0)!=ok:raise AssertionError(p.stderr.decode()[-4000:])
    return p.stdout.decode()
def main():
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--wired",required=True,type=Path)
    a=p.parse_args();parent=a.parent
    src=Path.cwd();wf=yaml.safe_load((a.wired/b.NEW).read_text());job=wf["jobs"]["verify"]
    assert wf["on"]["push"]["paths"]==[b.NEW] and "github.run_attempt == '1'" in job["if"] and b.MESSAGE in job["if"]
    script=job["steps"][0]["run"]
    old=yaml.safe_load(b.blob(parent,b.OLD));orig=old["jobs"]["verify"]["steps"][0]["run"]
    assert script.split("phase=TOOLCHAIN",1)[1].split("phase=NATIVE",1)[0]==orig.split("phase=TOOLCHAIN",1)[1].split("phase=NATIVE",1)[0]
    assert script.split("phase=SEAL",1)[1].split("      - name: Transfer",1)[0]==orig.split("phase=SEAL",1)[1].split("      - name: Transfer",1)[0] or script.split("phase=SEAL",1)[1]==orig.split("phase=SEAL",1)[1]
    assert "bash ci/docx-anchor-native-draft/run.sh" in script and "ci/d09_original_gate.py --case" not in script
    depth=int(re.search(r"--depth=(\d+)",script)[1])
    block=script.split("# BEGIN PINNED BASELINE ANCESTRY\n",1)[1].split("# END PINNED BASELINE ANCESTRY",1)[0]
    inputs=script.split("cat > ../inputs <<'END'\n",1)[1].split("printf 'DOCX_ANCHOR_LONG_REGRESSIONS OK",1)[0]
    body="set -euo pipefail\nexec 3>&1\nbase="+parent+"\n"+block+"cat > ../inputs <<'END'\n"+inputs
    with tempfile.TemporaryDirectory() as t:
        root=Path(t);local=root/"local"
        sp.run(["git","clone","--shared","--no-checkout",str(src),str(local)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        git(local,"checkout","--detach",parent);shutil.copyfile(a.wired/b.NEW,local/b.NEW)
        ref=commit(local,b.NEW)
        assert git(local,"diff","--name-only",parent,ref)==b.NEW
        for d,ok in ((depth,True),(64,False)):
            dest=root/("depth"+str(d));dest.mkdir();git(dest,"init","-q")
            git(dest,"-c","protocol.file.allow=always","fetch","-q","--no-tags",f"--depth={d}",local.as_uri(),ref)
            git(dest,"checkout","--detach","FETCH_HEAD")
            if ok:
                output=run(dest,body)
                assert b.DIR+"/support.py: OK" in output
                git(dest,"status","--short")
            else:run(dest,"set -euo pipefail\n"+block,False)
        git(local,"reset","--hard",parent);shutil.copyfile(a.wired/b.NEW,local/b.NEW)
        with (local/b.OLD).open("ab") as f:f.write(b"\n# mixed fixture\n")
        commit(local,b.NEW,b.OLD);run(local,body,False)
    print("PASS real bounded shallow pretoolchain gate, insufficient history and mixed old workflow rejected")
if __name__=="__main__":main()
