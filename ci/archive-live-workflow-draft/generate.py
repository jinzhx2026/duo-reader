"""Dormant exact-parent one-case D10 structural workflow generator, stdout only."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
BASE='c74c2854dcfa178ec747aff22891efd97efe8e44'
ANCESTORS=(BASE,'e3f0872bf09d988410641219b8a4d01973b7eb23','a57f7ebd8e2a68eb06ad920723eb201a8fb225a3')
PATH='.github/workflows/duo-d10-archive-live-structural.yml'
WRAPPER='ci/archive-live-workflow-draft/run.py'
WRAPPER_SHA='ff3c236399fc7b49a937eb90c9b9096051b9735afaab436d086005b5dd926918'
MESSAGE='Verify actual D10 Files archive recover structural evidence [duo-d10-archive-live-structural]'
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
PRODUCT=('DuoReader','DuoReaderUITests','Config','Share','project.yml')
TREES={'DuoReader':'040000 tree 8ea0ffc25fa892ca1a5c6b058884e0c1a1123d77','DuoReaderUITests':'040000 tree 94ea71ebeeb7c80da0c5053796b2222889d59a48','Config':'040000 tree 31635d163fc451855eac1e77326705614c9f8878','Share':'040000 tree 61fabad13dfece066b15583141b9cd2165f5cc26','project.yml':'100644 blob 47d92dcd7ac9ba7f3fd97ba1743bf7adc9cdec94',
'ci/archive-live-host-draft':'040000 tree 040b79c3bb1fc3570f20607816afbea1115e6163','ci/archive-live-lifecycle-draft':'040000 tree 16ffe4386c2fcf266e4e42e77e45dbfda8922f27','ci/archive-live-native-draft':'040000 tree 18446e794d17279862c667436b81518795a17ecd','ci/archive-live-receipt-draft':'040000 tree 40982d691b67cd9c4c84dbac72c54497db544228','ci/archive-live-structural-draft':'040000 tree 12463c63f393c961e4caaa1080589b946cbf82c2','ci/archive-transaction-draft':'040000 tree 380f1cd91fcc8e05ef8a5eb739ea5ad5dec63ab1','ci/archive-transaction-followup-draft':'040000 tree b23cf9f4f67104865b9cbde6ee42d3c435b0061d','ci/compile_inner_ticks.py':'100644 blob 105c2cbfe901b17bc664a775c06034564138adb3','ci/d09':'040000 tree 74b0acbe30994845be0ed1e630e76830f85a459e','ci/docx-provenance-native':'040000 tree 30acc0d24c0854f4c59587f58dc885022e113806','ci/duo-files-picker-draft':'040000 tree 522955254d47624e230ebb72017c34e6690bbe14','ci/knowledge-two-files-host-draft':'040000 tree 3e630c58a43a89439c092c8850fefa158939e77c','ci/knowledge-two-files-lifecycle-draft':'040000 tree 607dbdcd94ec8bb56357e635fcc5e23fd6eb44a4','ci/original_sample_table.py':'100644 blob 15f11a9d90d0db8462da53bedcf46920baa53c87','ci/share-persistence-draft':'040000 tree 213c0ffd1b854e6357bb9e16c3357ea832cd6bda','ci/txt-passage-d09':'040000 tree 14ba473f5e5e5fb358288f75f15b0c6b1e71ed96'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def sha(b):return hashlib.sha256(b).hexdigest()
def entry(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def validate(repo,parent):
    need(re.fullmatch(r'[0-9a-f]{40}',parent) and git(repo,'rev-parse','--verify',parent+'^{commit}').decode().strip()==parent,'exact parent')
    need(git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','full generator history required')
    need(not entry(repo,parent,PATH),'activation workflow already exists')
    for a in ANCESTORS:
        git(repo,'merge-base','--is-ancestor',a,parent);need(int(git(repo,'rev-list','--count',a+'..'+parent))+2<=256,'depth 256 insufficient')
    for p,v in TREES.items():need(entry(repo,BASE,p)==entry(repo,parent,p)==v+'\t'+p,'reviewed tree drift '+p)
    need(entry(repo,parent,WRAPPER).startswith('100644 blob ') and sha(git(repo,'show',parent+':'+WRAPPER))==WRAPPER_SHA,'reviewed wrapper missing/drift')
    structural=git(repo,'show',parent+':ci/archive-live-structural-draft/structural.py').decode()
    need(re.findall(r"^RECIPIENT='([^']+)'$",structural,re.M)==[RECIPIENT] and "VERSION='D10-ARCHIVE-2'" in structural and "KIND='archive-live-structural'" in structural,'receipt/recipient drift')
    support=[p for p in TREES if p not in PRODUCT]+[WRAPPER];pins=[]
    for row in git(repo,'ls-tree','-r',parent,'--',*support).decode().splitlines():
        meta,p=row.split('\t');need(meta.startswith(('100644 blob ','100755 blob ')) and re.fullmatch(r'[A-Za-z0-9_./-]+',p),'unsafe support blob')
        pins.append(sha(git(repo,'show',parent+':'+p))+'  '+p)
    return sorted(pins)
def render(repo,parent):
    pins=validate(repo,parent);top=f'''name: D10 actual Files archive structural native diagnostic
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
      github.event.before == '{parent}' && github.event.head_commit.message == '{MESSAGE}'
    runs-on: xcode-27
    timeout-minutes: 120
    steps:
      - name: Exact D10 structural diagnostic and ciphertext
        shell: bash
        run: |
'''
    body=r'''set +x
set -euo pipefail
umask 077
exec 3>&1
exec >/dev/null 2>&1
phase=INPUTS
trap 'printf "%s FAIL\n" "$phase" >&3' ERR
test -z "${RUNNER_DEBUG:-}"
[[ "$GITHUB_RUN_ID" =~ ^[0-9]{1,20}$ ]]
[[ "$GITHUB_SHA" =~ ^[a-f0-9]{40}$ ]]
runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"
temp="$(mktemp -d "$runner_temp/d10-native.XXXXXXXX")"
trap 'cd /; rm -rf -- "$temp"' EXIT
transfer="$runner_temp/d10-transfer-$GITHUB_RUN_ID"
mkdir -m 700 "$transfer"
cd "$temp"
mkdir -m 700 scratch
export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1
git init -q repo
cd repo
git -c credential.helper= fetch -q --no-tags --depth=256 https://github.com/jinzhx2026/duo-reader.git "$GITHUB_SHA"
git checkout -q --detach FETCH_HEAD
test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
base=__PARENT__
test "$(git show -s --format=%P HEAD)" = "$base"
test "$(git show -s --format=%B HEAD)" = '__MESSAGE__'
test "$(git diff --no-renames --name-status "$base" HEAD --)" = "$(printf 'A\t%s' __PATH__)"
test "$(git ls-tree HEAD -- __PATH__ | cut -d' ' -f1)" = 100644
__ANCESTRY__
cat > ../trees <<'TREE_PINS'
__TREES__
TREE_PINS
git ls-tree HEAD -- __SCOPE__ | LC_ALL=C sort -k4,4 | cmp - ../trees
cat > ../inputs <<'INPUTS'
__PINS__
INPUTS
shasum -a 256 -c ../inputs
test "$(grep '^RECIPIENT=' ci/archive-live-structural-draft/structural.py)" = "RECIPIENT='__RECIPIENT__'"
phase=REGRESSIONS
for pair in 'archive-live-native-draft test_candidate.py' 'archive-live-host-draft test_host.py' 'archive-live-host-draft test_original.py' 'archive-live-lifecycle-draft test_lifecycle.py' 'archive-live-receipt-draft test_state.py' 'archive-live-structural-draft test_structural.py'; do
  read -r folder file <<< "$pair"
  python3 -B "ci/$folder/$file" "$PWD" 3>&-
done
test -z "$(git status --short --untracked-files=all)"
printf 'D10 SOURCE REGRESSIONS OK\n' >&3
phase=TOOLCHAIN
export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
if [[ ! -d "$DEVELOPER_DIR" ]]; then export DEVELOPER_DIR=/Applications/Xcode-27.3.app/Contents/Developer; fi
runner_account=$(/usr/bin/id -un)
[[ "$runner_account" =~ ^[A-Za-z_][A-Za-z0-9_.-]{0,63}$ ]]
export USER="$runner_account" LOGNAME="$runner_account"
python3 -I -B - 3>&- <<'PY_TOOLCHAIN'
import sys
sys.path.insert(0,'ci')
import compile_inner_ticks as c
c.xcode();c.metal();c.generator_fetch();c.generator_install()
PY_TOOLCHAIN
phase=RUNTIME
python3 -I -B - 3>&- <<'PY_RUNTIME'
import json,subprocess as sp
def available():
    return any(x['identifier']=='com.apple.CoreSimulator.SimRuntime.iOS-27-3' and x['version']=='27.3' and x.get('isAvailable') is True for x in json.loads(sp.check_output(['xcrun','simctl','list','runtimes','-j'],timeout=75))['runtimes'])
if not available():sp.run(['xcodebuild','-downloadPlatform','iOS','-buildVersion','27.3'],check=True,timeout=540)
if not available():raise SystemExit(1)
PY_RUNTIME
phase=ENCRYPTOR
curl --fail --silent --location --proto '=https' --proto-redir '=https' --max-time 90 https://github.com/FiloSottile/age/releases/download/v1.3.1/age-v1.3.1-darwin-arm64.tar.gz -o ../age.tgz
echo '01120ea2cbf0463d4c6bd767f99f3271bbed1cdc8a9aa718a76ba1fe4f01998b  ../age.tgz' | shasum -a 256 -c -
tar -C .. -xzf ../age.tgz age/age
test "$(../age/age --version)" = v1.3.1
phase=NATIVE
result=0
env -i HOME="$HOME" PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$runner_account" LOGNAME="$runner_account" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 \
  python3 -I -B __WRAPPER__ --repo "$PWD" --scratch "$temp/scratch" --cipher "$transfer/object.age" --age "$temp/age/age" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA" 3>&- || result=$?
phase=SEALED
test "$result" = 0 || test "$result" = 1
test -s "$transfer/object.age"
[[ -f "$transfer/object.age" && ! -L "$transfer/object.age" ]]
test "$(find "$transfer" -mindepth 1 -maxdepth 1 | wc -l | tr -d ' ')" = 1
if [[ "$result" = 1 ]]; then touch "$runner_temp/d10-failed-$GITHUB_RUN_ID"; fi
printf 'D10 CIPHERTEXT SEALED; VISUAL REVIEW PENDING OR NATIVE FAILED\n' >&3'''
    ancestry='\n'.join(f'git merge-base --is-ancestor {a} HEAD' for a in ANCESTORS)
    vals={'PARENT':parent,'MESSAGE':MESSAGE,'PATH':PATH,'ANCESTRY':ancestry,'TREES':'\n'.join(v+'\t'+p for p,v in sorted(TREES.items())),'SCOPE':' '.join(TREES),'PINS':'\n'.join(pins),'RECIPIENT':RECIPIENT,'WRAPPER':WRAPPER}
    for k,v in vals.items():body=body.replace('__'+k+'__',v)
    need(not re.search(r'__[A-Z]+__',body),'unresolved template')
    tail='''      - name: Transfer ciphertext only
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9
        with:
          name: d10-archive-live-structural-${{ github.run_id }}
          path: ${{ runner.temp }}/d10-transfer-${{ github.run_id }}/object.age
          retention-days: 1
          compression-level: 0
          if-no-files-found: error
      - name: Preserve native outcome (visual review separate)
        shell: bash
        run: test ! -e "$RUNNER_TEMP/d10-failed-$GITHUB_RUN_ID"
      - name: Remove only this run ciphertext transfer
        if: always()
        shell: bash
        run: |
          set -euo pipefail
          [[ "$GITHUB_RUN_ID" =~ ^[0-9]{1,20}$ ]]
          rm -f -- "$RUNNER_TEMP/d10-transfer-$GITHUB_RUN_ID/object.age" "$RUNNER_TEMP/d10-failed-$GITHUB_RUN_ID"
          rmdir "$RUNNER_TEMP/d10-transfer-$GITHUB_RUN_ID" 2>/dev/null || true
'''
    return top+''.join('          '+x+'\n' for x in body.splitlines())+tail

def verify_activation(repo,parent,head):
    expected=render(repo,parent).encode();need(re.fullmatch(r'[0-9a-f]{40}',head),'exact head')
    need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'activation identity')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+PATH and entry(repo,head,PATH).startswith('100644 blob '),'activation scope')
    need(git(repo,'show',head+':'+PATH)==expected,'activation bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify_activation(a.repo,a.parent,a.verify_head);print('D10 ARCHIVE STRUCTURAL WORKFLOW SCOPE ONLY OK')
    else:sys.stdout.write(render(a.repo,a.parent))
