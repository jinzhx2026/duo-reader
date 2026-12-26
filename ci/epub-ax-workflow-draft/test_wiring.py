"""Offline validation of ready-to-run workflow in an isolated local checkout."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile
import yaml

def check(*args, cwd=None, input=None):
    return sp.check_output(args,cwd=cwd,input=input).decode()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent",required=True)
    p.add_argument("--wired",type=Path,required=True)
    p.add_argument("--handoff",action="store_true")
    a=p.parse_args()
    repo=Path.cwd()
    workflow=".github/workflows/duo-epub-return-ax-d09.yml"
    runner="ci/epub-d09/run.sh"
    with tempfile.TemporaryDirectory(prefix="epub-return-ax-check-") as d:
        dest=Path(d)/"repo"
        check("git","clone","--shared","--no-checkout",str(repo),str(dest))
        check("git","checkout","--detach",a.parent,cwd=dest)
        for n in (workflow,runner):
            shutil.copyfile(a.wired/n,dest/n)
        if a.handoff:
            with (dest/"HANDOFF_TAKEOVER_273.md").open("ab") as f:
                f.write(b"\nOffline fixture for exact trigger scope.\n")
        check("git","add",workflow,runner,*(["HANDOFF_TAKEOVER_273.md"] if a.handoff else []),cwd=dest)
        check("git","-c","user.name=Offline observer check","-c","user.email=offline@example.invalid",
              "commit","--no-verify","-m","Observe actual EPUB return accessibility without bypass [duo-epub-ax]",cwd=dest)
        y=yaml.safe_load((dest/workflow).read_text())
        assert y["on"]["push"]["paths"]==[workflow]
        guard=y["jobs"]["verify"]["if"]
        assert a.parent in guard and "github.run_attempt == '1'" in guard
        assert y["concurrency"]=={"group":"duo-d09-root-273","cancel-in-progress":False}
        script=y["jobs"]["verify"]["steps"][0]["run"]
        assert script.count(a.parent)==2
        assert "ci/epub-d09/run.sh --return-ax" in script
        assert "--return-controls" not in script
        assert script.count("age --encrypt")==1
        assert y["jobs"]["verify"]["steps"][1]["with"]["retention-days"]==1
        gate=script.split("cat > ../inputs <<'END'\n",1)[1].split("printf 'EPUB_AX_REGRESSIONS OK",1)[0]
        check("bash","-n",cwd=dest,input=script.encode())
        check("bash","-n",runner,cwd=dest)
        # Use the exact generated checksum/diff/test shell rather than a
        # parallel re-implementation. No runner or network command is executed.
        shell="set -euo pipefail\nbase="+a.parent+"\nexec 3>&1\ncat > ../inputs <<'END'\n"+gate
        output=check("bash","-s",cwd=dest,input=shell.encode())
        assert "ci/epub-return-controls/observe.py: OK" in output
        assert "ci/epub-d09/run.sh: OK" in output
        assert not check("git","status","--short","--untracked-files=all",cwd=dest)
        check("python3","-B","ci/format-candidates/check_combined.py","--repo",".","--ref","HEAD","--integrated",cwd=dest)
        print("PASS: ready workflow YAML/bash, exact parent/commit scope, all input pins, 4 offline test suites, clean integrated product.")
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
