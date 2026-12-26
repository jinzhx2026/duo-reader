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
    check("git","-c","user.name=Offline dual PDF picker","-c","user.email=fixture@example.invalid",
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
    assert len(pairs)==len({p for _,p in pairs})==80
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
    assert script.count("root_ready.py run-disposable --precompiled")==1
    assert "d09_original_gate.py --case" not in script and "bash ci/pdf-dual-d09/run.sh" not in script
    assert script.index("unittest discover -s "+b.PRE_DIR)<script.index("phase=TOOLCHAIN")
    assert script.index("unittest discover -s "+b.HELPER_DIR)<script.index("phase=TOOLCHAIN")
    candidate=b.blob(parent,b.PRE_DIR+"/root_ready.py").decode()
    assert candidate.count('"ci/d09_original_gate.py","--case",CASE')==1
    assert '["bash",str(runner),"--hevc-return-ax"]' in candidate
    assert 'print("D09 PDF SEMANTIC PICKER AND AX RETURN SEQUENCE OK"' in candidate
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
    body=script.split("base="+parent+"\n",1)[1].split("export DEVELOPER_DIR=",1)[0]
    gate=("set -euo pipefail\nbase="+parent+"\nGITHUB_SHA=$(git rev-parse HEAD)\nexec 3>&1\n"+body).encode()
    with tempfile.TemporaryDirectory(prefix="pdf-dual-picker-preflight-check-") as tmp:
        root=Path(tmp);repo=root/"repo"
        check("git","clone","--shared","--no-checkout",str(source),str(repo))
        check("git","checkout","--detach",parent,cwd=repo)
        check("git","config","pack.threads","1",cwd=repo)
        check("git","config","pack.windowMemory","16m",cwd=repo)
        check("git","config","pack.deltaCacheSize","8m",cwd=repo)
        shutil.copyfile(a.wired/b.NEW,repo/b.NEW)
        ref=commit(repo,b.MESSAGE,b.NEW)
        assert check("git","diff","--name-only",parent,ref,cwd=repo).splitlines()==[b.NEW]
        check("bash","-n",cwd=repo,input=script.encode())
        shallow(repo,root/"bounded",ref,depth,block,True)
        shallow(repo,root/"too-short",ref,1,block,False)
        if max(values.values())+2>64:shallow(repo,root/"old64",ref,64,block,False)
        result=check("bash","-s",cwd=root/"bounded",input=gate)
        for name in (b.OLD,b.SHARED,b.TEST,b.OBSERVER,*b.ADDED):
            assert name+": OK" in result
        assert "PDF_DUAL_PICKER_PREFLIGHT_REGRESSIONS OK" in result and "CANDIDATE OK" in result
        assert not check("git","status","--short","--untracked-files=all",cwd=root/"bounded")
        observed=root/"bounded"/b.OBSERVER
        raw=observed.read_bytes();observed.write_bytes(raw+b"\n# tampered observer bytes\n")
        fail("bash","-s",cwd=root/"bounded",input=gate)
        observed.write_bytes(raw)
        # Only synthetic log-marker fixtures: execute the exact extra
        # post-wrapper marker gate (not native code or the strict decoder).
        proof=root/"proof";(proof/"ci/d09").mkdir(parents=True)
        shutil.copyfile(repo/"ci/d09/d09.py",proof/"ci/d09/d09.py")
        (proof/"citation-proof").mkdir()
        f=proof/"citation-proof/run.log"
        verifier=script.split("<<'PY_PDF_PICKER_PROOF' || result=fail\n",1)[1].split("\nPY_PDF_PICKER_PROOF\n",1)[0]
        import hashlib,json
        toolchain=b"Xcode 27.3\nBuild version 27C47\n27.3\n"
        (proof/"citation-proof/toolchain.txt").write_bytes(toolchain)
        binding=dict(source_sha256="8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5",
                     toolchain_sha256=hashlib.sha256(toolchain).hexdigest(),binary_sha256="b"*64)
        line=lambda x,j:x+" "+json.dumps(j,sort_keys=True)
        good=[
            "D09 PDF_PICKER_READY pdf-dual-semantic-picker-ax-v1 da9fbe953f7fbcb95e0ccf7ebf0800014441c7df5b0e41a531b77e6332c56aca",
            "D09 DECODER_PREFLIGHT_BEGIN",line("D09 DECODER_PREFLIGHT_OK",binding)]
        wanted=[]
        for name in ("HarborMixed","Harbor-text"):
            wanted.extend(["export-"+name,"save-root","save-"+name,"dual-export-"+name])
        for name in ("HarborMixed","Harbor-text"):
            wanted.extend(["pick-"+name+"-root","pick-"+name+"-select","pick-"+name+"-returned","dual-import-"+name])
        for label in ("a","b","a-original","b-reopen"):
            wanted.extend(["dual-reader-gone-"+label,"AX_PDF begin return-"+label,"AX_PDF end return-"+label,
                           "dual-shelf-ready-"+label,"dual-inventory-ready-"+label])
        wanted.append("dual-a-reopened-original")
        good.extend("D09 "+stage+" "+str(i+100.0) for i,stage in enumerate(wanted))
        good.extend(["D09 AX_PDF_APP_BEGIN 1","D09 AX_PDF_APP 42\t1.2\t3.4\treturning",
            "D09 AX_PDF_APP_END",line("D09 PREFLIGHT_DECODER_EXECUTED",binding),
            "D09 PDF SEMANTIC PICKER AND AX RETURN SEQUENCE OK",
            line("D09 ORIGINAL SAMPLE GATE OK",dict(mode="pre-seal",originals={
                n:dict(count=20,timescale=600,codec="hvc1") for n in ("01-export","02-import")}))])
        full="\n".join(good)+"\n"
        f.write_text(full)
        check("python3","-I","-B","-",cwd=proof,input=verifier.encode())
        bads=[full.replace("pick-Harbor-text-root","pick-HarborMixed-root"),
              full.replace("AX_PDF end return-b ","AX_PDF end return-a "),
              full.replace("D09 AX_PDF_APP_BEGIN 1","D09 AX_PDF_APP_BEGIN 2"),
              full.replace(binding["source_sha256"],"a"*64),
              full.replace(binding["toolchain_sha256"],"c"*64),
              full.replace('b'*64,'d'*64,1), # binary compilation/execution drift
              full.replace('hvc1','avc1'),
              full.replace('"mode": "pre-seal"','"mode": "historical"'),
              full+good[-1]+"\n",
              full.replace(good[-2]+"\n",""),
              "\n".join(good[:-2]+[good[-1],good[-2]])+"\n"]
        for bad in bads:
            f.write_text(bad);fail("python3","-I","-B","-",cwd=proof,input=verifier.encode())
        # Mixed old workflow edit on exactly the same activation commit.
        check("git","reset","--hard",parent,cwd=repo)
        shutil.copyfile(a.wired/b.NEW,repo/b.NEW)
        with (repo/b.OLD).open("ab") as f:f.write(b"\n# mixed historical trigger fixture\n")
        commit(repo,b.MESSAGE,b.NEW,b.OLD);fail("bash","-s",cwd=repo,input=gate)
        # Parent changes in each candidate/helper/shared historical route
        # must fail generation before writing any workflow.
        for i,path in enumerate((b.PRE_DIR+"/root_ready.py",b.HELPER_DIR+"/decoder.py",b.SAVE,b.SHARED,b.OBSERVER,b.OLD)):
            check("git","reset","--hard",parent,cwd=repo)
            with (repo/path).open("ab") as f:f.write(b"\n# drift fixture\n")
            drift=commit(repo,"offline drift",path)
            out=root/("rejected"+str(i))
            fail("python3","-B",str(generator),"--parent",drift,"--out",str(out),cwd=repo)
            assert not out.exists()
    print("PASS: exact one-file event/scope, 80 pins, product/candidate trees, 77 pretoolchain unit tests including actual isolated preparation.")
    print("PASS: real local bounded shallow/integrated ancestry; 1/64 depth and changed support/old workflow rejected.")
    print("PASS: one wrapper strict gate; exact semantic/AX/binding/strict log binder with order/digest/tamper negatives; unchanged host setup and seal.")

if __name__=="__main__":main()
