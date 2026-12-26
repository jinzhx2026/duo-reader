"""Offline validation of ready-to-run workflow in an isolated local checkout."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile
import yaml
import build_wiring as builder

def check(*args, cwd=None, input=None):
    return sp.check_output(args,cwd=cwd,input=input).decode()

def expect_fail(*args,cwd=None,input=None):
    result=sp.run(args,cwd=cwd,input=input,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    assert result.returncode != 0, args

def test_depth_limits():
    oldest,product=builder.BASELINES
    for count,depth in ((0,128),(126,128),(127,256),(254,256)):
        assert builder.choose_depth({oldest:count,product:0})==depth
    for wrong in ({oldest:255,product:0},{oldest:-1,product:0},{oldest:True,product:0},{oldest:1}):
        try: builder.choose_depth(wrong)
        except RuntimeError: pass
        else: raise AssertionError("invalid ancestry allowed")

def shallow_fetch(source, dest, commit, depth, gate, success):
    # Real shallow Git fetch locally, via file://, no GitHub access.
    dest.mkdir()
    check("git","init","-q",cwd=dest)
    check("git","-c","protocol.file.allow=always","fetch","-q","--no-tags",
          f"--depth={depth}",source.as_uri(),commit,cwd=dest)
    check("git","checkout","-q","--detach","FETCH_HEAD",cwd=dest)
    if success:
        check("bash","-s",cwd=dest,input=("set -euo pipefail\n"+gate).encode())
        check("python3","-B","ci/format-candidates/check_combined.py","--repo",".","--ref","HEAD","--integrated",cwd=dest)
    else:
        expect_fail("bash","-s",cwd=dest,input=("set -euo pipefail\n"+gate).encode())

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent",required=True)
    p.add_argument("--wired",type=Path,required=True)
    p.add_argument("--handoff",action="store_true")
    p.add_argument("--strict-original",action="store_true")
    a=p.parse_args()
    repo=Path.cwd()
    test_depth_limits()
    distances=builder.baseline_distances(a.parent)
    expected_depth=builder.choose_depth(distances)
    workflow=".github/workflows/duo-epub-return-ax-d09.yml"
    runner=builder.RUNNER
    original_runner=builder.ORIGINAL_RUNNER
    with tempfile.TemporaryDirectory(prefix="epub-return-ax-check-") as d:
        dest=Path(d)/"repo"
        check("git","clone","--shared","--no-checkout",str(repo),str(dest))
        check("git","checkout","--detach",a.parent,cwd=dest)
        shutil.copyfile(a.wired/workflow,dest/workflow)
        assert builder.digest((dest/original_runner).read_bytes())==builder.RUN_PRE
        assert builder.digest((dest/runner).read_bytes())==builder.AX_RUN_SHA
        assert builder.derive_runner((dest/original_runner).read_bytes())==(dest/runner).read_bytes()
        if a.handoff:
            with (dest/"HANDOFF_TAKEOVER_273.md").open("ab") as f:
                f.write(b"\nOffline fixture for exact trigger scope.\n")
        check("git","add",workflow,*(["HANDOFF_TAKEOVER_273.md"] if a.handoff else []),cwd=dest)
        check("git","-c","user.name=Offline observer check","-c","user.email=offline@example.invalid",
              "commit","--no-verify","-m","Observe actual EPUB return accessibility without bypass [duo-epub-ax]",cwd=dest)
        y=yaml.safe_load((dest/workflow).read_text())
        assert y["on"]["push"]["paths"]==[workflow]
        guard=y["jobs"]["verify"]["if"]
        assert a.parent in guard and "github.run_attempt == '1'" in guard
        assert y["concurrency"]=={"group":"duo-d09-root-273","cancel-in-progress":False}
        script=y["jobs"]["verify"]["steps"][0]["run"]
        assert script.count(a.parent)==2
        assert "bash "+runner+" --return-ax" in script
        assert "bash "+original_runner not in script
        assert not check("git","diff","--name-only",a.parent,"HEAD","--",runner,original_runner,cwd=dest)
        assert re.findall(r"--depth=(\d+)",script)==[str(expected_depth)]
        assert script.index("# BEGIN PINNED BASELINE ANCESTRY")<script.index("phase=TOOLCHAIN")
        assert script.count("git merge-base --is-ancestor")==len(builder.BASELINES)
        ancestry=script.split("# BEGIN PINNED BASELINE ANCESTRY\n",1)[1].split("# END PINNED BASELINE ANCESTRY",1)[0]
        for baseline, distance in distances.items():
            assert f'git cat-file -e {baseline}^{{commit}}' in ancestry
            assert f'git merge-base --is-ancestor {baseline} HEAD' in ancestry
            assert f'git rev-list --count {baseline}..HEAD)" = "{distance+1}"' in ancestry
        commit=check("git","rev-parse","HEAD",cwd=dest).strip()
        shallow_fetch(dest,Path(d)/"bounded",commit,expected_depth,ancestry,True)
        # Exactly one fewer than the minimum history cannot include the
        # oldest baseline for the current linear history. Ensure it fails.
        shallow_fetch(dest,Path(d)/"too-short",commit,max(distances.values())+1,ancestry,False)
        if max(distances.values())+2>64:
            shallow_fetch(dest,Path(d)/"old-depth64",commit,64,ancestry,False)
        print("PASS: bounded actual shallow fetch has exact baseline ancestors/distances; too-short fetch rejected.")
        template=yaml.safe_load(builder.blob(a.parent,builder.TEMPLATE))
        original=template["jobs"]["verify"]["steps"][0]["run"]
        assert script.split("phase=SEAL",1)[1]==original.split("phase=SEAL",1)[1]
        assert "ci/start-ab/test_boot.py" in script
        assert ("ci/d09_original_gate.py --case "+builder.STRICT_CASE in script)==a.strict_original
        if a.strict_original:
            for name,digest in builder.STRICT_PINS.items():
                assert digest+"  "+name in script
            assert "python3 -I -B ci/test_d09_original_gate.py -v" in script
            native=script.split("|| result=fail\n",1)[1].split("phase=SEAL",1)[0]
            assert native.startswith('if [[ "$result" == pass ]]; then\n')
            assert '>> citation-proof/run.log 2>&1 3>&- || result=fail' in native
            # Exercise the exact shell branch with a stub, never a Mac or native runner.
            proof=Path(d)/"gate-check"
            (proof/"citation-proof").mkdir(parents=True)
            for outcome,code,want in (("pass",0,"pass"),("pass",1,"fail"),("fail",0,"fail")):
                log=proof/"citation-proof/run.log"
                log.write_text("")
                fake=f'python3() {{ echo called; return {code}; }}\n'
                branch=f"set -euo pipefail\nexec 3>&1\nresult={outcome}\n"+fake+native+'echo "$result"\n'
                assert check("bash","-s",cwd=proof,input=branch.encode()).strip()==want
                assert (log.read_text()=="called\n")==(outcome=="pass")
        assert "--return-controls" not in script
        assert script.count("age --encrypt")==1
        assert y["jobs"]["verify"]["steps"][1]["with"]["retention-days"]==1
        gate=script.split("cat > ../inputs <<'END'\n",1)[1].split("printf 'EPUB_AX_REGRESSIONS OK",1)[0]
        check("bash","-n",cwd=dest,input=script.encode())
        check("bash","-n",runner,cwd=dest)
        check("bash","-n",original_runner,cwd=dest)
        # Use the exact generated checksum/diff/test shell rather than a
        # parallel re-implementation. No runner or network command is executed.
        shell="set -euo pipefail\nbase="+a.parent+"\nexec 3>&1\ncat > ../inputs <<'END'\n"+gate
        output=check("bash","-s",cwd=dest,input=shell.encode())
        assert "ci/epub-return-controls/observe.py: OK" in output
        assert original_runner+": OK" in output
        assert runner+": OK" in output
        assert builder.digest((dest/original_runner).read_bytes())==builder.RUN_PRE
        assert not check("git","status","--short","--untracked-files=all",cwd=dest)
        check("python3","-B","ci/format-candidates/check_combined.py","--repo",".","--ref","HEAD","--integrated",cwd=dest)
        print("PASS: ready workflow YAML/bash, exact parent/commit scope, all input pins, offline test suites, unchanged seal and clean integrated product.")
        # Confirm scope gate rejects an unrelated modification in a new commit,
        # and file hash pin does not accept modified observer bytes.
        with (dest/"README.md").open("ab") as f:
            f.write(b"\nunrelated fixture\n")
        check("git","add","README.md",cwd=dest)
        check("git","-c","user.name=Offline observer check","-c","user.email=offline@example.invalid","commit","--no-verify","-m","unrelated fixture",cwd=dest)
        # Scope fails before any unpinned file or native command can execute.
        if sp.run(["bash","-s"],cwd=dest,input=shell.encode(),stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode == 0:
            raise AssertionError("unrelated trigger commit passed")
        print("PASS: unrelated commit rejected by exact scope.")

if __name__=="__main__":
    main()
