"""Exact-parent dormant one-case E07 normal consent diagnostic workflow. Never dispatch."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
PATH='.github/workflows/duo-e07-local-consent-structural-v1.yml'
MESSAGE='Verify actual E07 normal UI local consent and revocation without inference [duo-e07-local-consent-structural-v1]'
FOLDER='ci/e07-consent-workflow-draft'
SOURCE_FREEZE='ac965b7962da917ba29104f6d65e7930de632ea6';SOURCE_TREE='9149b04ab0b55254967f0b94120b6ef3b4770af2'
RECEIPT_FREEZE='3f5124bc357953ed7180dfe3f278c88e2e82f9e2';RECEIPT_TREE='8ff097ead3ca5dd096473905d8ba8abbf5754aea'
ACTUAL_FINAL30='f3452710e0748055f2738935a79a9ad3752800af'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
ROUTE='ci/e07-consent-ui-draft';RECEIPT='ci/e07-consent-native-draft'
UI_PINS={'README.md':'a71ad0674c2a83dd22e6d3fcc9ca0f6748597f79d6967c71962ac9914b2289b6','LocalInsightConsentUITests.swift':'777537193e734a6221d7c217500252681d818d7cf89f18b6527a1fe770bf2dc5','prepare.py':'04f445d360a2d98c5dbb64e535196dd4900f9ea2e8e746cc3db0ab820e511a8b','state.py':'9c50c4d76c50c4c453e30777312ff06ae44905ea35c1ccfeb8ba59ee0e72ba84','host.py':'20df579fd673a32bd6b5c61392f34cbb6cfea58baac6da9810fafe75fb9bbe7d','test_candidate.py':'ec42bd266e3980ab5d44c35903fc3df655e01a0f4d7d4d8a76caa21546a398c5'}
PINS={'README.md':'c171c1d853e0f6adfd21e918075dff4a1ac5d3d63bf9e691abd9a93e883143d9','lifecycle.py':'cb2a32a999181442161f916244ba8e665edc273d72235ea7809c79152cc5e876','receipt.py':'38b57f6e57e605f0238b383f64dbafd137e2f95bc375bc7d98c9fa1f903c47b0','run.py':'219aa43186da43f2276b234db904c375e45789994139150f5075d1329700d5dd','test_native.py':'a92737680c2a80de7da9d8c7a09eadf6cf700a223881186eba269a9070151013'}
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
OLD='f3203e5861106c1a91ec063e1dbfe47be0bc0e5a';OLD_PATH='.github/workflows/duo-d10-archive-live-generated-v5.yml';OLD_SHA='5ef4a8cd66cd87b35656e194edfa9cb9f74b89102844dcbf4f9af34afd239f07'
SUPPORT=('DuoReader','DuoReaderUITests','Config','Share','project.yml','ci/local-model-consent-draft','ci/d07-directory-entry-followup','ci/d07-capability-followup','ci/second-batch-compile-draft','ci/second-batch-run-draft','ci/third-batch-compile-draft/manifest.json','ci/f04-native-receipt-draft/receipt.py','ci/archive-live-host-draft','ci/archive-live-generated-v5-draft','ci/knowledge-two-files-host-draft','ci/knowledge-two-files-lifecycle-draft','ci/docx-provenance-native/Decode.swift','ci/original_sample_table.py','ci/modular-compile-final-audit-draft/audit.py','ci/modular-compile-gate-draft/gate.py','ci/compile_inner_ticks.py')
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
 for a in (FORMAL,OLD,ACTUAL_FINAL30,SOURCE_FREEZE,RECEIPT_FREEZE):
  git(repo,'merge-base','--is-ancestor',a,parent);need(int(git(repo,'rev-list','--count',a+'..'+parent))+10<=256,'bounded depth256 insufficient')
 for a,p in ((SOURCE_FREEZE,ROUTE),(RECEIPT_FREEZE,RECEIPT),*((SOURCE_FREEZE,p) for p in SUPPORT)):
  need(entry(repo,a,p) and entry(repo,a,p)==entry(repo,parent,p),'reviewed source/support tree drift '+p)
 for folder,pins in ((ROUTE,UI_PINS),(RECEIPT,PINS)):
  rows=files(repo,parent,folder);need(set(rows)=={folder+'/'+n for n in pins},'exact E07 inventory '+folder)
  for n,d in pins.items():need(rows[folder+'/'+n].startswith('100644 blob ') and sha(git(repo,'show',parent+':'+folder+'/'+n))==d,'exact E07 byte pin '+n)
 own=files(repo,parent,FOLDER);need(set(own)=={FOLDER+'/'+n for n in ('README.md','generate.py','test_wiring.py')} and all(v.startswith('100644 blob ') for v in own.values()),'generator exact inventory')
 need(git(repo,'show',parent+':'+FOLDER+'/generate.py')==Path(__file__).read_bytes(),'generator not exact committed source')
 raw=git(repo,'show',OLD+':'+OLD_PATH);need(sha(raw)==OLD_SHA and entry(repo,parent,OLD_PATH)==entry(repo,OLD,OLD_PATH),'exact known tooling shell drift')
 # Bind the whole ci tree at activation to catch any runtime source mutation;
 # exact mandatory source and support pins above cannot be replaced by new bytes.
 return raw.decode(),[entry(repo,parent,p) for p in ('ci','DuoReader','DuoReaderUITests','Config','Share','project.yml',OLD_PATH)]
def render(repo,parent):
 old,pins=validate(repo,parent)
 tail='          phase=TOOLCHAIN\n'+old.split('          phase=TOOLCHAIN\n',1)[1]
 tail=tail.replace('d10v5-transfer-','e07v1-transfer-').replace('d10v5-failed-','e07v1-failed-').replace('d10-archive-live-generated-v5-','e07-local-consent-structural-v1-').replace('D10 CIPHERTEXT','E07 CIPHERTEXT').replace('python3 -I -B ci/archive-live-generated-v5-draft/run.py --repo','python3 -B '+RECEIPT+'/run.py --repo')
 # -I excludes script directory; E07 sender imports its sibling receipt.
 # Launch from clean env -i and -B using exact pinned script instead.
 need(tail.count('python3 -B '+RECEIPT+'/run.py --repo')==1 and tail.count('actions/upload-artifact@')==1 and 'ci/archive-live-generated-v5-draft/cipher_sha.py' in tail,'one exact sender/cipher utility')
 head=f'''name: E07 actual local consent and revocation structural diagnostic v1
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
      - name: Exact E07 one-case native and ciphertext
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
          temp="$(mktemp -d "$runner_temp/e07v1-native.XXXXXXXX")"
          trap 'cd /; rm -rf -- "$temp"' EXIT
          transfer="$runner_temp/e07v1-transfer-$GITHUB_RUN_ID"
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
          grep -Fq "VERSION='E07-CONSENT-1';KIND='local-consent-structural'" '''+RECEIPT+'''/receipt.py
          phase=REGRESSIONS
          mkdir -m 700 "$temp/regression-tmp"
          regression_tmp="$(cd "$temp/regression-tmp" && pwd -P)"
          test "$regression_tmp" = "$temp/regression-tmp"
          TMPDIR="$regression_tmp" python3 -B ci/e07-consent-ui-draft/test_candidate.py "$PWD" 3>&-
          printf 'E07 UI SOURCE REGRESSIONS PASS\\n' >&3
          TMPDIR="$regression_tmp" python3 -B ci/e07-consent-native-draft/test_native.py "$PWD" 3>&-
          printf 'E07 NATIVE SOURCE REGRESSIONS PASS\\n' >&3
          test -z "$(git status --short --untracked-files=all)"
          printf 'E07 SOURCE REGRESSIONS OK\\n' >&3
'''
 text=head+tail
 need('workflow_dispatch' not in text and 'secrets.' not in text and text.count('actions/upload-artifact@')==1 and text.count('E07 CIPHERTEXT SHA256 %s')==1,'single native path and ciphertext marker')
 return text
def verify(repo,parent,head):
 exact(head);want=render(repo,parent).encode()
 need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'activation identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+PATH and entry(repo,head,PATH).startswith('100644 blob '),'activation scope')
 need(git(repo,'show',head+':'+PATH)==want,'activation bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('E07 WORKFLOW SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent))
