"""Dormant distinct F05 seeded one-case UI original/receipt workflow."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/f05-direct-topic-native-workflow-draft';SOURCE='ci/f05-direct-topic-source-draft';UI='ci/f05-direct-topic-ui-draft';RUNNER='ci/f05-direct-topic-native-runner-draft';RECEIPT='ci/f05-direct-topic-receipt-draft'
NEW='.github/workflows/duo-f05-direct-topic-structural-v1.yml';MESSAGE='Verify actual F05 direct topic source chooser with strict original [duo-f05-direct-topic-structural-v1]'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
HIST='78e94919ff2500b96f36e271248faf99b0763621';HIST_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
COMPILE='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml';COMPILE_SHA='4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5'
D10_ACT='f3203e5861106c1a91ec063e1dbfe47be0bc0e5a';D10_TREE='0fe9760af79865f7880db7d92f933a1dede108b1'
D10='.github/workflows/duo-d10-archive-live-generated-v5.yml';D10_SHA='5ef4a8cd66cd87b35656e194edfa9cb9f74b89102844dcbf4f9af34afd239f07'
EXTRA={COMPILE:COMPILE_SHA,D10:D10_SHA,
'ci/compile_inner_ticks.py':'bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4',
'ci/f04-native-host-draft/state.py':'dd3c66bce8386a80dfadc3cd05fc825de86c8dfddc36ba3b13486a0e4d5d5432',
'ci/f04-native-host-draft/host.py':'c09e2900933d356caa21b0a170f2669dc7c0cae55611c65cee93cae04451533d',
'ci/f04-native-host-draft/lifecycle.py':'d874422d732cf849c72ef98368c987b2091f582e1c9eb1efc3405afec22c3af2',
'ci/archive-live-host-draft/host.py':'944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699',
'ci/archive-live-host-draft/original.py':'3671d6125f601c0ec24692c52eb394c399d7bfe3d9f860626ef273fca291cec6',
'ci/knowledge-two-files-host-draft/host.py':'4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07',
'ci/knowledge-two-files-lifecycle-draft/prepare_build.py':'4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7',
'ci/archive-live-generated-v5-draft/generated.py':'4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802',
'ci/archive-live-generated-v5-draft/structural.py':'a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317',
'ci/archive-live-generated-v5-draft/cipher_sha.py':'bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c',
'ci/docx-provenance-native/Decode.swift':'c8b5af3ebc4ca333004c11a453df09c0cbbd2bab950feb0ad80c646a438cc890',
'ci/original_sample_table.py':'85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5',
'ci/cancel-decoder-preflight-draft/decoder.py':'26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710',
'ci/f04-native-35-draft/prepare.py':'63c9a9816c3d9e5ed0533602d5c364b442b16f0b43061eb4e7ff485cf2ad8b19',
'ci/pdf-deadline-outer-draft/outer.py':'680ce0a8af7a6b59242e63ef64f63ba9dd4f687eaf8a08a362678a381cdce5ca'}
FREEZES=(('078d29d84bf12ff9511c70002a9b97445f40bdc9', '5b63ef15bb3cc5f2c0db96dd075bf59ef0534551'), ('e8dfde6bf21f73a98031a93ffd0305e3948d333e', '2c81bd0dd16f766dd4d657b9d32929017b3bf1a9'), ('86bb6627fc4fabb042b5b9349045db4ee804a30b', '6d4f4ee7f8c1a3e9a2aae7a5175e043eab9fa7e3'), ('dde3f7abe621ec000d00b658308b454fcd2f3a6f', 'bd5bb5ea9261a3960ae1bdec89ac21848010ff5e'))
SOURCES=(('ci/f05-direct-topic-source-draft', '078d29d84bf12ff9511c70002a9b97445f40bdc9', {'AtlasTopicSourceRoute.swift': 'e112b90e40396883738dd8a840056617ee68ead42f8d3ef8f79473b40bd6cca2', 'README.md': 'ffd246ae7a218783e0e754e98db2435be0f7c1281fc7f884f35853ac4a78cd0f', 'TopicSourceRouteTests.swift': '489c3bc80034396525ba16bf5c4ab9d7e4a3303aa7fd2a9ac13c51bc0425f4e0', 'prepare.py': '43762b0d7ff3fc78b16c986cfdd53b640369f9d795639ffc30f8afcff1115114', 'test_candidate.py': 'bc365618abb79adca1a9d3f5e8d84e803d086d3e975b7da1c923518ab590cd21', 'topic-source.patch': '06871978866bfd5febf61b69d2b33ccb52814d33e19f50ef088e3672566ab8ba'}), ('ci/f05-direct-topic-ui-draft', 'e8dfde6bf21f73a98031a93ffd0305e3948d333e', {'F05DirectTopicFixture.swift.in': '44c6a16332077499d24e3f975721747079af413a43b42d3ccfae8be9faf454b0', 'F05DirectTopicTests.swift.in': '0278a0e7f98689a22f0f3cbd07626826e617ce6ecb049daba1a011ed61d8eb1c', 'README.md': '50b9acf55e449a5527705a78c3e44bc5922929abaae93e5a04cfc36f14eef8db', 'prepare.py': '8630488e40a6b0d8638ed468009de50bf83420b9bdfa893587a0da8b347b63e4', 'test_prepare.py': '0828f018622b95a3423c1dd734b9d5457cf1ffa3c2d210c953a35e4fba458be6'}), ('ci/f05-direct-topic-native-runner-draft', '86bb6627fc4fabb042b5b9349045db4ee804a30b', {'README.md': '99a888293fb9ae4b09aa6bb2535a5d47040d98375c007615e1c0ff789418e93d', 'prepare.py': 'f68e4bf01f7f1781be53c8f371ead75c71c9e61a10164d8a2cd4efea6b262808', 'runner.py': '276a22617a045f906acc5cb35b56e01d96710016314e4a5637884c45fde63ec4', 'test_runner.py': 'b3e7afbb32803d0789aafa0164d5d8a1803f8dc091e5fcd4107b561a551213fb'}), ('ci/f05-direct-topic-receipt-draft', 'dde3f7abe621ec000d00b658308b454fcd2f3a6f', {'README.md': '7e5c42fa490753d9b33904e428334c0208b862ddf06a92580051ffbde37d17c9', 'pack_worker.py': 'c7a83f655a9eca071e13da0878939a721f43b2e2d27329ae7169e798277211ae', 'receipt.py': '11b0e7007f98233e49a9e259403d37a1598e3a03546248b5d1b8b467d0f4f649', 'run.py': 'aaab5f7c8e21d3f0f8c955f94df1f1c8223bb7021063b0487a3c500ac1c5bd5f', 'test_receipt.py': '58a7592a047db1ecd65456a58432ec3bdf78d0ed2945eccebf9ed08393f4fa0d'}))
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
    repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',parent) and not row(repo,parent,NEW) and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','fresh exact full-history parent')
    for ref,tree in ((HIST,HIST_TREE),(D10_ACT,D10_TREE),*FREEZES):
        need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact source freeze');git(repo,'merge-base','--is-ancestor',ref,parent)
    prod=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
    for p in prod:need(row(repo,parent,p)==row(repo,BASE,p),'formal source tree drift '+p)
    need(not git(repo,'log','--format=%H','-G','f05-direct-topic-receipt-draft/run.py|testDirectSourceChooser',FREEZES[0][0]+'..'+parent,'--','.github/workflows'),'previous direct native activation history')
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
    own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in ('README.md','generate.py','test_wiring.py')},'exact generator inventory')
    for p in own:
        raw=blob(repo,parent,p);need((repo/p).read_bytes()==raw,'generator checkout drift');pins[p]=sha(raw)
    for p,h in pins.items():need(sha(blob(repo,parent,p))==h,'exact reviewed source '+p)
    lines=block(old,'          # BEGIN PINNED BASELINE ANCESTRY','          # END PINNED BASELINE ANCESTRY').strip('\n').splitlines()
    refs=[]
    for line in lines[::3]:
        m=re.fullmatch(r'          git cat-file -e ([a-f0-9]{40})\^\{commit\}',line);need(m and m[1] not in refs,'exact prior ancestor list');refs.append(m[1])
    refs=list(dict.fromkeys([*refs,HIST,D10_ACT,*(r for r,_ in FREEZES)]));counts={}
    for ref in refs:git(repo,'merge-base','--is-ancestor',ref,parent);counts[ref]=int(git(repo,'rev-list','--count',ref+'..'+parent))+1
    need(max(counts.values())+1<=512,'bounded actual depth512 insufficient')
    head=f"""name: F05 actual seeded direct topic source structural diagnostic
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
      - name: Exact F05 direct chooser native and private original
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
          temp="$(mktemp -d "$runner_temp/f05-direct.XXXXXXXX")"
          trap 'cd /; rm -rf -- "$temp"' EXIT
          transfer="$runner_temp/f05direct-transfer-$GITHUB_RUN_ID"
          mkdir -m 700 "$transfer"
          cd "$temp"
          mkdir -m 700 scratch
          export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1
          git init -q repo
          cd repo
          git -c credential.helper= fetch -q --no-tags --depth=512 https://github.com/jinzhx2026/duo-reader.git "$GITHUB_SHA"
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
    head+=''.join('          test "$(git rev-parse '+r+'^{tree})" = "'+t+'"\n' for r,t in ((HIST,HIST_TREE),(D10_ACT,D10_TREE),*FREEZES))
    head+="          cat > ../inputs <<'END'\n"+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+"          END\n          shasum -a 256 -c ../inputs\n"
    head+=fr'''          phase=SOURCE_STATIC
          mkdir -m 700 "$temp/regression-tmp"
          regression_tmp="$(cd "$temp/regression-tmp" && pwd -P)"
          test "$regression_tmp" = "$temp/regression-tmp"
          export TMPDIR="$regression_tmp"
          python3 -I -B - 3>&- <<'F05_STATIC'
          import sys, unittest
          sys.path.insert(0, "{SOURCE}")
          from test_candidate import Tests
          methods=("test_exact_prepare_and_tamper_rejection","test_exact_two_product_paths_and_comparison_unchanged","test_read_only_semantic_selection_and_fresh_check")
          result=unittest.TextTestRunner(verbosity=1).run(unittest.TestSuite(Tests(n) for n in methods))
          if result.testsRun!=3 or result.skipped or not result.wasSuccessful(): raise SystemExit(1)
          F05_STATIC
          printf 'F05 DIRECT SOURCE STATIC REGRESSIONS OK\n' >&3
          phase=UI_SOURCE
          python3 -I -B -m unittest discover -s {UI} -v 3>&-
          printf 'F05 DIRECT UI SOURCE REGRESSIONS OK\n' >&3
          phase=NATIVE_RUNNER_SOURCE
          python3 -I -B -m unittest discover -s {RUNNER} -v 3>&-
          printf 'F05 DIRECT RUNNER SOURCE REGRESSIONS OK\n' >&3
          test -z "$(git status --short --untracked-files=all)"
          printf 'F05 DIRECT SOURCE REGRESSIONS OK\n' >&3
'''
    labels=r'''regression_python="$(python3 -B -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 3>&-)"
regression_platform="$(/usr/bin/uname -s 3>&-)"
regression_arch="$(/usr/bin/uname -m 3>&-)"
[[ "$regression_python" =~ ^[0-9]{1,2}\.[0-9]{1,3}\.[0-9]{1,3}$ ]]
[[ "$regression_platform" =~ ^(Darwin|Linux)$ ]]
[[ "$regression_arch" =~ ^(arm64|aarch64|x86_64)$ ]]
printf 'F05 DIRECT REGRESSION ENV python=%s platform=%s arch=%s\n' "$regression_python" "$regression_platform" "$regression_arch" >&3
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
  printf 'F05 DIRECT REGRESSION %s script=%s BEGIN utc=%s\n' "$label" "$script" "$started" >&3
  if "$@" 3>&-; then status=0; else status=$?; fi
  ended="$(regression_utc)" || return 1
  [[ "$status" =~ ^[0-9]{1,3}$ ]] && (( status <= 255 )) || return 1
  if (( status == 0 )); then outcome=PASS; else outcome=FAIL; fi
  printf 'F05 DIRECT REGRESSION %s script=%s END utc=%s %s exit=%s\n' "$label" "$script" "$ended" "$outcome" "$status" >&3
  return "$status"
}
'''
    anchor='          export TMPDIR="$regression_tmp"\n'
    head=once(head,anchor,anchor+''.join('          '+x+'\n' for x in labels.splitlines()))
    head=once(head,"          python3 -I -B - 3>&- <<'F05_STATIC'","          run_regression STATIC "+SOURCE+"/test_candidate.py python3 -I -B - <<'F05_STATIC'")
    for label,folder in (('UI',UI),('RUNNER',RUNNER)):
        head=once(head,"          python3 -I -B -m unittest discover -s "+folder+" -v 3>&-","          run_regression "+label+" "+folder+" python3 -I -B -m unittest discover -s "+folder+" -v")
    tail='          phase=TOOLCHAIN\n'+shell.split('          phase=TOOLCHAIN\n',1)[1]
    tail=tail.replace('d10v5-transfer-','f05direct-transfer-').replace('d10v5-failed-','f05direct-failed-').replace('d10-archive-live-generated-v5-','f05-direct-topic-structural-v1-').replace('D10 CIPHERTEXT','F05 DIRECT CIPHERTEXT')
    tail=once(tail,'          tar -C .. -xzf ../age.tgz age/age','          tar -C .. -xzf ../age.tgz age/age age/age-keygen')
    tail=once(tail,'          phase=NATIVE\n',fr'''          phase=RECEIPT_REGRESSIONS
          run_regression RECEIPT {RECEIPT} env F05_TEST_AGE="$temp/age/age" F05_TEST_AGE_KEYGEN="$temp/age/age-keygen" python3 -I -B -m unittest discover -s {RECEIPT} -v
          test -z "$(git status --short --untracked-files=all)"
          printf 'F05 DIRECT RECEIPT REGRESSIONS OK\n' >&3
          phase=NATIVE
''')
    tail=once(tail,'python3 -I -B ci/archive-live-generated-v5-draft/run.py --repo','python3 -B '+RECEIPT+'/run.py --repo')
    tail=once(tail,'      - name: Transfer ciphertext only\n        uses:','      - name: Transfer ciphertext only\n        id: transfer_ciphertext\n        if: ${{ success() && !cancelled() }}\n        timeout-minutes: 3\n        uses:')
    tail=once(tail,'      - name: Preserve native outcome (visual review separate)\n        shell: bash\n        run: test ! -e "$RUNNER_TEMP/f05direct-failed-$GITHUB_RUN_ID"','''      - name: Preserve native and actual transfer outcome (visual review separate)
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
          test ! -e "$RUNNER_TEMP/f05direct-failed-$GITHUB_RUN_ID"''')
    text=head+tail
    need(text.count('actions/upload-artifact@')==1 and text.count('F05 DIRECT CIPHERTEXT SHA256 %s')==1 and text.count('python3 -B '+RECEIPT+'/run.py --repo')==1 and 'workflow_dispatch' not in text and 'secrets.' not in text,'one exact F05 native receipt only')
    return text,pins,counts
def verify(repo,parent,head):
    text,_,_=render(repo,parent)
    need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact activation identity')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==text.encode(),'exact one-path child')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F05 DIRECT UI WORKFLOW SCOPE ONLY OK')
    else:sys.stdout.write(render(a.repo,a.parent)[0])
