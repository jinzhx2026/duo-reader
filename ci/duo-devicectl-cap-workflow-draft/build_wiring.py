"""Emit one dormant exact-parent stage-0 workflow outside the checkout."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess

WORKFLOW=".github/workflows/duo-devicectl-capability-d09.yml"
MESSAGE="Discover exact Duo CoreDevice recording capability read-only [duo-devicectl-capability]"
RECIPIENT="age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg"
ARTIFACT="d09-duo-devicectl-capability-${{ github.run_id }}"
PROBE_BASE="c8512515206968fec9a78eb79cc1dc2681dd0773"
PRODUCT_BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
COMBINED_BASE="de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
BASELINES=(PROBE_BASE,PRODUCT_BASE,COMBINED_BASE)
PRODUCT=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
HOST="ci/duo-devicectl-cap-workflow-draft"
PROBE="ci/duo-devicectl-cap-probe-draft"
REVIEWED={
    PROBE+"/README.md":"0ababc9b40c087682db7ae6d9816428ba9897669e3e977ded95e0b513eb07169",
    PROBE+"/probe.py":"c70e70dcb4bdb7a7d79af56cf79ebb4ef83625ac4c73b1855c8966572e475e89",
    PROBE+"/test_probe.py":"cc7bd33f0c5a9518769cf03178c23fa99e5747d9ac28932a80155435346d5128",
    HOST+"/host.py":"af392f255ac1a35d4a8da27dc58b41367b5338b4626b49e616fcad73f7f50316",
    HOST+"/test_host.py":"93e691e5ae341b9ed760021346e7d3651dbe832837deb0418b4bfa0291725848",
    "ci/start-ab/ab.py":"9ef230388f639d7848dc84549657d912d321436a3cb554b559e4aa3132c245a2",
    "ci/d09/seal.py":"906db615efd5539be3cdadcc06d4ed0aaf20ba6c472e7eba0fba4d5b719d3b4f",
    "ci/receipt/verify.py":"3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1",
}
def git(*args):return subprocess.check_output(["git",*args])
def blob(ref,path):return git("show",f"{ref}:{path}")
def digest(raw):return hashlib.sha256(raw).hexdigest()
def fetch_depth(distances):
    if not distances or any(type(n) is not int or n<1 for n in distances):raise RuntimeError("invalid baseline distances")
    for depth in (128,256):
        if max(distances)<depth:return depth
    raise RuntimeError("baseline outside bounded fetch")
def ancestor_plan(parent):
    chain=git("rev-list","--first-parent","--max-count=256",parent).decode().splitlines()
    distances={}
    for b in BASELINES:
        if b not in chain:raise RuntimeError("exact required baseline absent or too deep")
        n=chain.index(b)
        if git("rev-parse","--verify",f"{parent}~{n}").decode().strip()!=b:raise RuntimeError("exact ancestry mismatch")
        git("merge-base","--is-ancestor",b,parent)
        distances[b]=n+1
    return fetch_depth(list(distances.values())),distances
def tree_files(ref,paths):
    result=[]
    for line in git("ls-tree","-r",ref,"--",*paths).decode().splitlines():
        mode,kind,rest=line.split(" ",2);_,path=rest.split("\t",1)
        if mode not in ("100644","100755") or kind!="blob" or not re.fullmatch("[A-Za-z0-9_/.-]+",path):
            raise RuntimeError("unsafe support path")
        result.append(path)
    return result

TEMPLATE=r'''name: D09 Duo CoreDevice capability read-only discovery (not a product pass)
'on':
  push:
    branches: [codex/shelf-atlas-273]
    paths: [@WORKFLOW@]
permissions: {}
concurrency:
  group: duo-d09-root-273
  cancel-in-progress: false
jobs:
  verify:
    if: >-
      github.repository == 'jinzhx2026/duo-reader' && github.event.repository.private == false &&
      github.ref == 'refs/heads/codex/shelf-atlas-273' && github.run_attempt == '1' &&
      github.event.before == '@PARENT@' &&
      github.event.head_commit.message == '@MESSAGE@'
    runs-on: xcode-27
    timeout-minutes: 18
    steps:
      - name: Read-only diagnostic and encrypt fail receipt
        env:
          RECIPIENT: @RECIPIENT@
        shell: bash
        run: |
          set +x
          set -euo pipefail
          umask 077
          exec 3>&1
          exec >/dev/null 2>&1
          phase=INPUTS
          trap 'printf "%s FAIL\n" "$phase" >&3' ERR
          test -z "${RUNNER_DEBUG:-}"
          temp=$(mktemp -d "$RUNNER_TEMP/d09.XXXXXXXX")
          trap 'cd /; rm -rf -- "$temp"' EXIT
          cd "$temp"
          mkdir -m 700 "$RUNNER_TEMP/d09-transfer"
          export GIT_TERMINAL_PROMPT=0
          git init -q repo
          cd repo
          git -c credential.helper= fetch -q --no-tags --depth=@DEPTH@ https://github.com/jinzhx2026/duo-reader.git "$GITHUB_SHA"
          git checkout -q --detach FETCH_HEAD
          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
          base=@PARENT@
          test "$(git show -s --format=%P HEAD)" = "@PARENT@"
@ANCESTRY@
          cat > ../inputs <<'END'
@PINS@
          END
          printf '%s\n' @WORKFLOW@ > ../allow
          git diff --name-only "$base" HEAD | LC_ALL=C sort | cmp - ../allow
          test "$(git diff --name-only --diff-filter=A "$base" HEAD)" = "@WORKFLOW@"
          test -z "$(git diff --name-only --diff-filter=DRT "$base" HEAD)"
          git diff --quiet @PRODUCT_BASE@ HEAD -- DuoReader Config Share DuoReaderUITests project.yml
@TREES@
          shasum -a 256 -c ../inputs
          test -z "$(find @SUPPORT_DIRS@ -type l -print)"
          python3 -I -B -m unittest discover -s @PROBE@ -v 3>&-
          python3 -I -B -m unittest discover -s @HOST@ -p test_host.py -v 3>&-
          test -z "$(git status --short --untracked-files=all)"
          printf 'STAGE0_SYNTHETIC_GATES_OK\n' >&3
          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
          phase=ENCRYPTOR
          curl --fail --silent --location --proto '=https' --proto-redir '=https' --max-time 90 \
            https://github.com/FiloSottile/age/releases/download/v1.3.1/age-v1.3.1-darwin-arm64.tar.gz -o ../age.tgz
          echo '01120ea2cbf0463d4c6bd767f99f3271bbed1cdc8a9aa718a76ba1fe4f01998b  ../age.tgz' | shasum -a 256 -c -
          tar -C .. -xzf ../age.tgz age/age
          test "$(../age/age --version)" = v1.3.1
          phase=CAPABILITY_STAGE0
          host_rc=0
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 \
            USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 \
            python3 -I -B @HOST@/host.py 3>&- || host_rc=$?
          # No successful product receipt is possible. Preserve allowed partial
          # diagnostics even if the host unexpectedly exits before its finalizer.
          python3 -I -B - "$host_rc" 3>&- <<'CAPTURE_DIAGNOSTIC'
          import json,os,pathlib,stat,sys
          root=pathlib.Path("citation-proof")
          if not root.exists() and not root.is_symlink():root.mkdir(mode=0o700)
          assert root.is_dir() and not root.is_symlink()
          allowed={"checks.json","run.log","toolchain.txt"}
          assert {p.name for p in root.iterdir()}<=allowed
          for path in root.iterdir():
              info=path.lstat()
              assert stat.S_ISREG(info.st_mode) and info.st_nlink==1 and 0<info.st_size<=32<<20
          if not (root/"checks.json").exists():
              with (root/"checks.json").open("x") as stream:
                  json.dump({"kind":"duo-devicectl-capability-readonly","orchestratorExit":int(sys.argv[1]),
                             "stage":"host-interrupted","fullEvidencePass":False,
                             "recordingAttempted":False,"cleanupConfirmed":None},stream)
          if not (root/"run.log").exists():
              with (root/"run.log").open("x") as stream:stream.write("Stage-0 host diagnostics missing; cleanup unconfirmed.\n")
          CAPTURE_DIAGNOSTIC
          phase=SEAL
          python3 -I -B ci/d09/seal.py fail "$GITHUB_RUN_ID" "$GITHUB_SHA" 3>&- | \
            ../age/age --encrypt --recipient "$RECIPIENT" -o ../private.age 3>&-
          test -s ../private.age
          test -f ../private.age && test ! -L ../private.age || exit 1
          mv ../private.age "$RUNNER_TEMP/d09-transfer/object.age"
          printf 'SEALED %s\n' "$(shasum -a 256 "$RUNNER_TEMP/d09-transfer/object.age" | cut -d' ' -f1)" >&3
          printf 'CAPABILITY_STAGE0_BLOCKED_NOT_PRODUCT_PASS\n' >&3
      - name: Transfer one diagnostic ciphertext
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9
        with:
          name: @ARTIFACT@
          path: ${{ runner.temp }}/d09-transfer/object.age
          retention-days: 1
          compression-level: 0
          if-no-files-found: error
      - name: Preserve intentionally blocked diagnostic outcome
        shell: bash
        run: exit 1
'''
def build(parent,out):
    if not re.fullmatch("[0-9a-f]{40}",parent) or git("rev-parse",parent).decode().strip()!=parent:
        raise RuntimeError("exact full parent SHA required")
    depth,distances=ancestor_plan(parent)
    if git("ls-tree",parent,"--",WORKFLOW):raise RuntimeError("workflow already exists")
    if git("diff","--name-only",PRODUCT_BASE,parent,"--",*PRODUCT):raise RuntimeError("formal product drift")
    for path,expected in REVIEWED.items():
        if digest(blob(parent,path))!=expected:raise RuntimeError("reviewed support drift: "+path)
    files=tree_files(parent,(PROBE,HOST,*REVIEWED))
    if not set(REVIEWED)<=set(files):raise RuntimeError("missing support input")
    pins="\n".join("          "+digest(blob(parent,path))+"  "+path for path in sorted(set(files)))
    ancestry="\n".join(line for b,n in distances.items() for line in (
        f'          test "$(git rev-parse --verify HEAD~{n})" = "{b}"',
        f"          git merge-base --is-ancestor {b} HEAD"))
    trees="\n".join('          test "$(git rev-parse HEAD:'+p+')" = "'+git("rev-parse",parent+":"+p).decode().strip()+'"' for p in PRODUCT)
    vals=dict(WORKFLOW=WORKFLOW,MESSAGE=MESSAGE,PARENT=parent,RECIPIENT=RECIPIENT,ARTIFACT=ARTIFACT,
              DEPTH=str(depth),ANCESTRY=ancestry,PINS=pins,PRODUCT_BASE=PRODUCT_BASE,TREES=trees,
              SUPPORT_DIRS=" ".join((PROBE,HOST,"ci/start-ab/ab.py","ci/d09/seal.py","ci/receipt/verify.py")),
              PROBE=PROBE,HOST=HOST)
    wf=TEMPLATE
    for name,value in vals.items():wf=wf.replace("@"+name+"@",value)
    if re.search("@[A-Z_]+@",wf):raise RuntimeError("unresolved template")
    out=out.resolve();repo=Path(git("rev-parse","--show-toplevel").decode().strip()).resolve()
    if out==repo or repo in out.parents:raise RuntimeError("output must be outside repo")
    target=out/WORKFLOW
    for p in (out/".github",out/".github/workflows"):
        if p.is_symlink():raise RuntimeError("unsafe output")
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open("x") as f:f.write(wf)
    print("parent",parent,"depth",depth,"distances",distances,"workflow",digest(wf.encode()))
    return target
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--parent",required=True);p.add_argument("--out",required=True,type=Path)
    a=p.parse_args();build(a.parent,a.out)
