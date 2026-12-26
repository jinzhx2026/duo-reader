"""Exercise only generated exact-parent offline gates. No native execution or network."""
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
    check("git","-c","user.name=Offline TXT wiring check","-c","user.email=offline@example.invalid",
          "commit","--no-verify","-m",message,cwd=repo)


def reject_input(shell,dest,reason):
    if sp.run(["bash","-s"],cwd=dest,input=shell.encode(),stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode == 0:
        raise AssertionError(reason)


def reject_generator(parent,out):
    try:
        w.build(parent,out)
    except (RuntimeError,sp.CalledProcessError,FileExistsError):
        return
    raise AssertionError("unsafe workflow generation accepted")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent",required=True)
    p.add_argument("--wired",type=Path,required=True)
    a=p.parse_args()
    repo=Path.cwd()
    with tempfile.TemporaryDirectory(prefix="txt-passage-wire-test-") as d:
        dest=Path(d)/"repo"
        check("git","clone","--shared","--no-checkout",str(repo),str(dest))
        check("git","checkout","--detach",a.parent,cwd=dest)
        shutil.copyfile(a.wired/w.WORKFLOW,dest/w.WORKFLOW)
        commit(dest,w.MESSAGE,w.WORKFLOW)
        exact=check("git","rev-parse","HEAD",cwd=dest).strip()
        y=yaml.safe_load((dest/w.WORKFLOW).read_text())
        assert y["on"]["push"]=={"branches":["codex/shelf-atlas-273"],"paths":[w.WORKFLOW]}
        assert y["permissions"]=={} and y["concurrency"]=={"group":"duo-d09-root-273","cancel-in-progress":False}
        job=y["jobs"]["verify"]
        assert job["runs-on"]=="xcode-27"
        assert all(token in job["if"] for token in (
            a.parent,w.MESSAGE,"github.event.repository.private == false","github.run_attempt == '1'",
            "github.repository == 'jinzhx2026/duo-reader'","github.ref == 'refs/heads/codex/shelf-atlas-273'"))
        steps=job["steps"]
        assert len(steps)==3
        assert steps[0]["env"]=={"RECIPIENT":w.RECIPIENT}
        script=steps[0]["run"]
        assert script.count(a.parent)==2 and "bash ci/txt-passage-d09/run.sh --combined-hevc 3>&-" in script
        assert script.count("age --encrypt")==1 and 'exec >/dev/null 2>&1' in script
        assert 'ci/d09/seal.py "$result" "$GITHUB_RUN_ID" "$GITHUB_SHA" 3>&-' in script
        assert steps[1]["uses"]=="actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9"
        assert steps[1]["with"]=={"name":w.ARTIFACT,"path":"${{ runner.temp }}/d09-transfer/object.age",
            "retention-days":1,"compression-level":0,"if-no-files-found":"error"}
        check("bash","-n",cwd=dest,input=script.encode())
        check("bash","-n","ci/txt-passage-d09/run.sh",cwd=dest)

        # Execute exact generated parent/checksum/diff/test/candidate shell up
        # to, but never including, native or toolchain setup.
        gate=script[script.index("base="):script.index("export DEVELOPER_DIR=")]
        shell="set -euo pipefail\nGITHUB_SHA=$(git rev-parse HEAD)\nexec 3>&1\n"+gate
        output=check("bash","-s",cwd=dest,input=shell.encode())
        for path in (*w.REVIEWED,"ci/d09/Donor/Courier.swift","ci/d09/d09.py",
                     "ci/d09/seal.py","ci/record_shelf76.py","ci/phone_decode.swift",
                     "ci/epub-d09/epub_d09.py","ci/format-candidates/combined-local.patch"):
            assert path+": OK" in output
        assert "TXT_PASSAGE_REGRESSIONS OK" in output and "CANDIDATE OK" in output
        assert not check("git","status","--short","--untracked-files=all",cwd=dest)
        print("PASS: exact parent and single workflow, YAML/bash, pinned support, 47 host tests, clean formal product")

        # A dirty reviewed test/donor or plaintext-looking transfer path must
        # never substitute for the generated inputs and ciphertext gate.
        for path in ("ci/txt-passage-d09/FilesPassageTests.swift","ci/d09/Donor/Courier.swift"):
            file=dest/path
            content=file.read_bytes();file.write_bytes(content+b"\n")
            reject_input(shell,dest,"pinned test/donor byte drift accepted")
            file.write_bytes(content)
        with (dest/"README.md").open("ab") as f:f.write(b"\nunrelated fixture\n")
        commit(dest,"unrelated offline fixture","README.md")
        reject_input(shell,dest,"wrong exact parent or unrelated scope accepted")
        # A same-parent workflow commit with a second tracked path is also rejected.
        check("git","reset","--hard",a.parent,cwd=dest)
        shutil.copyfile(a.wired/w.WORKFLOW,dest/w.WORKFLOW)
        with (dest/"README.md").open("ab") as f:f.write(b"\nextra\n")
        commit(dest,w.MESSAGE,w.WORKFLOW,"README.md")
        reject_input(shell,dest,"same-parent multi-file activation accepted")
        print("PASS: pinned test/donor drift, wrong parent and extra activation path rejected")

        # Test generator's structural fail-closed prerequisites in the local
        # clone, not any remote repo.
        import os
        os.chdir(dest)
        try:
            reject_generator(a.parent[:12],Path(d)/"bad-short")
            reject_generator(exact,Path(d)/"bad-existing")
            reject_generator(a.parent,dest/"bad-in-checkout")
            check("git","reset","--hard",a.parent,cwd=dest)
            file=dest/"ci/txt-passage-d09/FilesPassageTests.swift"
            file.write_bytes(file.read_bytes()+b"\n")
            commit(dest,"reviewed source drift",str(file.relative_to(dest)))
            reject_generator(check("git","rev-parse","HEAD",cwd=dest).strip(),Path(d)/"bad-drift")
            check("git","reset","--hard",a.parent,cwd=dest)
            file=dest/"DuoReader/PassageSearchView.swift"
            file.write_bytes(file.read_bytes()+b"\n")
            commit(dest,"formal product drift",str(file.relative_to(dest)))
            reject_generator(check("git","rev-parse","HEAD",cwd=dest).strip(),Path(d)/"bad-product")
        finally:
            os.chdir(repo)
        print("PASS: short SHA, existing workflow, in-checkout output, reviewed and formal product drift rejected")


if __name__=="__main__":main()
