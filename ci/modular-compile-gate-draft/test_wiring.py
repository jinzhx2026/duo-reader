"""Actual local shallow compile-only workflow gate; never runs Mac compiler."""
import argparse,tempfile,subprocess as sp,shutil,re
from pathlib import Path
import yaml
import build_wiring as b
def git(root,*args):return sp.check_output(["git","-C",str(root),*args],stderr=sp.DEVNULL).decode().strip()
def run(root,body,ok=True):
    p=sp.run(["bash","-s"],cwd=root,input=body.encode(),stdout=sp.PIPE,stderr=sp.PIPE)
    if (p.returncode==0)!=ok:raise AssertionError(p.stderr.decode()[-4000:])
def commit(root,*paths):
    git(root,"add",*paths)
    git(root,"-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","--no-verify","-m",b.MESSAGE)
    return git(root,"rev-parse","HEAD")
def main():
    p=argparse.ArgumentParser();p.add_argument("--parent",required=True);p.add_argument("--wired",type=Path,required=True)
    a=p.parse_args();wf=yaml.safe_load((a.wired/b.NEW).read_text());job=wf["jobs"]["compile"]
    assert wf["on"]["push"]["paths"]==[b.NEW] and "github.run_attempt == '1'" in job["if"] and b.MESSAGE in job["if"]
    assert wf["concurrency"]["group"]=="duo-d09-root-273"
    script=job["steps"][0]["run"]
    assert "simctl" not in script and "test-without-building" not in script
    steps=job["steps"];assert len(steps)==3
    assert steps[1]["uses"].startswith("actions/upload-artifact@")
    assert steps[1]["with"]["path"].endswith("/module-compile-transfer/diagnostics.age")
    assert steps[1]["with"]["retention-days"]==1
    assert "module-compile-failed" in steps[2]["run"]
    assert "01120ea2cbf0463d4c6bd767f99f3271bbed1cdc8a9aa718a76ba1fe4f01998b" in script
    assert "../age/age --encrypt --recipient" in script and "compile.log 2>&1" in script
    assert "grep -E '^MODULE" in script and "cat ../compile.log" not in script
    sp.run(["bash","-n"],input=script.encode(),check=True)
    depth=int(re.search(r"--depth=(\d+)",script)[1]);assert depth in (128,256)
    block=script.split("# BEGIN PINNED BASELINE ANCESTRY\n",1)[1].split("# END PINNED BASELINE ANCESTRY",1)[0]
    inputs=script.split("cat > ../inputs <<'END'\n",1)[1].split("printf 'MODULE_SOURCE_REGRESSIONS OK",1)[0]
    body="set -euo pipefail\numask 077\nexec 3>&1\nbase="+a.parent+"\n"+block+"cat > ../inputs <<'END'\n"+inputs
    with tempfile.TemporaryDirectory() as t:
        root=Path(t);local=root/"local"
        sp.run(["git","clone","--shared","--no-checkout",str(Path.cwd()),str(local)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        git(local,"checkout","--detach",a.parent);shutil.copyfile(a.wired/b.NEW,local/b.NEW);ref=commit(local,b.NEW)
        assert git(local,"diff","--name-only",a.parent,ref)==b.NEW
        for d,ok in ((depth,True),(64,False)):
            dest=root/("depth"+str(d));dest.mkdir();git(dest,"init","-q")
            git(dest,"-c","protocol.file.allow=always","fetch","-q","--no-tags",f"--depth={d}",local.as_uri(),ref)
            git(dest,"checkout","--detach","FETCH_HEAD")
            if ok:
                run(dest,"export GITHUB_SHA="+ref+"\n"+body)
                run(dest,"set -euo pipefail\numask 077\npython3 -I -B "+b.DIR+"/gate.py prepare --ref "+ref+"\n")
                run(dest,"set -euo pipefail\npython3 -I -B "+b.DIR+"/gate.py verify --ref "+ref+"\n")
            else:run(dest,"set -euo pipefail\n"+block,False)
        git(local,"reset","--hard",a.parent);shutil.copyfile(a.wired/b.NEW,local/b.NEW)
        with (local/"README.md").open("ab") as f:f.write(b"\n# unrelated fixture\n")
        commit(local,b.NEW,"README.md");run(local,"export GITHUB_SHA="+git(local,"rev-parse","HEAD")+"\n"+body,False)
    print("PASS actual bounded shallow source/test/prepare gate, depth64 and mixed paths rejected, no native build")
if __name__=="__main__":main()
