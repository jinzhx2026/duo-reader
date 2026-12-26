"""Exercise actual generated pre-toolchain shell in a synthetic shallow activation."""
import argparse
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import yaml
import build_wiring as w

def command(*args,cwd=None,input=None):
    return sp.check_output(args,cwd=cwd,input=input).decode()
def commit(repo,msg,*paths):
    command("git","add",*paths,cwd=repo)
    command("git","-c","user.name=Offline capability test","-c","user.email=offline@example.invalid",
            "commit","--no-verify","-m",msg,cwd=repo)
def rejects(shell,repo):
    return sp.run(["bash","-s"],cwd=repo,input=shell.encode(),stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode!=0
def shallow(source,dest,ref,depth):
    dest.mkdir()
    command("git","init","-q",cwd=dest)
    command("git","-c","protocol.file.allow=always","fetch","-q","--no-tags",f"--depth={depth}",source.resolve().as_uri(),ref,cwd=dest)
    command("git","checkout","-q","--detach","FETCH_HEAD",cwd=dest)
    assert command("git","rev-parse","HEAD",cwd=dest).strip()==ref
    assert command("git","rev-parse","--is-shallow-repository",cwd=dest).strip()=="true"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent",required=True);p.add_argument("--wired",type=Path,required=True)
    a=p.parse_args()
    source=Path.cwd()
    depth,distances=w.ancestor_plan(a.parent)
    assert w.fetch_depth([127])==128 and w.fetch_depth([128])==256 and w.fetch_depth([255])==256
    for values in ([],[256],[0],[True]):
        try:w.fetch_depth(values)
        except RuntimeError:pass
        else:raise AssertionError("bad depth accepted")
    with tempfile.TemporaryDirectory(prefix="duo-stage0-wiring-test-") as td:
        root=Path(td);repo=root/"repo"
        command("git","clone","--shared","--no-checkout",str(source),str(repo))
        command("git","checkout","--detach",a.parent,cwd=repo)
        shutil.copyfile(a.wired/w.WORKFLOW,repo/w.WORKFLOW)
        commit(repo,w.MESSAGE,w.WORKFLOW)
        activation=command("git","rev-parse","HEAD",cwd=repo).strip()
        y=yaml.safe_load((repo/w.WORKFLOW).read_text())
        assert y["on"]["push"]=={"branches":["codex/shelf-atlas-273"],"paths":[w.WORKFLOW]}
        assert y["permissions"]=={} and y["concurrency"]=={"group":"duo-d09-root-273","cancel-in-progress":False}
        job=y["jobs"]["verify"]
        assert job["runs-on"]=="xcode-27" and job["timeout-minutes"]==18
        assert all(s in job["if"] for s in (a.parent,w.MESSAGE,"github.event.repository.private == false",
            "github.run_attempt == '1'","github.repository == 'jinzhx2026/duo-reader'"))
        steps=job["steps"];assert len(steps)==3
        script=steps[0]["run"]
        assert steps[0]["env"]=={"RECIPIENT":w.RECIPIENT}
        assert script.count(a.parent)==2 and script.count("--depth=")==1 and f"--depth={depth}" in script
        assert script.index("phase=ENCRYPTOR")<script.index("phase=CAPABILITY_STAGE0")<script.index("phase=SEAL")
        assert "ci/d09/seal.py fail " in script and script.count("age --encrypt")==1
        assert "recordVideo" not in script and "xcodebuild" not in script and "xcodegen" not in script
        assert "exec >/dev/null 2>&1" in script and "python3 -I -B "+w.HOST+"/host.py 3>&-" in script
        assert steps[1]["uses"]=="actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9"
        assert steps[1]["with"]=={"name":w.ARTIFACT,"path":"${{ runner.temp }}/d09-transfer/object.age",
                                 "retention-days":1,"compression-level":0,"if-no-files-found":"error"}
        assert steps[2]["run"]=="exit 1"
        command("bash","-n",cwd=repo,input=script.encode())
        gate=script[script.index("base="):script.index("export DEVELOPER_DIR=")]
        shell="set -euo pipefail\nGITHUB_SHA=$(git rev-parse HEAD)\nexec 3>&1\n"+gate
        s=root/"shallow";shallow(repo,s,activation,depth)
        output=command("bash","-s",cwd=s,input=shell.encode())
        assert "STAGE0_SYNTHETIC_GATES_OK" in output
        for name in w.REVIEWED:assert name+": OK" in output
        assert not command("git","status","--short","--untracked-files=all",cwd=s)
        if max(distances.values())>=64:
            bad=root/"depth64";shallow(repo,bad,activation,64)
            assert rejects(shell,bad),"shallow depth 64 accepted"
        baseline,n=next(iter(distances.items()))
        assert rejects(shell.replace(f"HEAD~{n})",f"HEAD~{n+1})",1),s),"wrong distance accepted"
        # Alter a tracked support working-tree file after checkout: exact hash must fail.
        f=s/w.PROBE/"probe.py";f.write_bytes(f.read_bytes()+b"\n# drift\n")
        assert rejects(shell,s),"reviewed support drift accepted"
        command("git","checkout","--",str(f.relative_to(s)),cwd=s)
        # Amended activation that changes second path must fail the workflow-only diff.
        command("git","checkout","--detach",a.parent,cwd=repo)
        f=repo/"HANDOFF.md"
        if not f.exists():f=repo/"stage0-foreign.txt"
        f.write_text("synthetic foreign scope\n")
        shutil.copyfile(a.wired/w.WORKFLOW,repo/w.WORKFLOW)
        commit(repo,w.MESSAGE,w.WORKFLOW,str(f.relative_to(repo)))
        assert rejects(shell,repo),"second path accepted"
        print("PASS actual shallow pre-toolchain depth",depth,"ancestor guards, exact support, single scope, shared pool, stage0 tests")
if __name__=="__main__":main()
