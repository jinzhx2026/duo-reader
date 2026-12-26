"""Offline activation fixture: actual local shallow history and pretoolchain suites."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile
import yaml
import build_wiring as b

def check(*args,cwd=None,input=None):
    return sp.check_output(args,cwd=cwd,input=input).decode()
def fail(*args,cwd=None,input=None):
    result=sp.run(args,cwd=cwd,input=input,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    assert result.returncode!=0,args
def commit(repo,message,*paths):
    check("git","add",*paths,cwd=repo)
    check("git","-c","user.name=Offline EPUB stage","-c","user.email=fixture@example.invalid",
          "commit","--no-verify","-m",message,cwd=repo)
    return check("git","rev-parse","HEAD",cwd=repo).strip()
def shallow(source,dest,ref,depth,block,ok):
    dest.mkdir()
    check("git","init","-q",cwd=dest)
    check("git","-c","protocol.file.allow=always","fetch","-q","--no-tags",f"--depth={depth}",source.as_uri(),ref,cwd=dest)
    check("git","checkout","-q","--detach","FETCH_HEAD",cwd=dest)
    data=("set -euo pipefail\n"+block).encode()
    if ok:
        check("bash","-s",cwd=dest,input=data)
        check("python3","-B","ci/format-candidates/check_combined.py","--repo",".","--ref","HEAD","--integrated",cwd=dest)
    else:fail("bash","-s",cwd=dest,input=data)
def rows(script):
    raw=script.split("cat > ../inputs <<'END'\n",1)[1].split("\nEND\n",1)[0]
    pairs=[row.split("  ",1) for row in raw.splitlines()]
    assert len(pairs)==len({p for _,p in pairs})==61
    return {p:h for h,p in pairs}
def match(guard,paths,*,attempt=1,parent,message,changed,private=False,repo="jinzhx2026/duo-reader",ref="refs/heads/codex/shelf-atlas-273"):
    values={"github.repository":repr(repo),"github.event.repository.private":str(private).lower(),
            "github.ref":repr(ref),"github.run_attempt":repr(str(attempt)),
            "github.event.before":repr(parent),"github.event.head_commit.message":repr(message)}
    terms=[x.strip() for x in guard.split("&&")]
    assert len(terms)==6
    return all(values[k]==v for k,v in (x.split(" == ",1) for x in terms)) and bool(set(paths)&set(changed))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent",required=True)
    parser.add_argument("--wired",required=True,type=Path)
    a=parser.parse_args();parent=a.parent
    source=Path.cwd();generator=Path(__file__).resolve().with_name("build_wiring.py")
    old=b.blob(parent,b.OLD).decode();wf=(a.wired/b.NEW).read_text()
    yo=yaml.safe_load(old);yn=yaml.safe_load(wf)
    o=yo["jobs"]["verify"];n=yn["jobs"]["verify"]
    script=n["steps"][0]["run"];oldscript=o["steps"][0]["run"]
    assert rows(script)==dict(b.pins(old),**b.ADDED)
    assert yn["permissions"]==yo["permissions"]=={}
    assert yn["concurrency"]==yo["concurrency"]
    assert n["runs-on"]==o["runs-on"] and n["timeout-minutes"]==o["timeout-minutes"]
    assert n["steps"][1:]==o["steps"][1:] and n["steps"][0]["env"]==o["steps"][0]["env"]
    assert script.split("phase=TOOLCHAIN",1)[1].split("phase=NATIVE",1)[0]==oldscript.split("phase=TOOLCHAIN",1)[1].split("phase=NATIVE",1)[0]
    assert script.split("phase=SEAL",1)[1]==oldscript.split("phase=SEAL",1)[1]
    assert script.count("preflight.py run-disposable")==1
    assert "d09_original_gate.py --case" not in script and "--return-ax" not in script
    assert script.index("unittest discover -s "+b.PRE_DIR)<script.index("phase=TOOLCHAIN")
    assert script.index("unittest discover -s "+b.HELPER_DIR)<script.index("phase=TOOLCHAIN")
    candidate=b.blob(parent,b.PRE_DIR+"/preflight.py").decode()
    assert candidate.count('"ci/d09_original_gate.py","--case",CASE')==1
    assert '["bash",str(runner),"--resume-hevc"]' in candidate
    assert 'print("D09 EPUB DECODER_PREFLIGHT_ORDER_AND_BINDING_OK"' in candidate
    paths=yn["on"]["push"]["paths"];guard=n["if"]
    assert paths==[b.NEW] and guard==o["if"].replace(b.OLD_PARENT,parent).replace(b.OLD_MESSAGE,b.MESSAGE)
    valid=dict(parent=parent,message=b.MESSAGE,changed=[b.NEW])
    assert match(guard,paths,**valid)
    for wrong in (dict(attempt=2),dict(attempt=3),dict(parent=b.OLD_PARENT),dict(message=b.OLD_MESSAGE),
                  dict(changed=[b.OLD]),dict(private=True),dict(repo="other/repo"),dict(ref="refs/heads/main")):
        assert not match(guard,paths,**dict(valid,**wrong))
    values=b.ancestry(parent);depth=b.choose_depth(values)
    assert re.findall(r"--depth=(\d+)",script)==[str(depth)]
    for count,want in ((126,128),(127,256),(254,256)):
        assert b.choose_depth({ref:count for ref in b.BASELINES})==want
    for bad in (-1,255,True):
        try:b.choose_depth({ref:bad for ref in b.BASELINES})
        except RuntimeError:pass
        else:raise AssertionError("unsafe history accepted")
    block=script.split("# BEGIN PINNED BASELINE ANCESTRY\n",1)[1].split("# END PINNED BASELINE ANCESTRY",1)[0]
    for ref,num in values.items():
        assert f'git cat-file -e {ref}^{{commit}}' in block
        assert f'git merge-base --is-ancestor {ref} HEAD' in block
        assert f'git rev-list --count {ref}..HEAD)" = "{num+1}"' in block
    for path in b.PRODUCT_PATHS+tuple(b.TREES):
        assert f'git rev-parse HEAD:{path}' in script
    inputs=script.split("cat > ../inputs <<'END'\n",1)[1].split("printf 'EPUB_RETURN_PREFLIGHT_REGRESSIONS OK",1)[0]
    gate=("set -euo pipefail\nbase="+parent+"\nexec 3>&1\n"+block+"cat > ../inputs <<'END'\n"+inputs).encode()
    with tempfile.TemporaryDirectory(prefix="epub-return-preflight-check-") as tmp:
        root=Path(tmp);repo=root/"repo"
        check("git","clone","--shared","--no-checkout",str(source),str(repo))
        check("git","checkout","--detach",parent,cwd=repo)
        shutil.copyfile(a.wired/b.NEW,repo/b.NEW)
        ref=commit(repo,b.MESSAGE,b.NEW)
        assert check("git","diff","--name-only",parent,ref,cwd=repo).splitlines()==[b.NEW]
        check("bash","-n",cwd=repo,input=script.encode())
        shallow(repo,root/"bounded",ref,depth,block,True)
        shallow(repo,root/"too-short",ref,1,block,False)
        if max(values.values())+2>64:shallow(repo,root/"old64",ref,64,block,False)
        result=check("bash","-s",cwd=repo,input=gate)
        for name in (b.OLD,b.SHARED,b.TEST,*b.ADDED):
            assert name+": OK" in result
        assert not check("git","status","--short","--untracked-files=all",cwd=repo)
        # Only synthetic log-marker fixtures: execute the exact extra
        # post-wrapper marker gate (not native code or the strict decoder).
        proof=root/"proof";(proof/"ci/d09").mkdir(parents=True)
        shutil.copyfile(repo/"ci/d09/d09.py",proof/"ci/d09/d09.py")
        (proof/"citation-proof").mkdir()
        f=proof/"citation-proof/run.log"
        verifier=script.split("<<'PY_RETURN_PROOF' || result=fail\n",1)[1].split("\nPY_RETURN_PROOF\n",1)[0]
        good=["D09 epub-return-stage-ready 1.0","D09 EPUB DECODER_PREFLIGHT_ORDER_AND_BINDING_OK","D09 ORIGINAL SAMPLE GATE OK {}"]
        f.write_text("\n".join(good)+"\n")
        check("python3","-I","-B","-",cwd=proof,input=verifier.encode())
        for bad in (good[1:],good[:1]+good[2:],good[:-1],good+[good[-1]],good+[good[0]],good+[good[1]]):
            f.write_text("\n".join(bad)+"\n")
            fail("python3","-I","-B","-",cwd=proof,input=verifier.encode())
        # Mixed old workflow edit on exactly the same activation commit.
        check("git","reset","--hard",parent,cwd=repo)
        shutil.copyfile(a.wired/b.NEW,repo/b.NEW)
        with (repo/b.OLD).open("ab") as f:f.write(b"\n# mixed historical trigger fixture\n")
        commit(repo,b.MESSAGE,b.NEW,b.OLD);fail("bash","-s",cwd=repo,input=gate)
        # Parent changes in each candidate/helper/shared historical route
        # must fail generation before writing any workflow.
        for i,path in enumerate((b.PRE_DIR+"/preflight.py",b.HELPER_DIR+"/decoder.py",b.SHARED,b.OLD)):
            check("git","reset","--hard",parent,cwd=repo)
            with (repo/path).open("ab") as f:f.write(b"\n# drift fixture\n")
            drift=commit(repo,"offline drift",path)
            out=root/("rejected"+str(i))
            fail("python3","-B",str(generator),"--parent",drift,"--out",str(out),cwd=repo)
            assert not out.exists()
    print("PASS: exact one-file event/scope, 61 pins, product/candidate trees, 88 pretoolchain unit tests including actual isolated preparation.")
    print("PASS: real local bounded shallow/integrated ancestry; 1/64 depth and changed support/old workflow rejected.")
    print("PASS: one wrapper strict gate; success log markers exact, missing or duplicate markers rejected; unchanged host setup and seal.")

if __name__=="__main__":main()
