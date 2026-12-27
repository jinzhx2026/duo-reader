"""Dormant exact source-bound A03 one-path native workflow renderer, no dispatch."""
import argparse,hashlib,json,re,subprocess as sp,sys
from pathlib import Path
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
ACT='26a01e2faa2836e9228d44a634b0fdc85d7fb3b9'
MIN='68ea69846222a7edf5a37ee611438b54caa545ec'
NORMAL='04c3432358d6cd2717ce492d5415764a160a8deb'
SENDER='81d506984b426e250ade17b8f66009670529dbd4'
RECEIPT='74054ba123160bc1132542816987e404f70f0665'
PRECEDENT='be5eba5e8cd0a1189a27e6b5ce66c7c93008a8bb'
TEMPLATE='.github/workflows/duo-epub16-targeted-boot-policy-v1.yml';TEMPLATE_SHA='11944bb1c83883705ba2b011ab74d4ba10557b0845298eefd046e0d60da46d6c'
REFS={
 BASE:'bee549ee1df1ceaa7c6ca7d27088e8b2815ab907',
 ACT:'c4e1b5a957d987e502eef1233d10836bc234dc49',
 MIN:'2b7d394ec6fe0976af4365b70fc7a6394f3a81b1',
 NORMAL:'1a7a959b0725070f93b4bc1acd082e7b9dfb2a24',
 SENDER:'528742d346cf43c781a65ebe6810df1d4b8b15e4',
 RECEIPT:'406410481e846c01c624e2fc45b054bad5300c98',
 PRECEDENT:'44cedba6256712ce32afb1b63fa70218ee898232',
 '7751f0aae46023e1e939c38a228b8c9d0ad16fb9':'0ed0d31096b0fc05246bc182d25ef60551c69f40',
 '9e8ebf4fb7c2f5012867b586e356771e0607cc39':'532cfc5e16ac2723fc0f4c54be64cd839718978a',
}
PACKAGES={
 'ci/a03-minimal-formal-integration-draft':(MIN,('README.md','a03-minimal-five-path.patch','check.py','manifest.json','test_check.py')),
 'ci/a03-normal-launch-draft':(NORMAL,('A03NormalLaunchUITests.swift','README.md','build_scope.py','checkpoints.py','manifest.json','test_source.py')),
 'ci/a03-normal-sender-draft':(SENDER,('README.md','host.py','lifecycle.py','test_host.py')),
 'ci/a03-normal-receipt-draft':(RECEIPT,('README.md','pack_worker.py','receipt.py','run.py','setup.py','test_receipt.py')),
}
SUPPORT={
 'ci/archive-live-host-draft/host.py':'944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699',
 'ci/knowledge-two-files-host-draft/host.py':'4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07',
 'ci/e07-consent-native-draft/lifecycle.py':'cb2a32a999181442161f916244ba8e665edc273d72235ea7809c79152cc5e876',
 'ci/archive-live-generated-v5-draft/structural.py':'a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317',
 'ci/archive-live-host-draft/original.py':'3671d6125f601c0ec24692c52eb394c399d7bfe3d9f860626ef273fca291cec6',
 'ci/knowledge-two-files-lifecycle-draft/prepare_build.py':'4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7',
 'ci/modular-compile-final-audit-draft/audit.py':'17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927',
 'ci/modular-compile-gate-draft/gate.py':'032bb34a89ae82eb36dc8fd0c41c124e75e16ee6d52fd520f551a58c0e05cdb4',
 'ci/docx-provenance-native/Decode.swift':'c8b5af3ebc4ca333004c11a453df09c0cbbd2bab950feb0ad80c646a438cc890',
 'ci/original_sample_table.py':'85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5',
 'ci/pdf-deadline-outer-draft/outer.py':'680ce0a8af7a6b59242e63ef64f63ba9dd4f687eaf8a08a362678a381cdce5ca',
 'ci/duo-pose-runtime-install-draft/run.py':'d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649',
 'ci/duo-pose-metal-prefix-v5-draft/run.py':'f5db230ec012cfdbefc1b6d76157f439039c723113970419a3acf06bb99a0d86',
 'ci/duo-pose-metal-toolchain-draft/run.py':'337a6ffffed3198f9dde1b31bddd7e1fa436251e604757e7c62ba4789d0aad05',
 'ci/compile_inner_ticks.py':'bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4',
 'ci/archive-live-generated-v5-draft/cipher_sha.py':'bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c',
 TEMPLATE:TEMPLATE_SHA,
}
DIR='ci/a03-normal-workflow-draft';FILES=('README.md','generate.py','test_generate.py')
NEW='.github/workflows/duo-a03-normal-launch-original-v1.yml'
MESSAGE='Verify A03 normal launch anchor round trip with one untouched original [duo-a03-normal-launch-original-v1]'
FORMAL=('DuoReader','Config','Share','DuoReaderUITests','project.yml');DEPTH=512
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree','-z',ref,'--',p)
def blob(repo,ref,p):
 need(re.fullmatch(rb'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p.encode())+rb'\0',row(repo,ref,p)),'exact regular source '+p)
 return git(repo,'show',ref+':'+p)
def package(repo,ref,folder,names):
 rows=git(repo,'ls-tree','-r','--name-only',ref,'--',folder).decode().splitlines()
 need(set(rows)=={folder+'/'+n for n in names},'exact package inventory '+folder)
 return {p:sha(blob(repo,ref,p)) for p in rows}
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','full exact parent history')
 need(not row(repo,parent,NEW) and not git(repo,'diff','--name-only',BASE,parent,'--',*FORMAL),'new path only/formal unchanged')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for ref,tree in REFS.items():
  need(ref in chain and git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact source freeze and bounded ancestor');git(repo,'merge-base','--is-ancestor',ref,parent)
  counts[ref]=chain.index(ref)+1;need(counts[ref]+8<DEPTH,'bounded512 reserve exhausted')
 need(sha(blob(repo,PRECEDENT,TEMPLATE))==TEMPLATE_SHA,'exact prior transport')
 pins=dict(SUPPORT)
 def add(p,h):
  need(p not in pins or pins[p]==h,'contradictory source pin '+p);pins[p]=h
 for folder,(ref,names) in PACKAGES.items():
  need(row(repo,parent,folder)==row(repo,ref,folder),'frozen package tree '+folder)
  for p,h in package(repo,ref,folder,names).items():add(p,h)
 for ref,folder,key in ((MIN,'ci/a03-minimal-formal-integration-draft','actualPins'),(NORMAL,'ci/a03-normal-launch-draft','supportPins')):
  m=json.loads(blob(repo,ref,folder+'/manifest.json'))
  for p,h in m[key].items():add(p,h)
 for p,h in package(repo,parent,DIR,FILES).items():add(p,h)
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed renderer')
 for p,h in pins.items():need(sha(blob(repo,parent,p))==h,'exact pinned support '+p)
 # All pinned source/metadata/ref constraints also run in the shallow CI
 # checkout. No native/test scripts from the historical precedent execute.
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-parse {r}^{{tree}})" = "{REFS[r]}"\n' for r,n in counts.items())
 guards+=''.join(f'          git ls-tree -r HEAD -- {folder} | cmp - <(git ls-tree -r {ref} -- {folder})\n' for folder,(ref,names) in PACKAGES.items())
 guards+=''.join(f'          test "$(git rev-parse HEAD:{p})" = "{git(repo,"rev-parse",parent+":"+p).decode().strip()}"\n' for p in (*FORMAL,'ci'))
 text=BODY.replace('@PARENT@',parent).replace('@NEW@',NEW).replace('@MESSAGE@',MESSAGE).replace('@RECIPIENT@',RECIPIENT).replace('@BASE@',BASE).replace('@ANCESTRY@',guards.rstrip('\n')).replace('@INPUTS@','\n'.join(f'          {h}  {p}' for p,h in sorted(pins.items())))
 need(text.count('actions/upload-artifact@')==1 and text.count('ci/a03-normal-receipt-draft/run.py --repo')==1 and text.count('runs-on: xcode-27')==1 and 'workflow_dispatch' not in text and 'secrets.' not in text and '@PARENT@' not in text,'sole exact native route')
 return text,pins,counts
def verify(repo,parent,head):
 t,_,_=render(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct-child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==t.encode(),'exact one-path activation')
BODY=r'''name: A03 normal launch fixed and continuous anchor original
'on':
  push:
    branches: [codex/shelf-atlas-273]
    paths: [@NEW@]
permissions: {}
concurrency:
  group: duo-d09-root-273
  cancel-in-progress: false
jobs:
  verify:
    if: >-
      success() && !cancelled() && github.repository == 'jinzhx2026/duo-reader' && github.event.repository.private == false &&
      github.ref == 'refs/heads/codex/shelf-atlas-273' && github.run_attempt == '1' &&
      github.event.before == '@PARENT@' &&
      github.event.head_commit.message == '@MESSAGE@'
    runs-on: xcode-27
    timeout-minutes: 120
    steps:
      - name: Verify normal launch and encrypt original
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
          [[ "$GITHUB_RUN_ID" =~ ^[0-9]{1,20}$ ]]
          [[ "$GITHUB_SHA" =~ ^[a-f0-9]{40}$ ]]
          runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"
          temp="$(mktemp -d "$runner_temp/a03-normal.XXXXXXXX")"
          trap 'cd /; rm -rf -- "$temp"' EXIT
          export TMPDIR="$temp"
          cd "$temp"
          test "$(pwd -P)" = "$TMPDIR"
          transfer="$runner_temp/a03-normal-transfer-$GITHUB_RUN_ID"
          mkdir -m 700 "$transfer"
          mkdir -m 700 "$temp/native-private"
          export GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1
          git init -q repo
          cd repo
          git -c credential.helper= fetch -q --no-tags --depth=512 https://github.com/jinzhx2026/duo-reader.git "$GITHUB_SHA"
          git checkout -q --detach FETCH_HEAD
          # BEGIN LOCAL VERIFIED INPUTS
          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
          base=@PARENT@
          test "$(git show -s --format=%P HEAD)" = "$base"
@ANCESTRY@
          cat > ../inputs <<'END'
@INPUTS@
          END
          printf '%s\n' @NEW@ | LC_ALL=C sort > ../allow
          git diff --name-only "$base" HEAD | LC_ALL=C sort | cmp - ../allow
          test "$(git diff --name-only --diff-filter=A "$base" HEAD)" = "@NEW@"
          test -z "$(git diff --name-only --diff-filter=DRT "$base" HEAD)"
          git diff --quiet @BASE@ HEAD -- DuoReader Config Share DuoReaderUITests project.yml
          test "$(git show -s --format=%B HEAD)" = "@MESSAGE@"
          test "$(git ls-tree HEAD -- @NEW@ | cut -d' ' -f1)" = 100644
          shasum -a 256 -c ../inputs
          test "$RECIPIENT" = @RECIPIENT@
          test -z "$(git status --short --untracked-files=all)"
          # END LOCAL VERIFIED INPUTS
          phase=ENCRYPTOR
          curl --fail --silent --location --proto '=https' --proto-redir '=https' --max-time 90 \
            https://github.com/FiloSottile/age/releases/download/v1.3.1/age-v1.3.1-darwin-arm64.tar.gz -o ../age.tgz
          echo '01120ea2cbf0463d4c6bd767f99f3271bbed1cdc8a9aa718a76ba1fe4f01998b  ../age.tgz' | shasum -a 256 -c -
          tar -C .. -xzf ../age.tgz age/age age/age-keygen
          test "$(../age/age --version)" = v1.3.1
          phase=NORMAL_SOURCE
          env -u PYTHONPATH python3 -B ci/a03-normal-launch-draft/test_source.py "$PWD" "$GITHUB_SHA" -q 3>&-
          env -u PYTHONPATH python3 -B ci/a03-normal-sender-draft/test_host.py "$PWD" "$GITHUB_SHA" -q 3>&-
          env -u PYTHONPATH A03_TEST_AGE="$temp/age/age" A03_TEST_AGE_KEYGEN="$temp/age/age-keygen" python3 -B ci/a03-normal-receipt-draft/test_receipt.py "$PWD" "$GITHUB_SHA" -q 3>&-
          test -z "$(git status --short --untracked-files=all)"
          printf 'A03 NORMAL SOURCE ONLY OK\n' >&3
          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
          phase=NATIVE
          status=0
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" \
            LANG=en_US.UTF-8 USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" \
            GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 GITHUB_RUN_ID="$GITHUB_RUN_ID" GITHUB_SHA="$GITHUB_SHA" \
            python3 -B ci/a03-normal-receipt-draft/run.py --repo "$PWD" --scratch "$temp/native-private" --cipher "$transfer/object.age" --age "$temp/age/age" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA" 3>&- || status=$?
          test "$status" = 0 || test "$status" = 1
          if [[ "$status" == 1 ]]; then touch "$transfer/failed"; fi
          phase=SEAL
          test -f "$transfer/object.age" && test ! -L "$transfer/object.age"
          python3 -I -B - "$transfer/object.age" 3>&- <<'BOUND'
          import os,sys
          assert 31<os.stat(sys.argv[1],follow_symlinks=False).st_size<=512<<20
          BOUND
          test "$(find "$transfer" -mindepth 1 -maxdepth 1 | wc -l | tr -d ' ')" = "$((1+status))"
          digest="$(python3 -I -B ci/archive-live-generated-v5-draft/cipher_sha.py "$transfer/object.age" 3>&-)"
          [[ "$digest" =~ ^[a-f0-9]{64}$ ]]
          printf 'A03 NORMAL CIPHERTEXT SHA256 %s\n' "$digest" >&3
          printf 'A03 NORMAL SEALED; VISUAL REVIEW SEPARATE\n' >&3
      - name: Transfer one ciphertext
        id: transfer_ciphertext
        if: ${{ success() && !cancelled() }}
        timeout-minutes: 3
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9
        with:
          name: a03-normal-launch-original-v1-${{ github.run_id }}
          path: ${{ runner.temp }}/a03-normal-transfer-${{ github.run_id }}/object.age
          retention-days: 1
          compression-level: 0
          if-no-files-found: error
      - name: Preserve native and actual transfer result (visual review separate)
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
          test ! -e "$RUNNER_TEMP/a03-normal-transfer-$GITHUB_RUN_ID/failed"
      - name: Remove only this native transfer
        if: ${{ always() && !cancelled() }}
        timeout-minutes: 1
        shell: bash
        run: |
          set +x
          set -euo pipefail
          exec >/dev/null 2>&1
          [[ "$GITHUB_RUN_ID" =~ ^[0-9]{1,20}$ ]]
          transfer="$RUNNER_TEMP/a03-normal-transfer-$GITHUB_RUN_ID"
          test ! -L "$transfer"
          if [[ -d "$transfer" ]]; then rm -f -- "$transfer/object.age" "$transfer/failed"; rmdir -- "$transfer"; fi
'''
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('A03_NORMAL_WORKFLOW_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
