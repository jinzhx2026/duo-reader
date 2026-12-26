"""Check the actual generated workflow shell offline, no Mac, network or push."""
import argparse
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import yaml
import build_wiring as w

def check(*args,cwd=None,input=None):
    return sp.check_output(args,cwd=cwd,input=input).decode()

def commit(repo,message,*paths):
    check("git","add",*paths,cwd=repo)
    check("git","-c","user.name=Offline PDF observer check","-c","user.email=offline@example.invalid",
          "commit","--no-verify","-m",message,cwd=repo)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent",required=True)
    p.add_argument("--wired",type=Path,required=True)
    p.add_argument("--strict-original",action="store_true")
    a=p.parse_args()
    repo=Path.cwd()
    with tempfile.TemporaryDirectory(prefix="pdf-ax-wire-test-") as d:
        source=Path(d)/"source"
        check("git","clone","--shared","--no-checkout",str(repo),str(source))
        check("git","checkout","--detach",a.parent,cwd=source)
        shutil.copyfile(a.wired/w.WORKFLOW,source/w.WORKFLOW)
        commit(source,w.MESSAGE,w.WORKFLOW)
        activation=check("git","rev-parse","HEAD",cwd=source).strip()
        y=yaml.safe_load((source/w.WORKFLOW).read_text())
        assert y["on"]["push"]=={"branches":["codex/shelf-atlas-273"],"paths":[w.WORKFLOW]}
        assert y["permissions"]=={} and y["concurrency"]=={"group":"duo-d09-root-273","cancel-in-progress":False}
        job=y["jobs"]["verify"]
        assert all(token in job["if"] for token in (a.parent,w.MESSAGE,"github.event.repository.private == false","github.run_attempt == '1'"))
        steps=job["steps"]
        assert steps[0]["env"]=={"RECIPIENT":w.RECIPIENT}
        script=steps[0]["run"]
        assert script.count(a.parent)==2 and "bash ci/pdf-dual-d09/run.sh --hevc-return-ax 3>&-" in script
        assert f"--depth={w.FETCH_DEPTH} " in script
        for base in (w.PRODUCT_BASE,w.COMBINED_BASE):
            assert "git cat-file -e "+base+"^{commit}" in script
            assert "git merge-base --is-ancestor "+base+" HEAD" in script
        assert ("ci/d09_original_gate.py --case "+w.PDF_CASE in script)==a.strict_original
        if a.strict_original:
            assert 'if [[ "$result" == pass ]]; then' in script
            assert ">> citation-proof/run.log 2>&1 3>&- || result=fail" in script
            assert script.index("ci/d09_original_gate.py --case")<script.index("phase=SEAL")
            assert "python3 -I -B ci/test_d09_original_gate.py -v" in script

        assert script.count("age --encrypt")==1 and 'exec >/dev/null 2>&1' in script
        assert steps[1]["with"]=={"name":w.ARTIFACT,"path":"${{ runner.temp }}/d09-transfer/object.age",
            "retention-days":1,"compression-level":0,"if-no-files-found":"error"}
        dest=Path(d)/"repo"
        dest.mkdir()
        check("git","init","-q",cwd=dest)
        # file:// intentionally forces a real shallow fetch (plain local
        # clone can ignore --depth). Same bounded object graph as CI.
        check("git","fetch","--quiet","--no-tags",f"--depth={w.FETCH_DEPTH}",source.resolve().as_uri(),activation,cwd=dest)
        check("git","checkout","--quiet","--detach","FETCH_HEAD",cwd=dest)
        assert check("git","rev-parse","--is-shallow-repository",cwd=dest).strip()=="true"
        assert check("git","rev-parse","HEAD",cwd=dest).strip()==activation
        check("bash","-n",cwd=dest,input=script.encode())
        check("bash","-n","ci/pdf-dual-d09/run.sh",cwd=dest)
        # Execute exact generated checksum/diff/test/candidate shell up to
        # but never including native/toolchain steps.
        gate=script.split("base="+a.parent+"\n",1)[1].split("export DEVELOPER_DIR=",1)[0]
        shell="set -euo pipefail\nbase="+a.parent+"\nGITHUB_SHA=$(git rev-parse HEAD)\nexec 3>&1\n"+gate
        output=check("bash","-s",cwd=dest,input=shell.encode())
        for path in ("ci/pdf-dual-d09/observe_return.py","ci/pdf-dual-d09/test_observe_return.py",
             "ci/pdf-dual-d09/run.sh","ci/epub-return-controls/observe.py","ci/pdf-d09/HarborMixed.pdf"):
            assert path+": OK" in output
        if a.strict_original:
            for path in w.ORIGINAL_PINS:
                assert path+": OK" in output
        assert "PDF_DUAL_AX_REGRESSIONS OK" in output and "CANDIDATE OK" in output
        assert not check("git","status","--short","--untracked-files=all",cwd=dest)
        print("PASS: real bounded shallow fetch; exact activation parent, one workflow-only addition, YAML/bash, all input pins, offline suites, clean formal product")
        # Reproduce the formerly too-short archive when actual ancestry no
        # longer fits 64. It must fail the original merge-base gate.
        if max(w.ancestor_lengths(a.parent).values())+2>64:
            shallow64=Path(d)/"old64";shallow64.mkdir()
            check("git","init","-q",cwd=shallow64)
            check("git","fetch","--quiet","--no-tags","--depth=64",source.resolve().as_uri(),activation,cwd=shallow64)
            check("git","checkout","--quiet","--detach","FETCH_HEAD",cwd=shallow64)
            bad=sp.run(["git","merge-base","--is-ancestor",w.COMBINED_BASE,"HEAD"],cwd=shallow64,
                       stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode
            assert bad!=0,"expected historical depth64 candidate ancestry regression"
            print("PASS: historical depth64 rejected while bounded depth128 passes")
        try:
            w.ancestor_lengths(a.parent,depth=1)
        except RuntimeError:
            pass
        else:
            raise AssertionError("generation accepted insufficient depth")
        # Keep parent/commit tree unchanged while corrupting a pinned input.
        observer=dest/"ci/pdf-dual-d09/observe_return.py"
        content=observer.read_bytes();observer.write_bytes(content+b"\n")
        if sp.run(["bash","-s"],cwd=dest,input=shell.encode(),stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode==0:
            raise AssertionError("observer byte drift accepted")
        observer.write_bytes(content)
        with (dest/"README.md").open("ab") as f:f.write(b"\nunrelated fixture\n")
        commit(dest,"unrelated offline fixture","README.md")
        if sp.run(["bash","-s"],cwd=dest,input=shell.encode(),stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode==0:
            raise AssertionError("unrelated trigger change accepted")
        print("PASS: pinned byte tamper and unrelated commit both fail closed")

if __name__=="__main__":main()
