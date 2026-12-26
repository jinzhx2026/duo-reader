"""Exact-parent dormant one-case D04 selected last-A ordinary-phone diagnostic workflow. Never dispatch."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
PATH='.github/workflows/duo-d04-last-a-collapse-native-v1.yml'
MESSAGE='Verify actual D04 selected last A archive and floor collapse [duo-d04-last-a-collapse-native-v1]'
FOLDER='ci/d04-collapse-workflow-draft'
SOURCE_FREEZE='3afb9076f35c41c8cd5e8ad31aeba8f75907662d';SOURCE_TREE='deaad3e528f01177ebca67dc6fc112299c62b7d2'
RECEIPT_FREEZE='60809a1d722c8ac40fde4351e8fe1af5db111162';RECEIPT_TREE='4567d0affdafec0701dbf2c38fd0c3587386112a'
ACTUAL_FINAL30='f3452710e0748055f2738935a79a9ad3752800af';LATEST36='2328c449e210c8de31a6f86ebb4691db25a0a5af'
ACTUAL_COMBINED36='78e94919ff2500b96f36e271248faf99b0763621'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
ROUTE='ci/d04-collapse-ui-draft';RECEIPT='ci/d04-collapse-live-draft'
UI_PINS={'D04LastACollapseTests.swift': 'adec28ec2c6f4ec04236fa0c954b9a92bad42a6f1a42ee6e4a262516c9d3d2d3', 'LastAFixture.swift.in': 'eb78524932ddc0b25b8e9c7cf7a97a74bd6cbfb564a773f3506db7008628a0c3', 'README.md': 'c21d1537497b55c75e570ef9b4df6969b79d7e3012913ebaef38eca851699738', 'host.py': '5fec4d1d47387c0645d1d361ce888ce23bd5d5235271ddbb3fd9d7642836cd72', 'prepare.py': 'fc7cd0da0e3557eceea7000289f45cc6ccf2fc5e7e4a8cb480c1b736e54734bb', 'state.py': '5369893af5571a8955272c88437994f76513524653b81d80750b8ebe2ad7ab82', 'test_candidate.py': '4298000e4c135cb75e42807d22d81d60b433bdd19d35113f15332e231c504c20'}
PINS={'README.md': '53d410e0569570fd7388d97254367c94e53f34337f02e4ddbf8a40322ab6f765', 'lifecycle.py': '11d2dc80767437358c29d88861ce5207796888b15dce515d04586e55d0a9acec', 'receipt.py': '698498108274373c072d2e571d3149e73771ee195c288b39245992dc2029a3c3', 'run.py': '3c61b6f1cb20a4c9eef5ef768b0450e03334ece90546ed6b78e07e41572c1d5c', 'test_native.py': 'd23b9484e9f4d98f1883571a57cb40c200812bf9ef05079e76fdb5c9eeacbe64'}
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
OLD='f3203e5861106c1a91ec063e1dbfe47be0bc0e5a';OLD_PATH='.github/workflows/duo-d10-archive-live-generated-v5.yml';OLD_SHA='5ef4a8cd66cd87b35656e194edfa9cb9f74b89102844dcbf4f9af34afd239f07'
SUPPORT=('.github/workflows/duo-combined36-d04-purge-exact-filelist.yml','DuoReader','DuoReaderUITests','Config','Share','project.yml','ci/combined36-purge-filelist-draft','ci/combined36-d04-consumer-draft','ci/combined36-compile-draft','ci/combined35-compile-draft','ci/d04-consumer-purge-followup-draft','ci/d04-native-ui-draft','ci/strict-swift-filelist-draft','ci/f04-native-receipt-draft/receipt.py','ci/archive-live-host-draft','ci/archive-live-generated-v5-draft','ci/knowledge-two-files-host-draft','ci/knowledge-two-files-lifecycle-draft','ci/docx-provenance-native/Decode.swift','ci/original_sample_table.py','ci/modular-compile-final-audit-draft/audit.py','ci/modular-compile-gate-draft/gate.py','ci/compile_inner_ticks.py')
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
 for a,t in ((SOURCE_FREEZE,SOURCE_TREE),(RECEIPT_FREEZE,RECEIPT_TREE)):
  exact(a);exact(t);need(git(repo,'rev-parse',a+'^{tree}').decode().strip()==t,'exact source freeze tree');git(repo,'merge-base','--is-ancestor',a,parent)
 for a in (FORMAL,OLD,ACTUAL_FINAL30,LATEST36,ACTUAL_COMBINED36,SOURCE_FREEZE,RECEIPT_FREEZE):
  git(repo,'merge-base','--is-ancestor',a,parent);need(int(git(repo,'rev-list','--count',a+'..'+parent))+10<=256,'bounded depth256 insufficient')
 for a,p in ((SOURCE_FREEZE,ROUTE),(RECEIPT_FREEZE,RECEIPT),*((SOURCE_FREEZE,p) for p in SUPPORT)):
  need(entry(repo,a,p) and entry(repo,a,p)==entry(repo,parent,p),'reviewed source/support tree drift '+p)
 for folder,pins in ((ROUTE,UI_PINS),(RECEIPT,PINS)):
  rows=files(repo,parent,folder);need(set(rows)=={folder+'/'+n for n in pins},'exact D04 collapse inventory '+folder)
  for n,d in pins.items():need(rows[folder+'/'+n].startswith('100644 blob ') and sha(git(repo,'show',parent+':'+folder+'/'+n))==d,'exact D04 collapse byte pin '+n)
 own=files(repo,parent,FOLDER);need(set(own)=={FOLDER+'/'+n for n in ('README.md','generate.py','test_wiring.py')} and all(v.startswith('100644 blob ') for v in own.values()),'generator exact inventory')
 need(git(repo,'show',parent+':'+FOLDER+'/generate.py')==Path(__file__).read_bytes(),'generator not exact committed source')
 raw=git(repo,'show',OLD+':'+OLD_PATH);need(sha(raw)==OLD_SHA and entry(repo,parent,OLD_PATH)==entry(repo,OLD,OLD_PATH),'exact known tooling shell drift')
 # Bind the whole ci tree at activation to catch any runtime source mutation;
 # exact mandatory source and support pins above cannot be replaced by new bytes.
 return raw.decode(),[entry(repo,parent,p) for p in ('ci','DuoReader','DuoReaderUITests','Config','Share','project.yml',OLD_PATH)]
def render(repo,parent):
 old,pins=validate(repo,parent)
 tail='          phase=TOOLCHAIN\n'+old.split('          phase=TOOLCHAIN\n',1)[1]
 tail=tail.replace('d10v5-transfer-','d04collapsev1-transfer-').replace('d10v5-failed-','d04collapsev1-failed-').replace('d10-archive-live-generated-v5-','d04-last-a-collapse-native-v1-').replace('D10 CIPHERTEXT','D04 COLLAPSE CIPHERTEXT').replace('python3 -I -B ci/archive-live-generated-v5-draft/run.py --repo','python3 -B '+RECEIPT+'/run.py --repo')
 # -I excludes script directory; D04 collapse sender imports its sibling receipt.
 # Launch from clean env -i and -B using exact pinned script instead.
 need(tail.count('python3 -B '+RECEIPT+'/run.py --repo')==1 and tail.count('actions/upload-artifact@')==1 and 'ci/archive-live-generated-v5-draft/cipher_sha.py' in tail,'one exact sender/cipher utility')
 head=f'''name: D04 actual selected last A archive and floor collapse diagnostic v1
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
      - name: Exact D04 collapse one-case native and ciphertext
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
          temp="$(mktemp -d "$runner_temp/d04collapsev1-native.XXXXXXXX")"
          trap 'cd /; rm -rf -- "$temp"' EXIT
          transfer="$runner_temp/d04collapsev1-transfer-$GITHUB_RUN_ID"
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
          git merge-base --is-ancestor {ACTUAL_FINAL30} HEAD
          git merge-base --is-ancestor {LATEST36} HEAD
          git merge-base --is-ancestor {ACTUAL_COMBINED36} HEAD
          git merge-base --is-ancestor {SOURCE_FREEZE} HEAD
          git merge-base --is-ancestor {RECEIPT_FREEZE} HEAD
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
'''+''.join('          '+d+'  '+folder+'/'+n+'\n' for folder,pins in ((ROUTE,UI_PINS),(RECEIPT,PINS)) for n,d in sorted(pins.items()))+'''          INPUTS
          shasum -a 256 -c ../inputs
          test "$(grep '^RECIPIENT=' '''+RECEIPT+'''/receipt.py)" = "RECIPIENT='''+"'"+RECIPIENT+"'"+'''"
          grep -Fq "VERSION='D04-COLLAPSE-1';KIND='selected-last-A-collapse-structural'" '''+RECEIPT+'''/receipt.py
          phase=REGRESSIONS
          mkdir -m 700 "$temp/regression-tmp"
          regression_tmp="$(cd "$temp/regression-tmp" && pwd -P)"
          test "$regression_tmp" = "$temp/regression-tmp"
          TMPDIR="$regression_tmp" python3 -B ci/d04-collapse-ui-draft/test_candidate.py "$PWD" 3>&-
          printf 'D04 COLLAPSE UI SOURCE REGRESSIONS PASS\\n' >&3
          TMPDIR="$regression_tmp" python3 -B ci/d04-collapse-live-draft/test_native.py "$PWD" 3>&-
          printf 'D04 COLLAPSE NATIVE SOURCE REGRESSIONS PASS\\n' >&3
          test -z "$(git status --short --untracked-files=all)"
          printf 'D04 COLLAPSE SOURCE REGRESSIONS OK\\n' >&3
'''
 text=head+tail
 need('workflow_dispatch' not in text and 'secrets.' not in text and text.count('actions/upload-artifact@')==1 and text.count('D04 COLLAPSE CIPHERTEXT SHA256 %s')==1,'single native path and ciphertext marker')
 return text
def verify(repo,parent,head):
 exact(head);want=render(repo,parent).encode()
 need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'activation identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+PATH and entry(repo,head,PATH).startswith('100644 blob '),'activation scope')
 need(git(repo,'show',head+':'+PATH)==want,'activation bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('D04 COLLAPSE WORKFLOW SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent))
