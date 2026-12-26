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
    check("git","-c","user.name=Offline cancellation decoder preflight wiring check","-c","user.email=offline@example.invalid",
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
    with tempfile.TemporaryDirectory(prefix="cancel-decoder-preflight-wire-test-") as d:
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
        assert script.count(a.parent)==2 and "bash ci/cancel-decoder-preflight-draft/run.sh --combined-hevc-disposable 3>&-" in script
        assert "--depth=256 https://github.com/jinzhx2026/duo-reader.git" in script
        assert "--depth=64 " not in script
        assert "git merge-base --is-ancestor "+w.COMBINED_BASE+" HEAD" in script
        assert script.count("age --encrypt")==1 and 'exec >/dev/null 2>&1' in script
        assert 'ci/d09/seal.py "$result" "$GITHUB_RUN_ID" "$GITHUB_SHA" 3>&-' in script
        assert steps[1]["uses"]=="actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9"
        assert steps[1]["with"]=={"name":w.ARTIFACT,"path":"${{ runner.temp }}/d09-transfer/object.age",
            "retention-days":1,"compression-level":0,"if-no-files-found":"error"}
        check("bash","-n",cwd=dest,input=script.encode())
        check("bash","-n","ci/cancel-decoder-preflight-draft/run.sh",cwd=dest)

        # Execute exact generated parent/checksum/diff/test/candidate shell up
        # to, but never including, native or toolchain setup.
        gate=script[script.index("base="):script.index("export DEVELOPER_DIR=")]
        shell="set -euo pipefail\nGITHUB_SHA=$(git rev-parse HEAD)\nexec 3>&1\n"+gate
        output=check("bash","-s",cwd=dest,input=shell.encode())
        for path in (*w.REVIEWED,"ci/d09/Donor/Courier.swift","ci/d09/d09.py",
                     "ci/d09/seal.py","ci/record_shelf76.py","ci/phone_decode.swift",
                     "ci/epub-d09/epub_d09.py","ci/format-candidates/combined-local.patch"):
            assert path+": OK" in output
        assert "CANCEL_DESELECT_PREIMAGES_OK" in output and "CANCEL_DECODER_PREFLIGHT_REGRESSIONS OK" in output and "CANDIDATE OK" in output
        assert not check("git","status","--short","--untracked-files=all",cwd=dest)
        print("PASS: exact parent and single workflow, YAML/bash, all pre-toolchain regressions, exact PRE check and clean formal product")

        # Reproduce the hosted shallow fetch locally via file://, no network.
        # The fixed combined product predecessor must exist at depth 256.
        def fetch(depth):
            dst=Path(d)/("depth-"+str(depth))
            dst.mkdir()
            check("git","init","-q",cwd=dst)
            check("git","-c","protocol.file.allow=always","fetch","-q","--no-tags",
                  "--depth="+str(depth),dest.resolve().as_uri(),exact,cwd=dst)
            check("git","checkout","-q","--detach","FETCH_HEAD",cwd=dst)
            return dst
        shallow=fetch(w.FETCH_DEPTH)
        assert "CANDIDATE OK" in check("bash","-s",cwd=shallow,input=shell.encode())
        short=fetch(64)
        if int(check("git","rev-list","--count",w.COMBINED_BASE+".."+exact,cwd=dest))>=64:
            assert sp.run(["git","merge-base","--is-ancestor",w.COMBINED_BASE,"HEAD"],cwd=short,
                stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode != 0
        print("PASS: real local depth-256 fetch passes exact gate; depth 64 cannot reach fixed base")

        # Apply only in this otherwise disposable test shallow clone. Native
        # remains forbidden; run the actual preparation and post-patch suites.
        check("python3","-I","-B","ci/cancel-deselect-draft/prepare.py","apply-disposable",cwd=shallow)
        import hashlib
        for name,sha in w.POST.items():
            assert hashlib.sha256((shallow/name).read_bytes()).hexdigest()==sha
        assert set(check("git","diff","HEAD","--name-only",cwd=shallow).splitlines())==set(w.POST)
        for suite in ("ci/d09","ci/format-candidates","ci/txt-passage-d09"):
            check("python3","-I","-B","-m","unittest","discover","-s",suite,"-q",cwd=shallow)
        assert not check("git","diff","HEAD","--name-only","--",*w.PRODUCT,cwd=shallow)
        print("PASS: actual isolated patch application, four exact POST pins, 30/13/6 regressions, no formal product changes")
        # Exercise actual precompiler-runner adjustment with exact old shared
        # runner; stop before xcrun/compiler/simulator. Then verify actual
        # existing cancellation + HEVC preparation produces the pinned source.
        check("python3","-I","-B","-c",
              'import sys;sys.path.insert(0,"ci/cancel-decoder-preflight-draft");import decoder;decoder.apply_runner()',
              cwd=shallow)
        runner=shallow/"ci/d09/run.sh"
        assert hashlib.sha256(runner.read_bytes()).hexdigest()==w.RUNNER_POST
        assert set(check("git","diff","HEAD","--name-only",cwd=shallow).splitlines())==set(w.POST)|{"ci/d09/run.sh"}
        check("bash","-n",str(runner),cwd=shallow)
        assert not check("git","diff","HEAD","--name-only","--",*w.PRODUCT,cwd=shallow)
        check("python3","-I","-B","ci/d09/d09.py","prepare-combined-cancel",cwd=shallow)
        check("python3","-I","-B","ci/epub-d09/epub_d09.py","capture-hevc",cwd=shallow)
        assert hashlib.sha256((shallow/"ci/phone_decode.swift").read_bytes()).hexdigest()==w.DECODER_POST
        print("PASS: exact disposable runner preflight POST and actual HEVC decoder source POST; no compiler or native launch")


        # A dirty reviewed test/donor or plaintext-looking transfer path must
        # never substitute for the generated inputs and ciphertext gate.
        for path in ("ci/cancel-decoder-preflight-draft/decoder.py","ci/cancel-deselect-draft/deselect.patch","ci/d09/Donor/Courier.swift"):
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
        print("PASS: pinned decoder, cancellation patch and donor drift, wrong parent and extra activation path rejected")

        # Test generator's structural fail-closed prerequisites in the local
        # clone, not any remote repo.
        import os
        os.chdir(dest)
        try:
            reject_generator(a.parent[:12],Path(d)/"bad-short")
            reject_generator(exact,Path(d)/"bad-existing")
            reject_generator(a.parent,dest/"bad-in-checkout")
            check("git","reset","--hard",a.parent,cwd=dest)
            file=dest/"ci/cancel-decoder-preflight-draft/decoder.py"
            file.write_bytes(file.read_bytes()+b"\n")
            commit(dest,"reviewed source drift",str(file.relative_to(dest)))
            reject_generator(check("git","rev-parse","HEAD",cwd=dest).strip(),Path(d)/"bad-drift")
            check("git","reset","--hard",a.parent,cwd=dest)
            file=dest/"ci/d09/Donor/Courier.swift"
            file.write_bytes(file.read_bytes()+b"\n")
            commit(dest,"reviewed donor drift",str(file.relative_to(dest)))
            reject_generator(check("git","rev-parse","HEAD",cwd=dest).strip(),Path(d)/"bad-donor")
            check("git","reset","--hard",a.parent,cwd=dest)
            file=dest/"DuoReader/PassageSearchView.swift"
            file.write_bytes(file.read_bytes()+b"\n")
            commit(dest,"formal product drift",str(file.relative_to(dest)))
            reject_generator(check("git","rev-parse","HEAD",cwd=dest).strip(),Path(d)/"bad-product")
        finally:
            os.chdir(repo)
        print("PASS: short SHA, existing workflow, in-checkout output, reviewed and formal product drift rejected")


if __name__=="__main__":main()
