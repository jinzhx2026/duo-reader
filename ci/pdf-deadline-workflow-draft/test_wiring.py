"""Offline exact workflow/real local shallow admission checks; no provider action."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile
import yaml
import build_wiring as w

def cmd(*args,cwd=None,input=None):return sp.check_output(args,cwd=cwd,input=input).decode()
def fail(*args,cwd=None,input=None):
    r=sp.run(args,cwd=cwd,input=input,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    assert r.returncode!=0,args

def commit(repo,message,*paths):
    cmd("git","add",*paths,cwd=repo)
    cmd("git","-c","user.name=Offline deadline","-c","user.email=offline@example.invalid","commit","--no-verify","-m",message,cwd=repo)
    return cmd("git","rev-parse","HEAD",cwd=repo).strip()

def shallow(source,dest,ref,depth):
    dest.mkdir()
    cmd("git","init","-q",cwd=dest)
    cmd("git","-c","protocol.file.allow=always","fetch","-q","--no-tags",f"--depth={depth}",source.as_uri(),ref,cwd=dest)
    cmd("git","checkout","-q","--detach","FETCH_HEAD",cwd=dest)
    assert cmd("git","rev-parse","--is-shallow-repository",cwd=dest).strip()=="true"

def event_match(guard,paths,*,parent,message,changed,attempt=1,private=False,cancelled=False,
                success=True,repo="jinzhx2026/duo-reader",ref="refs/heads/codex/shelf-atlas-273"):
    values={"github.repository":repr(repo),"github.event.repository.private":str(private).lower(),
        "github.ref":repr(ref),"github.run_attempt":repr(str(attempt)),"github.event.before":repr(parent),
        "github.event.head_commit.message":repr(message)}
    terms=[t.strip() for t in guard.split("&&")]
    assert terms[:2]==["success()","!cancelled()"] and len(terms)==8
    return success and not cancelled and all(values[k]==v for k,v in (x.split(" == ",1) for x in terms[2:])) and bool(set(paths)&set(changed))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent",required=True);p.add_argument("--wired",type=Path,required=True);p.add_argument("--age",type=Path)
    a=p.parse_args();parent=a.parent;source=Path.cwd();generator=Path(__file__).resolve().with_name("build_wiring.py")
    old=w.regular(parent,w.OLD).decode();raw=(a.wired/w.NEW).read_text()
    y=yaml.safe_load(raw);prior=yaml.safe_load(old);job=y["jobs"]["verify"];oldjob=prior["jobs"]["verify"]
    script=job["steps"][0]["run"]
    paths=y["on"]["push"]["paths"];guard=job["if"]
    assert y["permissions"]==prior["permissions"]=={}
    assert y["concurrency"]==prior["concurrency"]=={"group":"duo-d09-root-273","cancel-in-progress":False}
    assert job["runs-on"]==oldjob["runs-on"]=="xcode-27" and job["timeout-minutes"]==180
    assert job["steps"][0]["env"]==oldjob["steps"][0]["env"]
    assert paths==[w.NEW]
    valid=dict(parent=parent,message=w.MESSAGE,changed=[w.NEW])
    assert event_match(guard,paths,**valid)
    for bad in (dict(attempt=2),dict(attempt=3),dict(changed=[w.OLD]),dict(message=w.OLD_MESSAGE),
                dict(parent=w.OLD_PARENT),dict(private=True),dict(cancelled=True),dict(success=False),
                dict(repo="other/repo"),dict(ref="refs/heads/main")):
        assert not event_match(guard,paths,**dict(valid,**bad))
    assert w.pins(raw)==dict(w.pins(old),**w.ADDED) and len(w.pins(raw))==98
    depth=w.choose_depth(w.ancestry(parent))
    assert re.findall(r"--depth=(\d+)",script)==[str(depth)]
    assert script.index("setup_start=")<script.index("phase=INPUTS")
    assert script.count("coordinator.py run-disposable")==1 and script.count("evidence.py 3>&-")==1
    assert "ci/d09_original_gate.py --case" not in script
    assert script.count("outer.py init --setup")==script.count("outer.py seal --result")==1
    assert "root_ready.py run-disposable" not in script
    for path in w.TREES:assert f"git rev-parse HEAD:{path}" in script
    assert "test_late_outer_independent.py "+w.OUTER in script
    assert all(t in script for t in w.COORD_TESTS+w.OUTER_TESTS+w.AGE_TESTS)
    g,u,f=job["steps"][1:]
    assert g["id"]=="transfer_admit" and g["timeout-minutes"]==1 and "!cancelled()" in g["if"]
    assert u["id"]=="transfer_ciphertext" and u["timeout-minutes"]==3
    assert all(x in u["if"] for x in ("success()","!cancelled()","transfer_admit.outcome == 'success'","outputs.allowed == 'true'"))
    assert u["uses"]==oldjob["steps"][1]["uses"]
    oldwith=dict(oldjob["steps"][1]["with"],name=w.ARTIFACT)
    assert u["with"]==oldwith and f["if"]=="${{ !cancelled() }}"
    assert "outer.py\" finalize" in f["run"] and "test ! -e" in f["run"]
    assert f["env"]=={"TRANSFER_OUTCOME":"${{ steps.transfer_ciphertext.outcome }}",
       "TRANSFER_ARTIFACT_ID":"${{ steps.transfer_ciphertext.outputs['artifact-id'] }}",
       "TRANSFER_ARTIFACT_DIGEST":"${{ steps.transfer_ciphertext.outputs['artifact-digest'] }}"}
    for step in (job["steps"][0],g,f):sp.run(["bash","-n"],input=step["run"].encode(),check=True)
    # Entire generated shell prefix through candidate gate. Never run actual
    # toolchain/provider/native/transfer commands.
    body=script.split("base="+parent+"\n",1)[1].split("export DEVELOPER_DIR=",1)[0]
    gate=("set -euo pipefail\nbase="+parent+"\nGITHUB_SHA=$(git rev-parse HEAD)\nexec 3>&1\n"+body).encode()
    with tempfile.TemporaryDirectory(prefix="pdf-deadline-check-") as tmp:
        root=Path(tmp);repo=root/"repo"
        cmd("git","clone","--shared","--no-checkout",str(source),str(repo))
        cmd("git","checkout","--detach",parent,cwd=repo)
        for k,v in (("pack.threads","1"),("pack.windowMemory","16m"),("pack.deltaCacheSize","8m")):
            cmd("git","config",k,v,cwd=repo)
        shutil.copyfile(a.wired/w.NEW,repo/w.NEW)
        ref=commit(repo,w.MESSAGE,w.NEW)
        assert cmd("git","diff","--name-only",parent,ref,cwd=repo).splitlines()==[w.NEW]
        shallow(repo,root/"bounded",ref,depth)
        result=cmd("bash","-s",cwd=root/"bounded",input=gate)
        for path in w.ADDED:assert path+": OK" in result
        assert "PDF_DUAL_DEADLINE_REGRESSIONS OK" in result and "CANDIDATE OK" in result
        assert not cmd("git","status","--short","--untracked-files=all",cwd=root/"bounded")
        # Full YAML-only source fixtures locally, independently of Mac's
        # Python dependency set. All actual stdlib tests already ran above.
        cmd("python3","-I","-B",w.COORD+"/test_coordinator.py",
            "CoordinatorTests.test_workflow_fragment_no_seal_or_old_trigger_change","-v",cwd=root/"bounded")
        cmd("python3","-I","-B",w.OUTER+"/test_outer.py",
            "OuterTests.test_source_only_workflow_action_fence","-v",cwd=root/"bounded")
        # Execute the generated actual pinned-age fixture commands using
        # authorized local age if supplied, never download or read private key.
        if a.age:
            age=a.age.resolve();assert cmd(str(age),"--version").strip()=="v1.3.1"
            (root/"age").mkdir();shutil.copyfile(age,root/"age/age");(root/"age/age").chmod(0o700)
            fixtures=script.split('test "$(../age/age --version)" = v1.3.1\n',1)[1].split("phase=NATIVE",1)[0]
            cmd("bash","-s",cwd=root/"bounded",input=("set -euo pipefail\nexec 3>&1\n"+fixtures).encode())
            print("PASS: exact post-Darwin-pin age fixture commands using authorized local age v1.3.1 (2 real synthetic pipes)")
        else:
            print("NOT RUN: real local age fixtures (--age missing); native workflow requires pinned binary after download")
        # Actual bounded ancestor failure (old shallow128 when insufficient,
        # and depth 1). Exact generated prefix must fail before native.
        for n in (1,128):
            if n==128 and depth==128:continue
            shallow(repo,root/("short"+str(n)),ref,n)
            fail("bash","-s",cwd=root/("short"+str(n)),input=gate)
        target=root/"bounded"/(w.OUTER+"/outer.py")
        original=target.read_bytes();target.write_bytes(original+b"\n# tamper\n")
        fail("bash","-s",cwd=root/"bounded",input=gate);target.write_bytes(original)
        # Wrong trigger mixed historical edit on the same new activation commit.
        cmd("git","reset","--hard",parent,cwd=repo)
        shutil.copyfile(a.wired/w.NEW,repo/w.NEW)
        with (repo/w.OLD).open("ab") as out:out.write(b"\n# unexpected historical workflow modification\n")
        commit(repo,w.MESSAGE,w.NEW,w.OLD);fail("bash","-s",cwd=repo,input=gate)
        # Exact prior source and new tree drift, including independent test.
        for i,path in enumerate((w.OLD,w.OUTER+"/outer.py",w.OUTER+"/test_late_outer_independent.py",
                                 w.COORD+"/coordinator.py",w.ADMIT+"/admission.py",w.DEADLINE+"/deadline.py")):
            cmd("git","reset","--hard",parent,cwd=repo)
            with (repo/path).open("ab") as out:out.write(b"\n# offline drift\n")
            bad=commit(repo,"offline drift",path);where=root/("rejected"+str(i))
            fail("python3","-B",str(generator),"--parent",bad,"--out",str(where),cwd=repo)
            assert not where.exists()
    print("PASS: exact one new workflow, all 98 pins, formal/old/new tree scopes, actual shallow pretoolchain and independent tests, old/extra/tamper/cancel fences")
    print("PASS: body-only reviewed coordinator/outer fences, explicit 180m job, separate upload timeout and actual terminal finalizer; no hard-limit claim")

if __name__=="__main__":main()
