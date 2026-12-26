"""Offline local Git fixtures for fresh activation; no GitHub or Mac invocation."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile
import yaml
import build_fresh as b

def check(*args,cwd=None,input=None):
    return sp.check_output(args,cwd=cwd,input=input).decode()

def fail(*args,cwd=None,input=None):
    p=sp.run(args,cwd=cwd,input=input,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    assert p.returncode!=0,args

def commit(repo,message,*paths):
    check("git","add",*paths,cwd=repo)
    check("git","-c","user.name=Offline fresh AX","-c","user.email=offline@example.invalid",
          "commit","--no-verify","-m",message,cwd=repo)
    return check("git","rev-parse","HEAD",cwd=repo).strip()

def shallow(source,dest,commit_id,depth,ancestry,ok):
    dest.mkdir()
    check("git","init","-q",cwd=dest)
    check("git","-c","protocol.file.allow=always","fetch","-q","--no-tags",
          f"--depth={depth}",source.as_uri(),commit_id,cwd=dest)
    check("git","checkout","-q","--detach","FETCH_HEAD",cwd=dest)
    shell=("set -euo pipefail\n"+ancestry).encode()
    if ok:
        check("bash","-s",cwd=dest,input=shell)
        check("python3","-B","ci/format-candidates/check_combined.py","--repo",".","--ref","HEAD","--integrated",cwd=dest)
    else:
        fail("bash","-s",cwd=dest,input=shell)

def input_rows(wf):
    block=wf.split("cat > ../inputs <<'END'\n",1)[1].split("\nEND\n",1)[0]
    result={}
    for row in block.splitlines():
        sha,path=row.split("  ")
        assert re.fullmatch(r"[a-f0-9]{64}",sha) and path not in result
        result[path]=sha
    return result

def event_match(guard,paths,*,attempt,parent,message,changed,repo="jinzhx2026/duo-reader",
                private=False,ref="refs/heads/codex/shelf-atlas-273"):
    # Model only the exact simple equality conjunction emitted and the
    # exact single workflow path. Not a GitHub event execution.
    values={"github.repository":repr(repo),"github.event.repository.private":str(private).lower(),
            "github.ref":repr(ref),"github.run_attempt":repr(str(attempt)),
            "github.event.before":repr(parent),"github.event.head_commit.message":repr(message)}
    terms=[t.strip() for t in guard.split("&&")]
    assert len(terms)==len(values)==6
    for term in terms:
        key,want=term.split(" == ",1)
        if values[key]!=want: return False
    return bool(set(paths)&set(changed))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent",required=True)
    p.add_argument("--wired",type=Path,required=True)
    a=p.parse_args()
    source=Path.cwd()
    generator=Path(__file__).resolve().with_name("build_fresh.py")
    parent=a.parent
    distances=b.ancestry(parent)
    depth=b.choose_depth(distances)
    for n,want in ((0,128),(126,128),(127,256),(254,256)):
        assert b.choose_depth({ref:n for ref in b.BASELINES})==want
    for n in (-1,255,True):
        try: b.choose_depth({ref:n for ref in b.BASELINES})
        except RuntimeError: pass
        else: raise AssertionError("invalid depth accepted")
    old=b.blob(parent,b.OLD).decode()
    wf=(a.wired/b.NEW).read_text()
    old_yaml=yaml.safe_load(old); new_yaml=yaml.safe_load(wf)
    job=new_yaml["jobs"]["verify"]; old_job=old_yaml["jobs"]["verify"]
    script=job["steps"][0]["run"]; old_script=old_job["steps"][0]["run"]
    assert script.split("phase=TOOLCHAIN",1)[1]==old_script.split("phase=TOOLCHAIN",1)[1]
    assert new_yaml["permissions"]==old_yaml["permissions"]=={}
    assert new_yaml["concurrency"]==old_yaml["concurrency"]
    assert job["runs-on"]==old_job["runs-on"] and job["timeout-minutes"]==old_job["timeout-minutes"]
    assert job["steps"][1:]==old_job["steps"][1:]
    assert job["steps"][0]["env"]==old_job["steps"][0]["env"]
    assert input_rows(script)==dict(b.historical_pins(old),**{b.OLD:b.OLD_SHA})
    assert re.findall(r"--depth=(\d+)",script)==[str(depth)]
    assert script.index("# BEGIN PINNED BASELINE ANCESTRY")<script.index("phase=TOOLCHAIN")
    paths=new_yaml["on"]["push"]["paths"]
    assert paths==[b.NEW]
    guard=job["if"]
    assert guard==old_job["if"].replace(b.OLD_PARENT,parent).replace(b.OLD_MESSAGE,b.MESSAGE)
    valid=dict(attempt=1,parent=parent,message=b.MESSAGE,changed=[b.NEW])
    assert event_match(guard,paths,**valid)
    for change in (dict(attempt=2),dict(attempt=3),dict(parent=b.OLD_PARENT),dict(message=b.OLD_MESSAGE),
                   dict(changed=[b.OLD]),dict(private=True),dict(ref="refs/heads/main"),dict(repo="other/repo")):
        assert not event_match(guard,paths,**dict(valid,**change)),change
    # GitHub path filters can match alongside unrelated paths; the actual
    # shell diff gate below rejects the mixed single-commit trigger.
    assert event_match(guard,paths,**dict(valid,changed=[b.NEW,b.OLD]))
    assert "github.run_attempt == '1'" in guard
    ancestry=script.split("# BEGIN PINNED BASELINE ANCESTRY\n",1)[1].split("# END PINNED BASELINE ANCESTRY",1)[0]
    for ref,n in distances.items():
        assert f'git cat-file -e {ref}^{{commit}}' in ancestry
        assert f'git merge-base --is-ancestor {ref} HEAD' in ancestry
        assert f'git rev-list --count {ref}..HEAD)" = "{n+1}"' in ancestry
    gate_body=script.split("base="+parent+"\n",1)[1].split("export DEVELOPER_DIR=",1)[0]
    gate=("set -euo pipefail\nbase="+parent+"\nGITHUB_SHA=$(git rev-parse HEAD)\nexec 3>&1\n"+gate_body).encode()
    with tempfile.TemporaryDirectory(prefix="pdf-ax-fresh-test-") as folder:
        root=Path(folder)
        repo=root/"repo"
        check("git","clone","--shared","--no-checkout",str(source),str(repo))
        check("git","checkout","--detach",parent,cwd=repo)
        shutil.copyfile(a.wired/b.NEW,repo/b.NEW)
        activation=commit(repo,b.MESSAGE,b.NEW)
        assert check("git","diff","--name-only",parent,activation,cwd=repo).splitlines()==[b.NEW]
        assert check("git","show","-s","--format=%P","HEAD",cwd=repo).strip()==parent
        check("bash","-n",cwd=repo,input=script.encode())
        check("bash","-n",b.RUNNER,cwd=repo)
        shallow(repo,root/"bounded",activation,depth,ancestry,True)
        shallow(repo,root/"too-short",activation,1,ancestry,False)
        if max(distances.values())+2>64:
            shallow(repo,root/"old-depth64",activation,64,ancestry,False)
        result=check("bash","-s",cwd=root/"bounded",input=gate)
        assert b.OLD+": OK" in result and b.RUNNER+": OK" in result and b.OBSERVER+": OK" in result
        assert "PDF_DUAL_AX_REGRESSIONS OK" in result and "CANDIDATE OK" in result
        assert not check("git","status","--short","--untracked-files=all",cwd=root/"bounded")
        observed=root/"bounded"/b.OBSERVER
        raw=observed.read_bytes();observed.write_bytes(raw+b"\n# byte drift fixture\n")
        fail("bash","-s",cwd=root/"bounded",input=gate)
        observed.write_bytes(raw)
        # New trigger plus historical workflow edit in ONE commit: the
        # ancestry still matches, but exact changed-path gate rejects.
        check("git","reset","--hard",parent,cwd=repo)
        shutil.copyfile(a.wired/b.NEW,repo/b.NEW)
        with (repo/b.OLD).open("ab") as f: f.write(b"\n# adversarial old trigger edit\n")
        commit(repo,b.MESSAGE,b.NEW,b.OLD)
        fail("bash","-s",cwd=repo,input=gate)
        # No generation against altered historical workflow, or a changed
        # support tree that could expand unittest discovery.
        check("git","reset","--hard",parent,cwd=repo)
        with (repo/b.OLD).open("ab") as f: f.write(b"\n# historical drift\n")
        changed=commit(repo,"drift fixture",b.OLD)
        fail("python3","-B",str(generator),"--parent",changed,"--out",str(root/"rejected1"),cwd=repo)
        assert not (root/"rejected1").exists()
        check("git","reset","--hard",parent,cwd=repo)
        fresh_test="ci/pdf-dual-d09/test_unauthorized_new.py"
        (repo/fresh_test).write_text("# unapproved test discovery fixture\n")
        changed=commit(repo,"drift fixture",fresh_test)
        fail("python3","-B",str(generator),"--parent",changed,"--out",str(root/"rejected2"),cwd=repo)
        assert not (root/"rejected2").exists()
        check("git","reset","--hard",parent,cwd=repo)
        with (repo/b.RUNNER).open("ab") as f: f.write(b"\n# runner drift\n")
        changed=commit(repo,"drift fixture",b.RUNNER)
        fail("python3","-B",str(generator),"--parent",changed,"--out",str(root/"rejected3"),cwd=repo)
        assert not (root/"rejected3").exists()
    print("PASS: exact one-file activation, first-attempt/event/path fence, 71 pins, 5 suites and native/strict/seal unchanged.")
    print("PASS: real local bounded shallow ancestry and integrated gate; insufficient depths rejected.")
    print("PASS: mixed historical path, changed historical workflow/runner, tampered observer bytes and added discovered test rejected.")
if __name__=="__main__": main()
