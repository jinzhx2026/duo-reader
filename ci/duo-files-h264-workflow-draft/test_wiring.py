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
    check("git","-c","user.name=Offline Duo H264 wiring check","-c","user.email=offline@example.invalid",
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
    with tempfile.TemporaryDirectory(prefix="duo-h264-wire-test-") as d:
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
        assert script.count(a.parent)==2 and "bash ci/duo-files-h264-draft/run.sh 3>&-" in script
        assert script.count("--depth=")==1 and f"--depth={depth}" in script
        for baseline,distance in distances.items():
            assert f'test "$(git rev-parse --verify HEAD~{distance})" = "{baseline}"' in script
            assert f"git merge-base --is-ancestor {baseline} HEAD" in script
        runner=script.index("bash ci/duo-files-h264-draft/run.sh 3>&-")
        sample_gate=script.index("phase=ORIGINAL_SAMPLE_GATE")
        seal=script.index("phase=SEAL")
        assert runner<sample_gate<seal
        sample_block=script[sample_gate:seal]
        assert 'if [[ "$result" == pass ]]; then' in sample_block
        assert "closed.validate()" in sample_block and "|| result=fail" in sample_block
        assert "exact two original movies required" in sample_block and "reader readiness/selection marks" in sample_block
        assert w.CASE in sample_block and all(name in sample_block for name in w.ORIGINALS)
        assert "python3 -I -B -m unittest discover -s ci/duo-files-picker-draft -v 3>&-" in script
        assert "python3 -I -B -m unittest discover -s ci/duo-files-h264-draft -v 3>&-" in script
        assert w.EXPERIMENT in sample_block and "exact H264 prepared source drift" in sample_block
        assert "captureCodec" in sample_block and "captureExperiment" in sample_block
        assert w.PREPARED_TEST_SHA in script
        assert "DUO_AUTHENTIC_RECEIPT=" in script
        assert script.count("age --encrypt")==1 and 'exec >/dev/null 2>&1' in script
        assert 'ci/d09/seal.py "$result" "$GITHUB_RUN_ID" "$GITHUB_SHA" 3>&-' in script
        assert "transition_host.py seal" not in script
        assert '../age/age --encrypt --recipient "$RECIPIENT" -o ../private.age' in script
        assert steps[1]["uses"]=="actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9"
        assert steps[1]["with"]=={"name":w.ARTIFACT,"path":"${{ runner.temp }}/d09-transfer/object.age",
            "retention-days":1,"compression-level":0,"if-no-files-found":"error"}
        check("bash","-n",cwd=dest,input=script.encode())
        check("bash","-n","ci/duo-files-h264-draft/run.sh",cwd=dest)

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
        assert "DUO_PICKER_H264_REGRESSIONS_OK" in output and "CANDIDATE OK" in output
        assert not check("git","status","--short","--untracked-files=all",cwd=dest)
        print("PASS: actual depth",depth,"shallow pre-toolchain; exact parent/baseline distances, single scope, pinned gate and host tests")

        # Exercise exact generated after-success gate in a separate
        # disposable H264-prepared clone. No native UI or encoder.
        prepared=Path(d)/"prepared"
        check("git","clone","--shared","--no-checkout",str(dest),str(prepared))
        check("git","checkout","--detach",exact,cwd=prepared)
        check("python3","-I","-B","ci/duo-files-h264-draft/h264_prepare.py","prepare",cwd=prepared)
        proof=prepared/"citation-proof"
        def picker_fixture():
            if proof.exists():shutil.rmtree(proof)
            proof.mkdir()
            check("python3","-I","-B","-",cwd=prepared,input=br"""import json,sys
from pathlib import Path
sys.path.insert(0,"ci/duo-files-d09")
import duo_files as closed
from test_duo_files import ReceiptTests
from test_sample_table import make_fixture
fixture=ReceiptTests()
fixture.path=Path("citation-proof")
fixture.generic_fixture()
root=fixture.path
phone=json.loads((root/"phone.json").read_text())
phone.update(captureCodec="h264",captureExperiment="duo-picker-h264-v1")
(root/"phone.json").write_text(json.dumps(phone))
events=[json.loads(line) for line in (root/"clips.jsonl").read_text().splitlines()]
for name in closed.d09.CLIPS:
    movie=root/(name+".mp4")
    make_fixture(movie,[0,.25,.5],closed.PIXELS,codec=b"avc1")
    for event in events:
        if event["clip"]!=name:continue
        if event["phase"]=="request":event["codec"]="h264"
        if event["phase"]=="stop":event["size"]=movie.stat().st_size
        if event["phase"]=="original":event["sha256"]=closed.d09.movie_digest(movie)
(root/"clips.jsonl").write_text("\n".join(json.dumps(row) for row in events))
log=root/"run.log"
body=log.read_text().replace("D09 original-text 51.0",
    "D09 picker root and exact file readiness reader initial-load 12.5\n"
    "D09 reader-root 46.0\nD09 reader-select 47.0\nD09 reader-returned 50.0\nD09 original-text 51.0")
log.write_text(body)
""")
        def sample_result(result):
            case_shell="set -euo pipefail\nexec 3>&1\nresult="+result+"\n"+sample_block+'\nprintf "%s" "$result"\n'
            return check("bash","-s",cwd=prepared,input=case_shell.encode())
        picker_fixture();assert sample_result("pass")=="pass"
        # Exact phone experiment and exact prepared source identities bind
        # both original codec and the previously successful native UI.
        picker_fixture();phone=proof/"phone.json"
        import json
        obj=json.loads(phone.read_text());obj["captureCodec"]="hevc";phone.write_text(json.dumps(obj))
        assert sample_result("pass")=="fail"
        assert "wrong original H264 experiment" in (proof/"run.log").read_text()
        picker_fixture();decoder=prepared/"ci/phone_decode.swift";original=decoder.read_bytes()
        decoder.write_bytes(original+b"\n")
        assert sample_result("pass")=="fail"
        assert "exact H264 prepared source drift" in (proof/"run.log").read_text()
        decoder.write_bytes(original)
        picker_fixture();(proof/"unexpected.mp4").write_bytes(b"synthetic extra")
        assert sample_result("pass")=="fail"
        picker_fixture();log=proof/"run.log"
        log.write_text(log.read_text().replace("D09 picker root and exact file readiness reader initial-load 12.5","missing actual reader readiness"))
        assert sample_result("pass")=="fail"
        assert "missing exact native reader readiness/selection marks" in log.read_text()
        # Recompute synthetic hashes: wrong codec or duplicate raw PTS
        # MUST fail the original table gate rather than stale digest gate.
        mutate=br"""import json,sys
from pathlib import Path
sys.path.insert(0,"ci/duo-files-d09")
import duo_files as closed
from test_sample_table import make_fixture
root=Path("citation-proof")
name=sys.argv[1].removesuffix(".mp4")
mode=sys.argv[2]
movie=root/(name+".mp4")
rows=(root/"pts.txt").read_text().splitlines()
pts=[float(line.split()[2]) for line in rows if line.startswith(name+" ")]
make_fixture(movie,pts+[pts[-1]] if mode=="duplicate" else pts,closed.PIXELS,
             codec=b"avc1" if mode=="duplicate" else b"hvc1")
digest=closed.d09.movie_digest(movie)
events=[json.loads(line) for line in (root/"clips.jsonl").read_text().splitlines()]
for row in events:
    if row["clip"]==name:
        if row["phase"]=="stop":row["size"]=movie.stat().st_size
        if row["phase"]=="original":row["sha256"]=digest
(root/"clips.jsonl").write_text("\n".join(json.dumps(row) for row in events))
"""
        for name in w.ORIGINALS:
            for mode,reason in (("duplicate","duplicate original encoded presentation timestamps"),
                                ("hevc","expected H264 original, not HEVC")):
                picker_fixture()
                check("python3","-I","-B","-",name,mode,cwd=prepared,input=mutate)
                assert sample_result("pass")=="fail",(name,mode)
                assert reason in (proof/"run.log").read_text(),(name,mode)
        shutil.rmtree(proof)
        assert sample_result("fail")=="fail" and not proof.exists()
        print("PASS: exact H264 post-native gate rejects wrong prepared source/experiment, missing reader evidence, extra originals, HEVC substitution and duplicate raw PTS in both originals; failed native remains fail")

        # A dirty reviewed test/donor or plaintext-looking transfer path must
        # never substitute for the generated inputs and ciphertext gate.
        for path in ("ci/duo-files-h264-draft/h264_prepare.py","ci/duo-files-h264-draft/run.sh","ci/duo-files-picker-draft/picker_prepare.py",
                     "ci/d09/Donor/Courier.swift","ci/original_sample_table.py","ci/receipt/verify.py"):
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
        print("PASS: pinned H264/picker/runner/donor/parser/receipt drift, wrong parent, wrong ancestry/depth and extra activation path rejected")

        # Test generator's structural fail-closed prerequisites in the local
        # clone, not any remote repo.
        import os
        os.chdir(dest)
        try:
            reject_generator(a.parent[:12],Path(d)/"bad-short")
            reject_generator(exact,Path(d)/"bad-existing")
            reject_generator(a.parent,dest/"bad-in-checkout")
            check("git","reset","--hard",a.parent,cwd=dest)
            file=dest/"ci/duo-files-h264-draft/h264_prepare.py"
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
