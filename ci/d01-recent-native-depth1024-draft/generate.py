"""Dormant distinct D01 ordinary-phone one-case UI original/receipt workflow."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
OLD_DIR='ci/d01-recent-native-workflow-draft';DIR='ci/d01-recent-native-depth1024-draft';SOURCE='ci/d01-recent-layout-draft';UI='ci/d01-recent-ui-draft';RECEIPT='ci/d01-recent-native-draft'
OLD='.github/workflows/duo-d01-recent-structural-v1.yml';NEW='.github/workflows/duo-d01-recent-structural-depth1024-v1.yml';MESSAGE='Verify actual D01 recent fallback and live two-sample history with strict original depth1024 [duo-d01-recent-structural-depth1024-v1]'
REFERENCE='fb56b901737e46cb025fb8991ad2921340a34fd8'
REFERENCE_TREE='0d6d90f22a5405b5d7efbbda281a337b0e495c6b'
OLD_PINS={'README.md': '6a06e6bc6bb265a005a4eed78c30098e04382976bf1d4380bc4771086381a304', 'generate.py': 'd82e2a61f05b7570a10ab8e28f915d65fa3c7606470957473f3251df3ca4f0de', 'test_wiring.py': 'c7153d7489b91add3a0aff88b51cb3abc940cf06fa9c3b1abc896a19f3dbbc9d'}
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
HIST='78e94919ff2500b96f36e271248faf99b0763621';HIST_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
COMPILE='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml';COMPILE_SHA='4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5'
D10_ACT='f3203e5861106c1a91ec063e1dbfe47be0bc0e5a';D10_TREE='0fe9760af79865f7880db7d92f933a1dede108b1'
D10='.github/workflows/duo-d10-archive-live-generated-v5.yml';D10_SHA='5ef4a8cd66cd87b35656e194edfa9cb9f74b89102844dcbf4f9af34afd239f07'
EXTRA={COMPILE:COMPILE_SHA,D10:D10_SHA,**{'ci/compile_inner_ticks.py': 'bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4', 'ci/archive-live-host-draft/host.py': '944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699', 'ci/archive-live-host-draft/original.py': '3671d6125f601c0ec24692c52eb394c399d7bfe3d9f860626ef273fca291cec6', 'ci/knowledge-two-files-host-draft/host.py': '4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07', 'ci/knowledge-two-files-lifecycle-draft/prepare_build.py': '4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7', 'ci/archive-live-generated-v5-draft/generated.py': '4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802', 'ci/archive-live-generated-v5-draft/structural.py': 'a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317', 'ci/archive-live-generated-v5-draft/cipher_sha.py': 'bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c', 'ci/docx-provenance-native/Decode.swift': 'c8b5af3ebc4ca333004c11a453df09c0cbbd2bab950feb0ad80c646a438cc890', 'ci/original_sample_table.py': '85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5', 'ci/f04-native-receipt-draft/receipt.py': 'cc3362604b3e6f71c1f0254e8573a4d1c927640a08a1e1f0aa6215d53b7d83a1', 'ci/e07-consent-native-draft/lifecycle.py': 'cb2a32a999181442161f916244ba8e665edc273d72235ea7809c79152cc5e876', 'ci/e07-consent-native-draft/receipt.py': '38b57f6e57e605f0238b383f64dbafd137e2f95bc375bc7d98c9fa1f903c47b0', 'ci/e07-consent-ui-draft/host.py': '20df579fd673a32bd6b5c61392f34cbb6cfea58baac6da9810fafe75fb9bbe7d', 'ci/strict-swift-filelist-draft/filelist.py': '920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d', 'ci/modular-compile-final-audit-draft/audit.py': '17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927', 'ci/modular-compile-gate-draft/gate.py': '032bb34a89ae82eb36dc8fd0c41c124e75e16ee6d52fd520f551a58c0e05cdb4'}}
FREEZES=(('50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33', '9a074e6d3187614e04182fbf417898f619e39bc9'), ('4684cd2a7122c6645ff08d50972e7b9168a79f4e', 'c04b3af57a4716087ab9f4cc39eca9bba4aea5cd'), ('11705eb4b2ad7476590a8fc5677d1610f3a3d493', '4d560f9a9f7a3d6979b5a66a47213ca4404ec6fb'))
SOURCES=(('ci/d01-recent-layout-draft', '50f341b9087e1a2c8681db8b4fbc3b1f72aa5f33', {'Fixture.swift.in': 'b76460ce8b07333abba4a25512b7217209134305d1649e48c5ce22ca1639f66d', 'README.md': 'c8f3db1c5dbb22f9d047b41fc302ee76feb29a851eed02232f10dc2a1de9414a', 'check.py': 'c595549c007ced93bd151147adb174614802675e334907902982dd0eeaef88bb', 'd01-visible-fallback-after36.patch': 'b6a3e14ee1bd5af49171d559ea4cbcc84370aa74fa624b897b8d8a0a6407f5a0', 'manifest.json': 'c76ff77c5faae974acc669eccc954f73c4d0c025381076fb552790a37b945b24', 'test_check.py': '7d0f7cd8ef2a011406f22815bb4e9fc0d9cc8ecd6d636924ba9af0862d5a840a'}), ('ci/d01-recent-ui-draft', '4684cd2a7122c6645ff08d50972e7b9168a79f4e', {'D01RecentFallbackUITests.swift': '810db27318fa81f986b0b8ad97c29281c93c0ead16e269f871958f10e5cb6f9a', 'README.md': 'da11b40c61e2ac66b447566bd0da14be751eb6dd485b690c677e0caa36af593f', 'prepare.py': '201a3fedc32cb37eac2002b03be85c1adee7e02251d2a6298af0e0e59231138c', 'replay.py': '8a4b97636a7b2589acb1e1d2a6870627404d29a11e78afb21674419dcd551dc9', 'test_native.py': 'ebdcf9f0e97279096850cec76487ff00be9dd850928d30d08b2f53b5f4b0480b'}), ('ci/d01-recent-native-draft', '11705eb4b2ad7476590a8fc5677d1610f3a3d493', {'README.md': '954ccd639120caf9e6a3028a3bc080e6ad8375aa67bd4e9dac708c48d4b86cdb', 'host.py': '82fd6fa8c8de5d34604801bcbf4214b0413a46ae3c8a61d2657deb146d3adfe2', 'lifecycle.py': '7720845114c963d8f2f82caf97d36e48b126bf01dad6475b93b931f15b594a63', 'prepare.py': '103022469fc0b62eecff0c9e9069e4e37d9be70700396ffa2cd2069ef307b1ab', 'receipt.py': '3ed20ba34619111ce885158d58e6876bb9e8474caf1443025949a466b88c44e9', 'run.py': '4758cf163c962b79ad5b1f803182150c24a293d2610209cc7b455317dc77becd', 'state.py': '3f217b2a786f3a499fdb37597a3f4b26cf607f665a32f38e3ed6dbec3beba328', 'test_native.py': '34f7e523c48d92118bbea0968d339b87c07665aa4082bb0a5e07d0927da3886d'}))
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
    need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'unsafe reviewed input '+p);return git(repo,'show',ref+':'+p)
def block(t,a,b):
    need(t.count(a)==t.count(b)==1,'reviewed template block');i=t.index(a)+len(a);j=t.index(b,i);return t[i:j]
def once(t,a,b,n=1):need(t.count(a)==n,'reviewed template anchor '+a[:70]);return t.replace(a,b)
def render(repo,parent):
    repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',parent) and not row(repo,parent,NEW) and not row(repo,parent,OLD) and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','fresh exact full-history parent')
    for ref,tree in ((HIST,HIST_TREE),(D10_ACT,D10_TREE),*FREEZES,(REFERENCE,REFERENCE_TREE)):
        need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact source freeze');git(repo,'merge-base','--is-ancestor',ref,parent)
    prod=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
    for p in prod:need(row(repo,parent,p)==row(repo,BASE,p),'formal source tree drift '+p)
    need(not git(repo,'log','--format=%H','-G','d01-recent-native-draft/run.py|duo-d01-recent-structural-v1|duo-d01-recent-structural-depth1024-v1',FREEZES[0][0]+'..'+parent,'--','.github/workflows'),'previous D01 native activation history')
    old=blob(repo,HIST,COMPILE);shell=blob(repo,D10_ACT,D10)
    need(sha(old)==COMPILE_SHA==sha(blob(repo,parent,COMPILE)) and sha(shell)==D10_SHA==sha(blob(repo,parent,D10)),'exact historical toolchain/compiler shell')
    old=old.decode();shell=shell.decode();pins={}
    for line in block(old,"          cat > ../inputs <<'END'","          END\n          printf").strip('\n').splitlines():
        m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line)
        need(m and m[2] not in pins and sha(blob(repo,HIST,m[2]))==m[1],'exact old compiler pin');pins[m[2]]=m[1]
    need(len(pins)==126,'exact actual prior compiler ledger')
    for p,h in EXTRA.items():need(p not in pins or pins[p]==h,'conflicting exact support pin');pins[p]=h
    for folder,ref,hashes in SOURCES:
        need(row(repo,parent,folder)==row(repo,ref,folder),'exact frozen folder '+folder)
        need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines())=={folder+'/'+n for n in hashes},'exact source folder inventory')
        for n,h in hashes.items():pins[folder+'/'+n]=h
    need(row(repo,parent,OLD_DIR)==row(repo,REFERENCE,OLD_DIR),'exact historical generator folder')
    for n,h in OLD_PINS.items():
        p=OLD_DIR+'/'+n;need(sha(blob(repo,parent,p))==h,'historical renderer pin');pins[p]=h
    own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in ('README.md','generate.py','test_wiring.py')},'exact generator inventory')
    for p in own:
        raw=blob(repo,parent,p);need((repo/p).read_bytes()==raw,'generator checkout drift');pins[p]=sha(raw)
    for p,h in pins.items():need(sha(blob(repo,parent,p))==h,'exact reviewed source '+p)
    lines=block(old,'          # BEGIN PINNED BASELINE ANCESTRY','          # END PINNED BASELINE ANCESTRY').strip('\n').splitlines()
    refs=[]
    for line in lines[::3]:
        m=re.fullmatch(r'          git cat-file -e ([a-f0-9]{40})\^\{commit\}',line);need(m and m[1] not in refs,'exact prior ancestor list');refs.append(m[1])
    refs=list(dict.fromkeys([*refs,HIST,D10_ACT,*(r for r,_ in FREEZES),REFERENCE]));counts={}
    for ref in refs:git(repo,'merge-base','--is-ancestor',ref,parent);counts[ref]=int(git(repo,'rev-list','--count',ref+'..'+parent))+1
    need(max(counts.values())+8<1024,'bounded actual depth1024 reserve exhausted')
    head=f"""name: D01 actual recent-card and live two-sample history structural diagnostic depth1024
'on':
  push:
    branches: [codex/shelf-atlas-273]
    paths: [{NEW}]
permissions: {{}}
concurrency:
  group: duo-d09-root-273
  cancel-in-progress: false
jobs:
  verify:
    if: >-
      success() && !cancelled() && github.repository == 'jinzhx2026/duo-reader' && github.event.repository.private == false &&
      github.ref == 'refs/heads/codex/shelf-atlas-273' && github.run_attempt == '1' &&
      github.event.before == '{parent}' && github.event.head_commit.message == '{MESSAGE}'
    runs-on: xcode-27
    timeout-minutes: 120
    steps:
      - name: Exact D01 recent cards native and private original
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
          temp="$(mktemp -d "$runner_temp/d01-recent1024.XXXXXXXX")"
          trap 'cd /; rm -rf -- "$temp"' EXIT
          transfer="$runner_temp/d01recent1024-transfer-$GITHUB_RUN_ID"
          mkdir -m 700 "$transfer"
          cd "$temp"
          mkdir -m 700 scratch
          export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1
          git init -q repo
          cd repo
          git -c credential.helper= fetch -q --no-tags --depth=1024 https://github.com/jinzhx2026/duo-reader.git "$GITHUB_SHA"
          git checkout -q --detach FETCH_HEAD
          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
          base={parent}
          test "$(git show -s --format=%P HEAD)" = "$base"
          test "$(git show -s --format=%B HEAD)" = '{MESSAGE}'
          test "$(git diff --no-renames --name-status "$base" HEAD --)" = "$(printf 'A\\t%s' {NEW})"
          test "$(git ls-tree HEAD -- {NEW} | cut -d' ' -f1)" = 100644
          git diff --quiet {BASE} HEAD -- DuoReader Config Share DuoReaderUITests project.yml
          test "$(git rev-parse HEAD:ci)" = "{git(repo,'rev-parse',parent+':ci').decode().strip()}"
"""
    head+=''.join('          git cat-file -e '+r+'^{commit}\n          git merge-base --is-ancestor '+r+' HEAD\n          test "$(git rev-list --count '+r+'..HEAD)" = "'+str(n)+'"\n' for r,n in counts.items())
    head+=''.join('          test "$(git rev-parse '+r+'^{tree})" = "'+t+'"\n' for r,t in ((HIST,HIST_TREE),(D10_ACT,D10_TREE),*FREEZES,(REFERENCE,REFERENCE_TREE)))
    head+="          cat > ../inputs <<'END'\n"+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+"          END\n          shasum -a 256 -c ../inputs\n"
    head+=fr'''          phase=SOURCE_STATIC
          mkdir -m 700 "$temp/regression-tmp"
          regression_tmp="$(cd "$temp/regression-tmp" && pwd -P)"
          test "$regression_tmp" = "$temp/regression-tmp"
          export TMPDIR="$regression_tmp"
          # D01 UI source + native source/metadata synthetic only; no old Swift.
          run_regression UI {UI}/test_native.py python3 -B {UI}/test_native.py "$PWD" -v
          run_regression NATIVE_SOURCE {RECEIPT}/test_native.py python3 -B {RECEIPT}/test_native.py "$PWD" -v
          test -z "$(git status --short --untracked-files=all)"
          printf 'D01 RECENT SOURCE REGRESSIONS OK\n' >&3
'''
    labels=r'''regression_python="$(python3 -B -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 3>&-)"
regression_platform="$(/usr/bin/uname -s 3>&-)"
regression_arch="$(/usr/bin/uname -m 3>&-)"
[[ "$regression_python" =~ ^[0-9]{1,2}\.[0-9]{1,3}\.[0-9]{1,3}$ ]]
[[ "$regression_platform" =~ ^(Darwin|Linux)$ ]]
[[ "$regression_arch" =~ ^(arm64|aarch64|x86_64)$ ]]
printf 'D01 RECENT REGRESSION ENV python=%s platform=%s arch=%s\n' "$regression_python" "$regression_platform" "$regression_arch" >&3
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
  printf 'D01 RECENT REGRESSION %s script=%s BEGIN utc=%s\n' "$label" "$script" "$started" >&3
  if "$@" 3>&-; then status=0; else status=$?; fi
  ended="$(regression_utc)" || return 1
  [[ "$status" =~ ^[0-9]{1,3}$ ]] && (( status <= 255 )) || return 1
  if (( status == 0 )); then outcome=PASS; else outcome=FAIL; fi
  printf 'D01 RECENT REGRESSION %s script=%s END utc=%s %s exit=%s\n' "$label" "$script" "$ended" "$outcome" "$status" >&3
  return "$status"
}
'''
    anchor='          export TMPDIR="$regression_tmp"\n'
    head=once(head,anchor,anchor+''.join('          '+x+'\n' for x in labels.splitlines()))
    tail='          phase=TOOLCHAIN\n'+shell.split('          phase=TOOLCHAIN\n',1)[1]
    tail=tail.replace('d10v5-transfer-','d01recent1024-transfer-').replace('d10v5-failed-','d01recent1024-failed-').replace('d10-archive-live-generated-v5-','d01-recent-structural-depth1024-v1-').replace('D10 CIPHERTEXT','D01 RECENT CIPHERTEXT')
    # The exact D01 sender independently checks actual environment/run identity.
    tail=once(tail,'DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1','DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 GITHUB_RUN_ID="$GITHUB_RUN_ID" GITHUB_SHA="$GITHUB_SHA"')
    tail=once(tail,'python3 -I -B ci/archive-live-generated-v5-draft/run.py --repo','python3 -B '+RECEIPT+'/run.py --repo')
    tail=once(tail,'      - name: Transfer ciphertext only\n        uses:','      - name: Transfer ciphertext only\n        id: transfer_ciphertext\n        if: ${{ success() && !cancelled() }}\n        timeout-minutes: 3\n        uses:')
    tail=once(tail,'      - name: Preserve native outcome (visual review separate)\n        shell: bash\n        run: test ! -e "$RUNNER_TEMP/d01recent1024-failed-$GITHUB_RUN_ID"','''      - name: Preserve native and actual transfer outcome (visual review separate)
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
          test ! -e "$RUNNER_TEMP/d01recent1024-failed-$GITHUB_RUN_ID"''')
    text=head+tail
    need(text.count('actions/upload-artifact@')==1 and text.count('D01 RECENT CIPHERTEXT SHA256 %s')==1 and text.count('python3 -B '+RECEIPT+'/run.py --repo')==1 and 'workflow_dispatch' not in text and 'secrets.' not in text,'one exact D01 native receipt only')
    return text,pins,counts
def verify(repo,parent,head):
    text,_,_=render(repo,parent)
    need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact activation identity')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==text.encode(),'exact one-path child')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('D01 RECENT UI WORKFLOW SCOPE ONLY OK')
    else:sys.stdout.write(render(a.repo,a.parent)[0])
