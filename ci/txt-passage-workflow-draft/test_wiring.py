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


def shallow_checkout(repo,dest,commit_id,depth):
    dest.mkdir()
    check("git","init","-q",cwd=dest)
    check("git","-c","protocol.file.allow=always","fetch","-q","--no-tags",f"--depth={depth}",
        repo.resolve().as_uri(),commit_id,cwd=dest)
    check("git","checkout","-q","--detach","FETCH_HEAD",cwd=dest)
    assert check("git","rev-parse","HEAD",cwd=dest).strip()==commit_id
    assert check("git","rev-parse","--is-shallow-repository",cwd=dest).strip()=="true"

def reject_depth(values):
    try:w.fetch_depth(values)
    except RuntimeError:return
    raise AssertionError("out-of-policy depth accepted")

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
        depth,distances=w.ancestor_plan(a.parent)
        assert w.fetch_depth([1,127])==128 and w.fetch_depth([1,128])==256
        assert w.fetch_depth([255])==256
        reject_depth([256]);reject_depth([]);reject_depth([0]);reject_depth([True])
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
        assert script.count("--depth=")==1 and f"--depth={depth}" in script
        for baseline,distance in distances.items():
            assert f'test "$(git rev-parse --verify HEAD~{distance})" = "{baseline}"' in script
            assert f"git merge-base --is-ancestor {baseline} HEAD" in script
        gate_line=f"python3 -I -B ci/d09_original_gate.py --case {w.CASE} >>citation-proof/run.log 2>&1 3>&- || result=fail"
        assert gate_line in script and script.count(gate_line)==1
        runner=script.index("bash ci/txt-passage-d09/run.sh --combined-hevc 3>&-")
        sample_gate=script.index(gate_line)
        seal=script.index('phase=SEAL')
        assert runner<sample_gate<seal
        sample_block=script[script.index("phase=ORIGINAL_SAMPLE_GATE"):seal]
        assert 'if [[ "$result" == pass ]]; then' in sample_block
        assert "python3 -I -B -m unittest discover -s ci -p test_d09_original_gate.py -v 3>&-" in script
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
        # Exercise the actual bounded shallow fetch, with a local file URL
        # and exact synthetic activation SHA (no remote service/network).
        shallow=Path(d)/"shallow"
        shallow_checkout(dest,shallow,exact,depth)
        output=check("bash","-s",cwd=shallow,input=shell.encode())
        assert not check("git","status","--short","--untracked-files=all",cwd=shallow)
        # Historical shallow depth64 fails the exact older-base guard,
        # not just a later candidate check. Trigger only when this parent
        # actually lies beyond 64 commits (true for the current branch).
        if max(distances.values())>=64:
            insufficient=Path(d)/"depth64"
            shallow_checkout(dest,insufficient,exact,64)
            reject_input(shell,insufficient,"insufficient shallow history accepted")
        # A wrong computed distance must fail even when every object exists.
        baseline,distance=next(iter(distances.items()))
        wrong=shell.replace(f"HEAD~{distance})",f"HEAD~{distance+1})",1)
        assert wrong!=shell
        reject_input(wrong,dest,"wrong exact baseline distance accepted")
        for path in (*w.REVIEWED,"ci/d09/Donor/Courier.swift","ci/d09/d09.py",
                     "ci/d09/seal.py","ci/record_shelf76.py","ci/phone_decode.swift",
                     "ci/epub-d09/epub_d09.py","ci/format-candidates/combined-local.patch"):
            assert path+": OK" in output
        assert "TXT_PASSAGE_REGRESSIONS OK" in output and "CANDIDATE OK" in output
        assert not check("git","status","--short","--untracked-files=all",cwd=dest)
        print("PASS: actual depth",depth,"shallow pre-toolchain; exact parent/baseline distances, single scope, pinned gate and host tests")

        # A dirty reviewed test/donor or plaintext-looking transfer path must
        # never substitute for the generated inputs and ciphertext gate.
        for path in ("ci/txt-passage-d09/FilesPassageTests.swift","ci/d09/Donor/Courier.swift",*w.ORIGINAL_GATE):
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
        print("PASS: pinned test/donor/original-gate drift, wrong parent, wrong ancestry/depth and extra activation path rejected")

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
