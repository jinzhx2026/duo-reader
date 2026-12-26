"""Exact-parent dormant one-case F04 negative diagnostic workflow. Never dispatch."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
PATH='.github/workflows/duo-f04-negative-structural-v1.yml'
MESSAGE='Verify isolated F04 malformed and duplicate decision native diagnostic [duo-f04-negative-structural-v1]'
FOLDER='ci/f04-native-workflow-draft'
HOST_FREEZE='2a589f1a545c23b28ccfd0b0b450c0effdce3587';HOST_TREE='a2286305e979875d1392053c1e662eea7aafa1f2'
SOURCE_FREEZE='cc930b71904155f7fe9fb2c60573dd73c1092b97';SOURCE_TREE='df9bf5ffb3c3f4baf3cf2ec41277d63751ad9956'
RECEIPT_FREEZE='06647d9c3fa3db9af53fc47f727f9ba8caab8c6d';RECEIPT_TREE='356d27bebc6a385c9ecfed8f78b083f749b4d0e1'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
ROUTE='ci/f04-native-35-draft';HOST='ci/f04-native-host-draft';RECEIPT='ci/f04-native-receipt-draft'
PINS={'README.md':'b77cd33f57638d4595e83f30782e58c5a2b708db2e03deeebccb0cc62dbb5832','receipt.py':'cc3362604b3e6f71c1f0254e8573a4d1c927640a08a1e1f0aa6215d53b7d83a1','run.py':'34376da827d5ef80943906edb6eb0e89583dc9461812124126d383fedb6fd527','test_receipt.py':'1ac00a1bcb043b4d5e70bb1e68c034544c5421afab5cc11bd846680a1bc5ac07'}
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
OLD='f3203e5861106c1a91ec063e1dbfe47be0bc0e5a';OLD_PATH='.github/workflows/duo-d10-archive-live-generated-v5.yml';OLD_SHA='5ef4a8cd66cd87b35656e194edfa9cb9f74b89102844dcbf4f9af34afd239f07'
SUPPORT=('DuoReader','DuoReaderUITests','Config','Share','project.yml','ci/combined35-compile-draft','ci/third-batch-compile-draft','ci/f04-decision-failclosed-draft','ci/CitationFaultControls.swift','ci/CitationReaderFixture.swift','ci/store_index.sh','ci/archive-live-host-draft','ci/archive-live-generated-v5-draft','ci/knowledge-two-files-host-draft','ci/knowledge-two-files-lifecycle-draft','ci/docx-provenance-native/Decode.swift','ci/original_sample_table.py','ci/modular-compile-final-audit-draft/audit.py','ci/modular-compile-gate-draft/gate.py','ci/compile_inner_ticks.py')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def exact(v):need(type(v) is str and re.fullmatch(r'[0-9a-f]{40}',v),'exact commit')
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def sha(b):return hashlib.sha256(b).hexdigest()
def entry(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def files(repo,ref,p):
 return {r.split('\t',1)[1]:r.split('\t',1)[0] for r in git(repo,'ls-tree','-r',ref,'--',p).decode().splitlines()}
def validate(repo,parent):
 exact(parent);need(git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete generator history required')
 need(git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and not entry(repo,parent,PATH),'existing/invalid activation')
 for a,t in ((HOST_FREEZE,HOST_TREE),(SOURCE_FREEZE,SOURCE_TREE),(RECEIPT_FREEZE,RECEIPT_TREE)):
  exact(a);exact(t);need(git(repo,'rev-parse',a+'^{tree}').decode().strip()==t,'exact source freeze tree');git(repo,'merge-base','--is-ancestor',a,parent)
 for a in (FORMAL,OLD,HOST_FREEZE,SOURCE_FREEZE,RECEIPT_FREEZE):
  git(repo,'merge-base','--is-ancestor',a,parent);need(int(git(repo,'rev-list','--count',a+'..'+parent))+10<=256,'bounded depth256 insufficient')
 for a,p in ((SOURCE_FREEZE,ROUTE),(HOST_FREEZE,HOST),(RECEIPT_FREEZE,RECEIPT),*((HOST_FREEZE,p) for p in SUPPORT)):
  need(entry(repo,a,p) and entry(repo,a,p)==entry(repo,parent,p),'reviewed source/support tree drift '+p)
 rows=files(repo,parent,RECEIPT);need(set(rows)=={RECEIPT+'/'+n for n in PINS},'receipt exact inventory')
 for n,d in PINS.items():need(rows[RECEIPT+'/'+n].startswith('100644 blob ') and sha(git(repo,'show',parent+':'+RECEIPT+'/'+n))==d,'receipt exact byte pin')
 own=files(repo,parent,FOLDER);need(set(own)=={FOLDER+'/'+n for n in ('README.md','generate.py','test_wiring.py')} and all(v.startswith('100644 blob ') for v in own.values()),'generator exact inventory')
 need(git(repo,'show',parent+':'+FOLDER+'/generate.py')==Path(__file__).read_bytes(),'generator not exact committed source')
 raw=git(repo,'show',OLD+':'+OLD_PATH);need(sha(raw)==OLD_SHA and entry(repo,parent,OLD_PATH)==entry(repo,OLD,OLD_PATH),'exact known tooling shell drift')
 # Bind the whole ci tree at activation to catch any runtime source mutation;
 # exact mandatory source and support pins above cannot be replaced by new bytes.
 return raw.decode(),[entry(repo,parent,p) for p in ('ci','DuoReader','DuoReaderUITests','Config','Share','project.yml',OLD_PATH)]
def render(repo,parent):
 old,pins=validate(repo,parent)
 tail='          phase=TOOLCHAIN\n'+old.split('          phase=TOOLCHAIN\n',1)[1]
 tail=tail.replace('d10v5-transfer-','f04v1-transfer-').replace('d10v5-failed-','f04v1-failed-').replace('d10-archive-live-generated-v5-','f04-negative-structural-v1-').replace('D10 CIPHERTEXT','F04 CIPHERTEXT').replace('python3 -I -B ci/archive-live-generated-v5-draft/run.py --repo','python3 -B '+RECEIPT+'/run.py --repo')
 # -I excludes script directory; F04 sender imports its sibling receipt.
 # Launch from clean env -i and -B using exact pinned script instead.
 need(tail.count('python3 -B '+RECEIPT+'/run.py --repo')==1 and tail.count('actions/upload-artifact@')==1 and 'ci/archive-live-generated-v5-draft/cipher_sha.py' in tail,'one exact sender/cipher utility')
 head=f'''name: F04 actual negative citation decision structural diagnostic v1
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
      - name: Exact F04 one-case native and ciphertext
        shell: bash
        run: |
          set +x
          set -euo pipefail
          umask 077
          exec 3>&1
          exec >/dev/null 2>&1
          phase=INPUTS
          trap 'printf "%s FAIL\\n" "$phase" >&3' ERR
          test -z "${{RUNNER_DEBUG:-}}"
          [[ "$GITHUB_RUN_ID" =~ ^[0-9]{{1,20}}$ ]]
          [[ "$GITHUB_SHA" =~ ^[a-f0-9]{{40}}$ ]]
          runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"
          temp="$(mktemp -d "$runner_temp/f04v1-native.XXXXXXXX")"
          trap 'cd /; rm -rf -- "$temp"' EXIT
          transfer="$runner_temp/f04v1-transfer-$GITHUB_RUN_ID"
          mkdir -m 700 "$transfer"
          cd "$temp"
          mkdir -m 700 scratch
          export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1
          git init -q repo
          cd repo
          git -c credential.helper= fetch -q --no-tags --depth=256 https://github.com/jinzhx2026/duo-reader.git "$GITHUB_SHA"
          git checkout -q --detach FETCH_HEAD
          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
          base={parent}
          test "$(git show -s --format=%P HEAD)" = "$base"
          test "$(git show -s --format=%B HEAD)" = '{MESSAGE}'
          test "$(git diff --no-renames --name-status "$base" HEAD --)" = "$(printf 'A\\t%s' {PATH})"
          test "$(git ls-tree HEAD -- {PATH} | cut -d' ' -f1)" = 100644
          git merge-base --is-ancestor {FORMAL} HEAD
          git merge-base --is-ancestor {HOST_FREEZE} HEAD
          git merge-base --is-ancestor {SOURCE_FREEZE} HEAD
          git merge-base --is-ancestor {RECEIPT_FREEZE} HEAD
          test "$(git rev-parse {HOST_FREEZE}^{{tree}})" = {HOST_TREE}
          test "$(git rev-parse {SOURCE_FREEZE}^{{tree}})" = {SOURCE_TREE}
          test "$(git rev-parse {RECEIPT_FREEZE}^{{tree}})" = {RECEIPT_TREE}
          cat > ../trees <<'TREE_PINS'
'''
 head+=''.join('          '+r+'\n' for r in sorted(pins,key=lambda r:r.split('\t',1)[1]))
 head+='''          TREE_PINS
          git ls-tree HEAD -- ci DuoReader DuoReaderUITests Config Share project.yml '''+OLD_PATH+''' | LC_ALL=C sort -k4 > ../actual-trees
          LC_ALL=C sort -k4 ../trees > ../expected-trees
          cmp ../actual-trees ../expected-trees
          cat > ../inputs <<'INPUTS'
'''+''.join('          '+d+'  '+RECEIPT+'/'+n+'\n' for n,d in sorted(PINS.items()))+'''          INPUTS
          shasum -a 256 -c ../inputs
          test "$(grep '^RECIPIENT=' '''+RECEIPT+'''/receipt.py)" = "RECIPIENT='''+"'"+RECIPIENT+"'"+'''"
          phase=REGRESSIONS
          mkdir -m 700 "$temp/regression-tmp"
          regression_tmp="$(cd "$temp/regression-tmp" && pwd -P)"
          test "$regression_tmp" = "$temp/regression-tmp"
          TMPDIR="$regression_tmp" python3 -B ci/f04-decision-failclosed-draft/test_source.py "$PWD" 3>&-
          printf 'F04 FAILCLOSED SOURCE REGRESSIONS PASS\\n' >&3
          TMPDIR="$regression_tmp" python3 -B ci/f04-native-35-draft/test_prepare.py "$PWD" 3>&-
          printf 'F04 COMBINED35 SOURCE REGRESSIONS PASS\\n' >&3
          TMPDIR="$regression_tmp" python3 -B ci/f04-native-host-draft/test_state.py "$PWD" 3>&-
          printf 'F04 HOST SOURCE REGRESSIONS PASS\\n' >&3
          TMPDIR="$regression_tmp" python3 -B ci/f04-native-receipt-draft/test_receipt.py "$PWD" 3>&-
          printf 'F04 RECEIPT SOURCE REGRESSIONS PASS\\n' >&3
          test -z "$(git status --short --untracked-files=all)"
          printf 'F04 SOURCE REGRESSIONS OK\\n' >&3
'''
 text=head+tail
 need('workflow_dispatch' not in text and 'secrets.' not in text and text.count('actions/upload-artifact@')==1 and text.count('F04 CIPHERTEXT SHA256 %s')==1,'single native path and ciphertext marker')
 return text
def verify(repo,parent,head):
 exact(head);want=render(repo,parent).encode()
 need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'activation identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+PATH and entry(repo,head,PATH).startswith('100644 blob '),'activation scope')
 need(git(repo,'show',head+':'+PATH)==want,'activation bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F04 WORKFLOW SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent))
