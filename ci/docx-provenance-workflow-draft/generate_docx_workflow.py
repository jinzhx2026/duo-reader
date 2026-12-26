#!/usr/bin/env python3
"""Dormant exact-parent DOCX provenance workflow generator; stdout only."""
import argparse, ast, hashlib, re, subprocess, sys
from pathlib import Path
BASELINE="db3348f9f28eca09e8e76bb3f675fce88012f8d1"
# This already-reviewed ancestor has the pre-sample-gate native tree.
# Activation requires the exact reviewed *post* tree below, not any
# dynamic hash from the caller's parent. Unrelated later commits allowed.
NATIVE_PRE="040000 tree 1dcd9c2d5360d53e53dc4bdc2604c82aebe705f5"
NATIVE_SCOPE="ci/docx-provenance-native"
FORMAL="1cede001a6f0767e31b81f4980e47b206ff31c60"
COMBINED="de2f9c57f752ec1bc0b961b2becc6a8107b866e5"
PATH=".github/workflows/duo-docx-provenance-native.yml"
MESSAGE="Verify exact DOCX provenance Files search tamper restore on iPhone 17 [duo-docx-provenance-native]"
RECIPIENT="age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg"
PRODUCT=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
SUPPORT=("ci/docx-provenance-native","ci/docx-provenance-draft","ci/docx-d09","ci/docx-sdk273",
         "ci/d09","ci/receipt","ci/format-candidates","ci/epub-d09","ci/start-ab",
         "ci/record_phone_layout.py","ci/record_shelf76.py","ci/record_duo.py","ci/compile_inner_ticks.py","ci/phone_decode.swift","ci/original_sample_table.py")
TREES={
"Config":"040000 tree 31635d163fc451855eac1e77326705614c9f8878",
"DuoReader":"040000 tree 8ea0ffc25fa892ca1a5c6b058884e0c1a1123d77",
"DuoReaderUITests":"040000 tree 94ea71ebeeb7c80da0c5053796b2222889d59a48",
"Share":"040000 tree 61fabad13dfece066b15583141b9cd2165f5cc26",
"project.yml":"100644 blob 47d92dcd7ac9ba7f3fd97ba1743bf7adc9cdec94",
"ci/docx-provenance-native":"040000 tree 30acc0d24c0854f4c59587f58dc885022e113806",
"ci/docx-provenance-draft":"040000 tree 680a5855ec2c5b600cc40d8727d1f5f9d9c8e408",
"ci/docx-d09":"040000 tree 4d97638cec84f26758c46ec323299c7f101417e2",
"ci/docx-sdk273":"040000 tree 4abacf844653ee947aa0bdbf7487e3b40e7c4cad",
"ci/d09":"040000 tree 74b0acbe30994845be0ed1e630e76830f85a459e",
"ci/receipt":"040000 tree 25bbed9e6daca4c6011e834c9915c7b62dd4782b",
"ci/format-candidates":"040000 tree d778120763098a908272064a19fada28c04c5e3d",
"ci/epub-d09":"040000 tree 7a0d0f59686ac1ba4b60576e810dda5e9ed005a3",
"ci/start-ab":"040000 tree 3d3b8a8f367b1ed2afb4c21d0d546757c4bf87fe",
"ci/record_phone_layout.py":"100644 blob e10ad1c1163310e4a22a5847fb48140349be2ba1",
"ci/record_shelf76.py":"100644 blob 20f2c5a6b995672ef16714f24739707740ab85f4",
"ci/record_duo.py":"100644 blob a293623ded4bd53fc49910a5a85d580b5f0ad421",
"ci/compile_inner_ticks.py":"100644 blob 105c2cbfe901b17bc664a775c06034564138adb3",
"ci/phone_decode.swift":"100644 blob 7aab77b2a2459fe52e7150c305a8b7f1f5dc1d71",
"ci/original_sample_table.py":"100644 blob 15f11a9d90d0db8462da53bedcf46920baa53c87",
}
CRITICAL={
"ci/docx-provenance-native/private-run.sh":"8f148c37947bdaa29e17d2dccb3db3e0b9801c9392eb56f4df85c42413400f96",
"ci/docx-provenance-native/receipt.py":"8519c9333ed97feec9a3b4d169fd5433933465f1f878c4dd3687ff59118f0523",
"ci/docx-provenance-native/Decode.swift":"c8b5af3ebc4ca333004c11a453df09c0cbbd2bab950feb0ad80c646a438cc890",
"ci/original_sample_table.py":"85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
"ci/docx-provenance-draft/provenance.patch":"9d251c8ac7ae28e4ae95743e9431ddee8648162533ab45bcda7cc03420aa852c",
"ci/receipt/verify.py":"3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1",
"ci/d09/seal.py":"906db615efd5539be3cdadcc06d4ed0aaf20ba6c472e7eba0fba4d5b719d3b4f",
}
ALLOW={"01-provenance.mp4","run.log","toolchain.txt","phone.json","displays.txt","clips.jsonl",
       "stages.jsonl","summary.json","pts.txt","cleanup.json","recorder.log"}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*args):
    return subprocess.check_output(["git","-C",str(repo),*args],timeout=60)
def exact(x):require(re.fullmatch("[0-9a-f]{40}",x) is not None,"exact full SHA required")
def digest(raw):return hashlib.sha256(raw).hexdigest()
def entry(repo,ref,path):return git(repo,"ls-tree",ref,"--",path).decode().strip()
def blob(repo,ref,path):return git(repo,"show",ref+":"+path)
def members(raw,key):
    for node in ast.parse(raw.decode()).body:
        if isinstance(node,ast.Assign) and any(isinstance(x,ast.Name) and x.id==key for x in node.targets):
            return set(ast.literal_eval(node.value))
    raise ValueError("allowlist missing: "+key)
def validate_parent(repo,parent):
    exact(parent)
    require(git(repo,"rev-parse","--verify",parent+"^{commit}").decode().strip()==parent,"not exact commit")
    for ancestor in (BASELINE,FORMAL,COMBINED):git(repo,"merge-base","--is-ancestor",ancestor,parent)
    require(int(git(repo,"rev-list","--count",COMBINED+".."+parent))<120,"checkout depth insufficient")
    require(set(TREES)==set(PRODUCT+SUPPORT),"scope pin mismatch")
    for p,meta in TREES.items():
        expected=meta+"\t"+p
        pre=(NATIVE_PRE if p==NATIVE_SCOPE else meta)+"\t"+p
        require(entry(repo,BASELINE,p)==pre and entry(repo,parent,p)==expected,"reviewed input drift: "+p)
    require(not git(repo,"diff","--name-only",FORMAL,parent,"--",*PRODUCT),"formal product drift")
    for p,h in CRITICAL.items():require(digest(blob(repo,parent,p))==h,"critical SHA drift: "+p)
    wrap=blob(repo,parent,"ci/docx-provenance-native/private-run.sh").decode()
    require(re.findall(r"^recipient=(.*)$",wrap,re.M)==[RECIPIENT] and "age1qjs" not in wrap,"public recipient drift")
    require(members(blob(repo,parent,"ci/docx-provenance-native/receipt.py"),"ALLOWED")==ALLOW
        ==members(blob(repo,parent,"ci/receipt/verify.py"),"DOCX_PROVENANCE"),"receipt allowlist drift")
    require('"docx-provenance": DOCX_PROVENANCE' in blob(repo,parent,"ci/receipt/verify.py").decode(),"missing explicit receipt kind")
    require('raw_table.verify(out/"01-provenance.mp4",stamps,phone["pixels"],hevc=True)' in
            blob(repo,parent,"ci/docx-provenance-native/receipt.py").decode(),"missing exact original sample gate")
def pins(repo,parent):
    rows=[]
    for item in git(repo,"ls-tree","-r",parent,"--",*SUPPORT).decode().splitlines():
        meta,p=item.split("\t")
        require(meta.startswith(("100644 blob ","100755 blob ")) and re.fullmatch(r"[A-Za-z0-9_./-]+",p),"unsafe support tree")
        rows.append(digest(blob(repo,parent,p))+"  "+p)
    return rows
def status(repo,parent):
    old=entry(repo,parent,PATH)
    if not old:return "A"
    require(old.startswith("100644 blob "),"unsafe existing workflow")
    return "M"
def render(repo,parent):
    validate_parent(repo,parent)
    # Literal shell body with only reviewed git-tree pins and validated parent substituted.
    top=f"""name: D09 actual DOCX provenance search and restore on iPhone 17
'on':
  push:
    branches: [codex/shelf-atlas-273]
    paths: [{PATH}]
permissions: {{}}
concurrency:
  group: duo-d09-root-273
  cancel-in-progress: false
jobs:
  verify:
    if: >-
      github.repository == 'jinzhx2026/duo-reader' && github.event.repository.private == false &&
      github.ref == 'refs/heads/codex/shelf-atlas-273' && github.run_attempt == '1' &&
      github.event.before == '{parent}' &&
      github.event.head_commit.message == '{MESSAGE}'
    runs-on: xcode-27
    timeout-minutes: 75
    steps:
      - name: Verify and encrypt DOCX provenance diagnostic
        shell: bash
        run: |
"""
    shell=r"""set +x
set -euo pipefail
umask 077
exec 3>&1
exec >/dev/null 2>&1
phase=INPUTS
trap 'printf "%s FAIL\n" "$phase" >&3' ERR
test -z "${RUNNER_DEBUG:-}"
runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"
temp="$(mktemp -d "$runner_temp/docx-provenance.XXXXXXXX")"
trap 'cd /; rm -rf -- "$temp"' EXIT
cd "$temp"
mkdir -m 700 "$runner_temp/d09-transfer"
export GIT_TERMINAL_PROMPT=0
git init -q repo
cd repo
git -c credential.helper= fetch -q --no-tags --depth=128 https://github.com/jinzhx2026/duo-reader.git "$GITHUB_SHA"
git checkout -q --detach FETCH_HEAD
test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
base=__PARENT__
test "$(git show -s --format=%P HEAD)" = "$base"
test "$(git show -s --format=%B HEAD)" = '__MESSAGE__'
test "$(git diff --no-renames --name-status "$base" HEAD --)" = "$(printf '%s\t%s' __STATUS__ __PATH__)"
test "$(git ls-tree HEAD -- __PATH__ | cut -d' ' -f1)" = 100644
git diff --quiet __FORMAL__ HEAD -- __PRODUCT__
git merge-base --is-ancestor __BASELINE__ HEAD
git merge-base --is-ancestor __COMBINED__ HEAD
cat > ../trees <<'TREE_PINS'
__TREES__
TREE_PINS
git ls-tree HEAD -- __SCOPE__ | LC_ALL=C sort -k4,4 | cmp - ../trees
cat > ../inputs <<'INPUTS'
__PINS__
INPUTS
shasum -a 256 -c ../inputs
test -z "$(find ci/docx-provenance-native ci/docx-provenance-draft ci/docx-d09 ci/docx-sdk273 ci/d09 ci/receipt ci/format-candidates ci/epub-d09 ci/start-ab -type l -print)"
test "$(grep '^recipient=' ci/docx-provenance-native/private-run.sh)" = 'recipient=__RECIPIENT__'
python3 -I -B -m unittest discover -s ci/docx-provenance-native -q 3>&-
python3 -I -B -m unittest discover -s ci/receipt -q 3>&-
python3 -I -B -m unittest discover -s ci/d09 -q 3>&-
python3 -I -B -m unittest discover -s ci/format-candidates -q 3>&-
printf 'DOCX_PROVENANCE_REGRESSIONS OK\n' >&3
phase=CANDIDATE
python3 -B ci/format-candidates/check_combined.py --repo . --ref "$GITHUB_SHA" --integrated 3>&-
python3 -B ci/docx-provenance-draft/verify.py 3>&-
git apply --check --whitespace=error ci/docx-provenance-draft/provenance.patch
git diff --quiet
test -z "$(git status --short --untracked-files=all)"
printf 'CANDIDATE OK\n' >&3
export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
if [[ ! -d "$DEVELOPER_DIR" ]]; then
  export DEVELOPER_DIR=/Applications/Xcode-27.3.app/Contents/Developer
fi
phase=TOOLCHAIN
python3 -I -B - 3>&- <<'PY_TOOLCHAIN'
import sys
sys.path.insert(0, "ci")
import compile_inner_ticks as c
c.xcode()
c.metal()
c.generator_fetch()
c.generator_install()
PY_TOOLCHAIN
printf 'TOOLCHAIN OK\n' >&3
phase=RUNTIME
python3 -I -B - 3>&- <<'PY_RUNTIME'
import json, subprocess as sp
def available():
    raw=sp.check_output(['xcrun','simctl','list','runtimes','-j'],timeout=75)
    return any(x['identifier']=='com.apple.CoreSimulator.SimRuntime.iOS-27-3' and
               x['version']=='27.3' and x.get('isAvailable') is True
               for x in json.loads(raw)['runtimes'])
if not available():
    sp.run(['xcodebuild','-downloadPlatform','iOS','-buildVersion','27.3'],check=True,timeout=540)
if not available():
    raise SystemExit(1)
PY_RUNTIME
printf 'RUNTIME OK\n' >&3
phase=ENCRYPTOR
curl --fail --silent --location --proto '=https' --proto-redir '=https' --max-time 90 \
  https://github.com/FiloSottile/age/releases/download/v1.3.1/age-v1.3.1-darwin-arm64.tar.gz -o ../age.tgz
echo '01120ea2cbf0463d4c6bd767f99f3271bbed1cdc8a9aa718a76ba1fe4f01998b  ../age.tgz' | shasum -a 256 -c -
tar -C .. -xzf ../age.tgz age/age
test "$(../age/age --version)" = v1.3.1
phase=NATIVE
root="$(pwd -P)"
result=pass
env -i HOME="$HOME" PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp" \
  RUNNER_TEMP="$runner_temp" LANG=en_US.UTF-8 USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" \
  DOCX_PROVENANCE_DISPOSABLE_ROOT="$root" GIT_TERMINAL_PROMPT=0 \
  bash ci/docx-provenance-native/private-run.sh "$temp/age/age" "$runner_temp/d09-transfer/object.age" "$GITHUB_RUN_ID" "$GITHUB_SHA" >&3 3>&- || result=fail
phase=SEALED
test -s "$runner_temp/d09-transfer/object.age"
[[ -f "$runner_temp/d09-transfer/object.age" && ! -L "$runner_temp/d09-transfer/object.age" ]]
test "$(find "$runner_temp/d09-transfer" -mindepth 1 -maxdepth 1 | wc -l | tr -d ' ')" = 1
if [[ "$result" == fail ]]; then touch "$runner_temp/d09-failed"; fi
printf 'SEAL OK\n' >&3
"""
    substitutions={"PARENT":parent,"MESSAGE":MESSAGE,"STATUS":status(repo,parent),"PATH":PATH,
                   "FORMAL":FORMAL,"PRODUCT":" ".join(PRODUCT),"BASELINE":BASELINE,"COMBINED":COMBINED,
                   "TREES":"\n".join(meta+"\t"+name for name,meta in sorted(TREES.items())),
                   "SCOPE":" ".join(PRODUCT+SUPPORT),"PINS":"\n".join(pins(repo,parent)),"RECIPIENT":RECIPIENT}
    for key,val in substitutions.items():
        token="__"+key+"__";require(shell.count(token)==1 or key=="PATH","template token drift")
        shell=shell.replace(token,val)
    require(not re.search(r"__[A-Z]+__",shell),"unresolved template token")
    tail="""      - name: Transfer one ciphertext
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9
        with:
          name: d09-docx-provenance-${{ github.run_id }}
          path: ${{ runner.temp }}/d09-transfer/object.age
          retention-days: 1
          compression-level: 0
          if-no-files-found: error
      - name: Preserve the native outcome
        shell: bash
        run: test ! -e "$RUNNER_TEMP/d09-failed"
"""
    return top+"".join("          "+line+"\n" for line in shell.splitlines())+tail
def verify_activation(repo,parent,head):
    expected=render(repo,parent).encode();exact(head)
    require(git(repo,"show","-s","--format=%P",head).decode().strip()==parent,"wrong direct parent")
    require(git(repo,"show","-s","--format=%B",head).decode().rstrip("\n")==MESSAGE,"wrong message")
    require(git(repo,"diff","--no-renames","--name-status",parent,head,"--").decode().strip()==status(repo,parent)+"\t"+PATH,"unexpected activation paths")
    require(entry(repo,head,PATH).startswith("100644 blob "),"activation mode drift")
    require(blob(repo,head,PATH)==expected,"workflow bytes drift")
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--repo",required=True,type=Path)
    p.add_argument("--parent",required=True);p.add_argument("--verify-head")
    a=p.parse_args()
    if a.verify_head:verify_activation(a.repo,a.parent,a.verify_head);print("DOCX_PROVENANCE_WORKFLOW_SCOPE_ONLY_OK")
    else:sys.stdout.write(render(a.repo,a.parent))
if __name__=="__main__":main()
