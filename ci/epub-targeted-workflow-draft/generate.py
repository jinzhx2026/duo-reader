"""Dormant exact one-case EPUB16 target workflow generator. Never dispatch."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
OLD_ACT='edd3593481157208907f8531751e1526a4a4e43d';OLD_TREE='ef0c3c24b8a255f6290a03430bcad155f76ca6c4'
OLD='.github/workflows/duo-epub-return-preflight-d09.yml';OLD_SHA='082c9ce05a96f4dcf56e897e667489bea07eaf7191193f796ed546a7dfc571a4'
OLD_PARENT='7b987458830cab226d9e69af5c2477dd8e175288';OLD_MESSAGE='Verify actual EPUB return stage with exact precompiled HEVC decoder [duo-epub-return-preflight]'
PRODUCT='1cede001a6f0767e31b81f4980e47b206ff31c60'
ANCESTORS=('de2f9c57f752ec1bc0b961b2becc6a8107b866e5',PRODUCT,'52526299bf815b44eb5fd007b5a7dd2469a52738','138e749cc43a80818e361800340445b9682680fb','466f14c8b6797588f83234f1830b2b4a3c2efa52',OLD_ACT)
PRODUCT_PATHS=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
SUPPORT=('ci/d09','ci/epub-d09','ci/epub-resume','ci/epub-return-controls','ci/format-candidates','ci/start-ab','ci/epub-ax-workflow-draft','ci/epub-return-preflight-draft','ci/cancel-decoder-preflight-draft')
NEW='.github/workflows/duo-epub16-targeted-original-v1.yml';MESSAGE='Verify targeted EPUB16 shelf return and nonzero reopen with one untouched original [duo-epub16-targeted-original-v1]'
DIR='ci/epub-targeted-workflow-draft';TARGET='ci/epub-targeted-resume-draft';RECEIPT='ci/epub-targeted-receipt-draft'
EXTRA={'ci/archive-live-generated-v5-draft/structural.py':'a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317','ci/pdf-deadline-outer-draft/outer.py':'680ce0a8af7a6b59242e63ef64f63ba9dd4f687eaf8a08a362678a381cdce5ca','ci/archive-live-generated-v5-draft/cipher_sha.py':'bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c'}
FREEZES=(('60809a1d722c8ac40fde4351e8fe1af5db111162', '4567d0affdafec0701dbf2c38fd0c3587386112a'), ('75afccbcf3c34518a845a7911b86097cb147c7d1', '3c51ef6a57be20feabbcba241f3c4dc1b1589d6c'))
SOURCES=[('ci/epub-targeted-resume-draft', '60809a1d722c8ac40fde4351e8fe1af5db111162', {'README.md': '9d2dc95a520c500d5edc97ab5f95a694ef86935f2dca86519449ccc8db5e362d', 'target.py': 'e0072493beebae261138c00d08f7a3810ec58502f526386fe8683c3d4562782d', 'test_target.py': 'aeedd0b57f6c373ac04b0aa71594d0b05a274ff164e09daf7e7d35384e562a3a'}), ('ci/epub-targeted-receipt-draft', '75afccbcf3c34518a845a7911b86097cb147c7d1', {'README.md': '74b557d5b8feba1751d582e922764a13b93d74617a8fba3108dc910233a4bf16', 'pack_worker.py': '7105fdaa024e3a9a6ccb214d9fc4e47cc2a9b7cb2e504d1c47f7430860a9c618', 'receipt.py': 'aec181790c255b451b8f1210ec744516f49dc33d1018b46db4d121b974840658', 'run.py': '3d7f8ff006c97b7e4981393629a66a260c234dc16865360232d67fcfd76a7db2', 'test_receipt.py': '247a6de40fa4dc0b08c27b3015a13506175e3f36e9053d28ad6bb222444f39c6'})]
FILES=('README.md','generate.py','test_wiring.py')
TESTS=(
 ('D09','ci/d09','python3 -I -B -m unittest discover -s ci/d09 -v'),
 ('EPUB','ci/epub-d09','python3 -I -B -m unittest discover -s ci/epub-d09 -v'),
 ('FORMAT','ci/format-candidates','python3 -I -B -m unittest discover -s ci/format-candidates -v'),
 ('RETURN','ci/epub-return-controls','python3 -I -B -m unittest discover -s ci/epub-return-controls -v'),
 ('BOOT','ci/start-ab/test_boot.py','python3 -I -B -m unittest discover -s ci/start-ab -p test_boot.py -v'),
 ('ORIGINAL','ci/test_d09_original_gate.py','python3 -I -B ci/test_d09_original_gate.py -v'),
 ('DECODER','ci/cancel-decoder-preflight-draft','python3 -I -B -m unittest discover -s ci/cancel-decoder-preflight-draft -v'),
 ('RETURN-PREFLIGHT','ci/epub-return-preflight-draft','python3 -I -B -m unittest discover -s ci/epub-return-preflight-draft -v'),
 ('TARGET',TARGET,'python3 -I -B -m unittest discover -s '+TARGET+' -v'),
 ('RECEIPT',RECEIPT,'python3 -I -B -m unittest discover -s '+RECEIPT+' -v'))
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
    need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'unsafe tracked input '+p);return git(repo,'show',ref+':'+p)
def once(s,a,b,n=1):need(s.count(a)==n,'exact template anchor '+a[:80]);return s.replace(a,b)
def ledger(text):
    m=re.search(r"(?m)^          cat > ../inputs <<'END'\n(.*?)^          END$",text,re.S|re.M);need(m is not None,'old exact input ledger')
    pins={}
    for line in m[1].splitlines():
        p=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(p and p[2] not in pins,'old exact input pin');pins[p[2]]=p[1]
    need(len(pins)==61,'old 61 input ledger');return pins
def folder_pins(repo,parent,folder,ref,pins):
    need(row(repo,parent,folder)==row(repo,ref,folder),'exact frozen source folder '+folder)
    need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines())=={folder+'/'+n for n in pins},'exact source inventory '+folder)
    return {folder+'/'+n:d for n,d in pins.items()}
LABELS=r'''regression_python="$(TMPDIR="$regression_tmp" python3 -B -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 3>&-)"
regression_platform="$(/usr/bin/uname -s 3>&-)"
regression_arch="$(/usr/bin/uname -m 3>&-)"
[[ "$regression_python" =~ ^[0-9]{1,2}\.[0-9]{1,3}\.[0-9]{1,3}$ ]]
[[ "$regression_platform" =~ ^(Darwin|Linux)$ ]]
[[ "$regression_arch" =~ ^(arm64|aarch64|x86_64)$ ]]
printf 'EPUB16 REGRESSION ENV python=%s platform=%s arch=%s\n' "$regression_python" "$regression_platform" "$regression_arch" >&3
regression_utc() {
  local stamp
  stamp="$(/bin/date -u +%Y-%m-%dT%H:%M:%SZ 3>&-)" || return 1
  [[ "$stamp" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$ ]] || return 1
  printf '%s' "$stamp"
}
run_regression() {
  local label="$1" script="$2" started ended status outcome
  shift 2
  started="$(regression_utc)" || return 1
  printf 'EPUB16 REGRESSION %s script=%s BEGIN utc=%s\n' "$label" "$script" "$started" >&3
  if TMPDIR="$regression_tmp" "$@" 3>&-; then status=0; else status=$?; fi
  ended="$(regression_utc)" || return 1
  [[ "$status" =~ ^[0-9]{1,3}$ ]] && (( status <= 255 )) || return 1
  if (( status == 0 )); then outcome=PASS; else outcome=FAIL; fi
  printf 'EPUB16 REGRESSION %s script=%s END utc=%s %s exit=%s\n' "$label" "$script" "$ended" "$outcome" "$status" >&3
  return "$status"
}
'''
def render(repo,parent):
    repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',parent) and not row(repo,parent,NEW) and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','fresh exact parent/full history')
    for ref,tree in ((OLD_ACT,OLD_TREE),*FREEZES):
        need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact freeze tree');git(repo,'merge-base','--is-ancestor',ref,parent)
    for folder in PRODUCT_PATHS:need(row(repo,parent,folder)==row(repo,PRODUCT,folder),'formal source tree drift '+folder)
    for folder in SUPPORT:need(row(repo,parent,folder)==row(repo,OLD_ACT,folder),'historical runner support tree drift '+folder)
    need(not git(repo,'log','--format=%H','-G','testExportEPUBSpineAndTargetedReopen|epub-targeted-receipt-draft/run.py',FREEZES[0][0]+'..'+parent,'--','.github/workflows'),'prior targeted activation history')
    raw=blob(repo,parent,OLD);need(sha(raw)==OLD_SHA and raw==blob(repo,OLD_ACT,OLD),'historical native shell drift')
    text=raw.decode();pins=ledger(text);pins.update(EXTRA);pins[OLD]=OLD_SHA
    for folder,ref,h in SOURCES:pins.update(folder_pins(repo,parent,folder,ref,h))
    own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in FILES},'exact generator inventory')
    for p in own:
        b=blob(repo,parent,p);need((repo/p).read_bytes()==b,'own source checkout drift');pins[p]=sha(b)
    for p,d in pins.items():need(sha(blob(repo,parent,p))==d,'exact pinned input '+p)
    counts={}
    for ref in (*ANCESTORS,*(ref for ref,_ in FREEZES)):
        git(repo,'merge-base','--is-ancestor',ref,parent);counts[ref]=int(git(repo,'rev-list','--count',ref+'..'+parent))+1
    depth=next((d for d in (256,512) if max(counts.values())+1<=d),None);need(depth is not None,'bounded ancestor depth insufficient')
    text=once(text,'name: D09 actual EPUB return stage and precompiled decoder on iPhone 17','name: EPUB16 targeted original shelf return evidence')
    text=once(text,OLD,NEW,3);text=once(text,OLD_PARENT,parent,3);text=once(text,OLD_MESSAGE,MESSAGE)
    text=once(text,'      github.repository ==','      success() && !cancelled() && github.repository ==')
    text=once(text,'timeout-minutes: 60','timeout-minutes: 120')
    text=once(text,'--depth=128 ','--depth='+str(depth)+' ')
    text=once(text,'          temp=$(mktemp -d "$RUNNER_TEMP/d09.XXXXXXXX")','''          [[ "$GITHUB_RUN_ID" =~ ^[0-9]{1,20}$ ]]
          [[ "$GITHUB_SHA" =~ ^[a-f0-9]{40}$ ]]
          runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"
          temp="$(mktemp -d "$runner_temp/epub16.XXXXXXXX")"''')
    text=once(text,'          mkdir -m 700 "$RUNNER_TEMP/d09-transfer"','          transfer="$runner_temp/epub16-transfer-$GITHUB_RUN_ID"\n          mkdir -m 700 "$transfer"')
    text=once(text,'          export GIT_TERMINAL_PROMPT=0','          export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1')
    a='          # BEGIN PINNED BASELINE ANCESTRY\n';z='          # END PINNED BASELINE ANCESTRY';before,rest=text.split(a,1);old,after=rest.split(z,1)
    ancestry=''.join('          git cat-file -e '+ref+'^{commit}\n          git merge-base --is-ancestor '+ref+' HEAD\n          test "$(git rev-list --count '+ref+'..HEAD)" = "'+str(n)+'"\n' for ref,n in counts.items())
    freezes=''.join('          test "$(git rev-parse '+ref+'^{tree})" = '+tree+'\n' for ref,tree in ((OLD_ACT,OLD_TREE),*FREEZES))
    text=before+a+ancestry+freezes+z+after
    a="          cat > ../inputs <<'END'\n";z="          END\n";before,rest=text.split(a,1);old,after=rest.split(z,1);text=before+a+''.join('          '+d+'  '+p+'\n' for p,d in sorted(pins.items()))+z+after
    text=once(text,'          shasum -a 256 -c ../inputs\n','''          test "$(git show -s --format=%B HEAD)" = "'''+MESSAGE+'''"
          test "$(git ls-tree HEAD -- '''+NEW+''' | cut -d' ' -f1)" = 100644
          test "$(git rev-parse HEAD:ci)" = "'''+git(repo,'rev-parse',parent+':ci').decode().strip()+'''"
          shasum -a 256 -c ../inputs
          test "$RECIPIENT" = age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg
          phase=REGRESSIONS
          mkdir -m 700 "$temp/regression-tmp"
          regression_tmp="$(cd "$temp/regression-tmp" && pwd -P)"
          test "$regression_tmp" = "$temp/regression-tmp"
'''+''.join('          '+x+'\n' for x in LABELS.splitlines()))
    for label,folder,command in TESTS[:8]:
        text=once(text,'          '+command+' 3>&-\n','          run_regression '+label+' '+folder+' '+command+'\n')
    text=once(text,"          printf 'EPUB_RETURN_PREFLIGHT_REGRESSIONS OK\\n' >&3",''.join('          run_regression '+label+' '+folder+' '+command+'\n' for label,folder,command in TESTS[8:])+"          printf 'EPUB16 SOURCE REGRESSIONS OK\\n' >&3")
    text=once(text,'          tar -C .. -xzf ../age.tgz age/age','          tar -C .. -xzf ../age.tgz age/age age/age-keygen')
    a='          phase=NATIVE\n';need(text.count(a)==1,'old tail');text=text.split(a,1)[0]+'''          phase=AGE_REGRESSIONS
          run_regression AGE-ROUNDTRIP '''+RECEIPT+''' env EPUB16_TEST_AGE="$temp/age/age" EPUB16_TEST_AGE_KEYGEN="$temp/age/age-keygen" python3 -I -B -m unittest discover -s '''+RECEIPT+''' -v
          test -z "$(git status --short --untracked-files=all)"
          phase=NATIVE
          status=0
          env -i HOME="$HOME" PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp" \\
            LANG=en_US.UTF-8 USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" \\
            GIT_TERMINAL_PROMPT=0 python3 -B '''+RECEIPT+'''/run.py --repo "$PWD" --cipher "$transfer/object.age" --age "$temp/age/age" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA" 3>&- || status=$?
          test "$status" = 0 || test "$status" = 1
          if [[ "$status" == 1 ]]; then touch "$transfer/failed"; fi
          phase=SEAL
          digest="$(python3 -I -B ci/archive-live-generated-v5-draft/cipher_sha.py "$transfer/object.age" 3>&-)"
          [[ "$digest" =~ ^[a-f0-9]{64}$ ]]
          printf 'EPUB16 CIPHERTEXT SHA256 %s\\n' "$digest" >&3
          printf 'SEAL OK\\n' >&3
      - name: Transfer one ciphertext
        id: transfer_ciphertext
        if: ${{ success() && !cancelled() }}
        timeout-minutes: 3
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9
        with:
          name: epub16-targeted-original-v1-${{ github.run_id }}
          path: ${{ runner.temp }}/epub16-transfer-${{ github.run_id }}/object.age
          retention-days: 1
          compression-level: 0
          if-no-files-found: error
      - name: Preserve native and actual transfer outcome (visual review separate)
        if: ${{ !cancelled() }}
        timeout-minutes: 1
        env:
          TRANSFER_OUTCOME: ${{ steps.transfer_ciphertext.outcome }}
          TRANSFER_ID: ${{ steps.transfer_ciphertext.outputs['artifact-id'] }}
          TRANSFER_DIGEST: ${{ steps.transfer_ciphertext.outputs['artifact-digest'] }}
        shell: bash
        run: |
          set +x
          set -euo pipefail
          umask 077
          exec >/dev/null 2>&1
          test "$TRANSFER_OUTCOME" = success
          [[ "$TRANSFER_ID" =~ ^[1-9][0-9]*$ ]]
          [[ "$TRANSFER_DIGEST" =~ ^[a-f0-9]{64}$ ]]
          test ! -e "$RUNNER_TEMP/epub16-transfer-$GITHUB_RUN_ID/failed"
'''
    need(text.count('actions/upload-artifact@')==1 and text.count('EPUB16 CIPHERTEXT SHA256 %s')==1 and text.count('python3 -B '+RECEIPT+'/run.py --repo')==1 and 'ci/d09/seal.py "$result"' not in text and 'preflight.py run-disposable' not in text and 'workflow_dispatch' not in text and 'secrets.' not in text,'one new native sender/one ciphertext')
    return text,depth
def verify(repo,parent,head):
    text,_=render(repo,parent);need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact activation identity')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==text.encode(),'exact one-path activation')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('EPUB16 TARGET WORKFLOW SCOPE ONLY OK')
    else:sys.stdout.write(render(a.repo,a.parent)[0])
