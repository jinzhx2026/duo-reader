"""Exact-parent dormant one-case D04 selected consumer ordinary-phone diagnostic workflow. Never dispatch."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
PATH='.github/workflows/duo-d04-consumer-purge-native-v1.yml'
MESSAGE='Verify actual D04 selected rack archive purge and retained A [duo-d04-consumer-purge-native-v1]'
FOLDER='ci/d04-consumer-workflow-draft'
SOURCE_FREEZE='2b414e87acb97a9c6ead1bd21382a58d61ad01d2';SOURCE_TREE='893e2bb9e4ece3b071ab43a07b7d434b020b3781'
RECEIPT_FREEZE='92a5cc2257dfb3f961ef26aa3b45509b243d1e57';RECEIPT_TREE='679d4f1fc31b8c6e65b81a1942c2cec4ad814385'
ACTUAL_FINAL30='f3452710e0748055f2738935a79a9ad3752800af';LATEST36='2328c449e210c8de31a6f86ebb4691db25a0a5af'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
ROUTE='ci/d04-consumer-native-draft';RECEIPT='ci/d04-consumer-live-draft'
UI_PINS={'README.md':'56631e06eed250553b047d10378dda294c8f934c61e17b7bbb55e6723613e683','PurgeFixture.swift.in':'08a06b2ef6372243f0e9e70fa5990e14593f6618b2a909c469dfc0092a97fb0e','D04ConsumerPurgeTests.swift':'a45ee4db61470ddbc7abd023d619d157d35aeb00fd447acefef2db1a9233ea0a','prepare.py':'6a9fb99cc201c43bf223dd66a742a67c7ae31c726b8be0256a48d6fce44d5579','state.py':'64bed9c4271019d5e820bd1c8f4e8134f5d52d0177701a2ca365aca298862775','host.py':'fbfe04bfde098ab030f66ead4acf5d186f9e6b60cea6cc2145a4472a4c29b68c','test_candidate.py':'dfc8173c4ce5834942c080757e2f7046b57cf002331081ee0faec5028c357b2c'}
PINS={'README.md':'29d22caace868ecb572c1b725396adf74919fb8b9873bedba473c8d5881803a2','lifecycle.py':'22aa475636d3105b5eea821caccf1f9050eae5d6bc12374ac4529640f5905794','receipt.py':'b9188acf7333f089ab590485bd20b1b7f2827aadb28f9760c97265d7f3569497','run.py':'94bc3c075ae3cc4a0cca47b42064019fe3967902ef76cdc1a25160b76320412f','test_native.py':'72ee14810fc5475de8e6faf4f013a52f63d8d64571f90be10c8407bf2a0b0d9f'}
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
OLD='f3203e5861106c1a91ec063e1dbfe47be0bc0e5a';OLD_PATH='.github/workflows/duo-d10-archive-live-generated-v5.yml';OLD_SHA='5ef4a8cd66cd87b35656e194edfa9cb9f74b89102844dcbf4f9af34afd239f07'
SUPPORT=('DuoReader','DuoReaderUITests','Config','Share','project.yml','ci/combined36-purge-filelist-draft','ci/combined36-d04-consumer-draft','ci/combined36-compile-draft','ci/combined35-compile-draft','ci/d04-consumer-purge-followup-draft','ci/d04-native-ui-draft','ci/strict-swift-filelist-draft','ci/f04-native-receipt-draft/receipt.py','ci/archive-live-host-draft','ci/archive-live-generated-v5-draft','ci/knowledge-two-files-host-draft','ci/knowledge-two-files-lifecycle-draft','ci/docx-provenance-native/Decode.swift','ci/original_sample_table.py','ci/modular-compile-final-audit-draft/audit.py','ci/modular-compile-gate-draft/gate.py','ci/compile_inner_ticks.py')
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
 for a in (FORMAL,OLD,ACTUAL_FINAL30,LATEST36,SOURCE_FREEZE,RECEIPT_FREEZE):
  git(repo,'merge-base','--is-ancestor',a,parent);need(int(git(repo,'rev-list','--count',a+'..'+parent))+10<=256,'bounded depth256 insufficient')
 for a,p in ((SOURCE_FREEZE,ROUTE),(RECEIPT_FREEZE,RECEIPT),*((SOURCE_FREEZE,p) for p in SUPPORT)):
  need(entry(repo,a,p) and entry(repo,a,p)==entry(repo,parent,p),'reviewed source/support tree drift '+p)
 for folder,pins in ((ROUTE,UI_PINS),(RECEIPT,PINS)):
  rows=files(repo,parent,folder);need(set(rows)=={folder+'/'+n for n in pins},'exact D04 consumer inventory '+folder)
  for n,d in pins.items():need(rows[folder+'/'+n].startswith('100644 blob ') and sha(git(repo,'show',parent+':'+folder+'/'+n))==d,'exact D04 consumer byte pin '+n)
 own=files(repo,parent,FOLDER);need(set(own)=={FOLDER+'/'+n for n in ('README.md','generate.py','test_wiring.py')} and all(v.startswith('100644 blob ') for v in own.values()),'generator exact inventory')
 need(git(repo,'show',parent+':'+FOLDER+'/generate.py')==Path(__file__).read_bytes(),'generator not exact committed source')
 raw=git(repo,'show',OLD+':'+OLD_PATH);need(sha(raw)==OLD_SHA and entry(repo,parent,OLD_PATH)==entry(repo,OLD,OLD_PATH),'exact known tooling shell drift')
 # Bind the whole ci tree at activation to catch any runtime source mutation;
 # exact mandatory source and support pins above cannot be replaced by new bytes.
 return raw.decode(),[entry(repo,parent,p) for p in ('ci','DuoReader','DuoReaderUITests','Config','Share','project.yml',OLD_PATH)]
def render(repo,parent):
 old,pins=validate(repo,parent)
 tail='          phase=TOOLCHAIN\n'+old.split('          phase=TOOLCHAIN\n',1)[1]
 tail=tail.replace('d10v5-transfer-','d04consumerv1-transfer-').replace('d10v5-failed-','d04consumerv1-failed-').replace('d10-archive-live-generated-v5-','d04-consumer-purge-native-v1-').replace('D10 CIPHERTEXT','D04 CONSUMER CIPHERTEXT').replace('python3 -I -B ci/archive-live-generated-v5-draft/run.py --repo','python3 -B '+RECEIPT+'/run.py --repo')
 # -I excludes script directory; D04 consumer sender imports its sibling receipt.
 # Launch from clean env -i and -B using exact pinned script instead.
 need(tail.count('python3 -B '+RECEIPT+'/run.py --repo')==1 and tail.count('actions/upload-artifact@')==1 and 'ci/archive-live-generated-v5-draft/cipher_sha.py' in tail,'one exact sender/cipher utility')
 head=f'''name: D04 actual selected rack archive purge and retained A diagnostic v1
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
      - name: Exact D04 consumer one-case native and ciphertext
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
          temp="$(mktemp -d "$runner_temp/d04consumerv1-native.XXXXXXXX")"
          trap 'cd /; rm -rf -- "$temp"' EXIT
          transfer="$runner_temp/d04consumerv1-transfer-$GITHUB_RUN_ID"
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
          grep -Fq "VERSION='D04-CONSUMER-1';KIND='selected-rack-consumer-structural'" '''+RECEIPT+'''/receipt.py
          phase=REGRESSIONS
          mkdir -m 700 "$temp/regression-tmp"
          regression_tmp="$(cd "$temp/regression-tmp" && pwd -P)"
          test "$regression_tmp" = "$temp/regression-tmp"
          TMPDIR="$regression_tmp" python3 -B ci/d04-consumer-native-draft/test_candidate.py "$PWD" 3>&-
          printf 'D04 CONSUMER UI SOURCE REGRESSIONS PASS\\n' >&3
          TMPDIR="$regression_tmp" python3 -B ci/d04-consumer-live-draft/test_native.py "$PWD" 3>&-
          printf 'D04 CONSUMER NATIVE SOURCE REGRESSIONS PASS\\n' >&3
          test -z "$(git status --short --untracked-files=all)"
          printf 'D04 CONSUMER SOURCE REGRESSIONS OK\\n' >&3
'''
 text=head+tail
 need('workflow_dispatch' not in text and 'secrets.' not in text and text.count('actions/upload-artifact@')==1 and text.count('D04 CONSUMER CIPHERTEXT SHA256 %s')==1,'single native path and ciphertext marker')
 return text
def verify(repo,parent,head):
 exact(head);want=render(repo,parent).encode()
 need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'activation identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+PATH and entry(repo,head,PATH).startswith('100644 blob '),'activation scope')
 need(git(repo,'show',head+':'+PATH)==want,'activation bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('D04 CONSUMER WORKFLOW SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent))
