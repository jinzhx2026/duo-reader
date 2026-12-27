"""Dormant exact source-bound B02 one-path native workflow renderer, no dispatch."""
import argparse,hashlib,json,re,subprocess as sp,sys
from pathlib import Path
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
ACT='78e94919ff2500b96f36e271248faf99b0763621'
SOURCE='bb26af69f7f53bdfa35d9466b4a5927585afd72f'
RUNNER='be0161db64e0b1efbc0907c83bc0b2c9b644fc83';RECEIPT='3d05a0abd7e33bdcd82b32fe7083dc9ca4b8e3ca'
TEMPLATE='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml';TEMPLATE_SHA='4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5'
REFS={'1cede001a6f0767e31b81f4980e47b206ff31c60': 'bee549ee1df1ceaa7c6ca7d27088e8b2815ab907', '78e94919ff2500b96f36e271248faf99b0763621': '6d0a2ebc1246d6cae466db487b587b5fe17bb7c0', '922ce6d263fb3f6fbbc8596d92365a7570ec26f7': 'b9942e0fde48b382f1dd550fdc5bb9f7a66c34bc', '3ad69e3740e5b8a511213b250d434ad4452cbe85': '54d830f19e7c8b46cd4fd9cd2c3bcecace4b534f', 'e8dfde6bf21f73a98031a93ffd0305e3948d333e': '2c81bd0dd16f766dd4d657b9d32929017b3bf1a9', '74054ba123160bc1132542816987e404f70f0665': '406410481e846c01c624e2fc45b054bad5300c98', 'bb26af69f7f53bdfa35d9466b4a5927585afd72f': '3204dc78a0853af9bc4f113009e8b717e556d378', '7751f0aae46023e1e939c38a228b8c9d0ad16fb9': '0ed0d31096b0fc05246bc182d25ef60551c69f40', '9e8ebf4fb7c2f5012867b586e356771e0607cc39': '532cfc5e16ac2723fc0f4c54be64cd839718978a', '68ea69846222a7edf5a37ee611438b54caa545ec': '2b7d394ec6fe0976af4365b70fc7a6394f3a81b1', 'de2f9c57f752ec1bc0b961b2becc6a8107b866e5': '2e43fb72cfad9054cfe19472422d89a4657184e4', '32783c9084f9c797e7d42e445ce0e027c87b1001': 'b958971ea04a985e7023d2df8a3bcf5de4310d95', '78d4b4766d8e731a753e33da82a1f0bee5f955ae': 'cda5557c70f25cfe022cf232a50a250876ed21c0', '8f0a9d2a84136107085c82cf7860dd83a450d1bb': '7361e8794830c8e0900d6cac6d0f45cd34dc7e3e', '816e5a55be785d58fbbc37e69ed9b46c3b039bc6': '40caf99fde994fc5f92e00bbb2ad833d65bb5541', '60e7d711eecbdf24f0679ab403d7603a3994dfe0': '9fbf53cb3795b05703a01d354db3a3e9b277e61f', '3c618a33adcf21be2199cba5859e5215dbb98fe1': 'c81b93a3c628d674dfcd81d896893d99e45d623f', 'b3ad938dc1978f110277209fa1833790e3e6681b': '78714bd607c736547b181346bb6e7fd7f97664fb', '20b13bfc9fd467d5b5da94e0254f3fe4d9459ed0': '6cac1b777fc42b52aeb801f9f01e030811ed8f12', 'b8d13731ef26871b412385d8c021d0c816edcc21': '96e9a21549a097dcb06ef906120926cb61505df4', '0e410406aa3b8551312cddfd6262a6a0a6ec976f': '7fce43e322cd4f5fb2a2b21bec564f77176eba94', 'f3452710e0748055f2738935a79a9ad3752800af': '68da04561ecc5eb958a5194c42bd2025fa4569e6', '74b118b7c987d0a556d9ece244ca516c454a480b': '4e44421fe91746f501fd668fd49d58c0f4c177dd', '2282afc772a103686954acb87d4cbf9ed4d37fc6': '97d1d4a963c20416f139d557c87ae71fca4cd68a', '6de13c6a7ae7135fe54632882576ddf5e7022f81': 'b6245344627c02ea190329894d017f9ac885096f', '309772d881636411de67cb51c08b1f59875b6793': '9a07f457eb430cd68e54d307e9f3ba06d4c235e3', '06647d9c3fa3db9af53fc47f727f9ba8caab8c6d': '356d27bebc6a385c9ecfed8f78b083f749b4d0e1', '9eff3c142143005d5f48949daa469c7bd8abf290': 'b2db927f73ef53f2c0e3e675936f8928363c1f7a', 'd6aa7b5cb473d88443f70ef9de71a6496a41ca15': 'c69a0942af10818ed0d48abb4159812d6ccd774d', 'c8512515206968fec9a78eb79cc1dc2681dd0773': '95a0c8e7a47768f215940f43b0a1aa0061a2b4f7', 'e0afca390e629f4f83d8b783378697587c75b7c7': '2a90ab7ff7268d2a1563e9ce431525afb302b848', '7c36343c3d39267d6c605fa9ceb74d2f65502483': '4d33339dd0dbc10c1084f0c51997e6ed6818928c', '88650543f2780bcae73545e36ee1ea97d72eefc5': 'be284ea317388861e7665eec2cf3b0ca6caf0751', '41a793733b3e2ac2df0c594f34f345437ba3614c': 'fb4db179c724ccd17c12d5ce4ae1db8d6cbfcd44', 'b405274151e4feedc1422c8e2b6cad46767952de': 'fb3c6522f9fcbc2ba2ea878451ca36682c76a3ec', '8023200435b7e842f48b01474d9af52dc5585b5c': '7b3bf24b59898af80bcd48d7abbba7cc9781b6d1', '1017b163c29f480be527ff2037b3e6c89b840745': 'b4560c1215dad05d7959e0c514e4bc3bffc8de21', '1330d05dc4cbc3d63e81a86f839b38b64736ebd6': '928c52c181cf0e163036487a1fdc38f0cc992df9', 'e76bcc85b3da95b699cd3c037d0e49ee4b19e6b0': '200fafbb87f776b82349dc6439c29e89c5cfbd9e', '7fa3cc8999096c47b6a5f7b9b2cf65f7a4e1fc22': 'ea14127e39ec1069354ccd2d8b19e0baa0614029', '12420626aeac95ab474eab73bca33363e1ddb399': 'ad5867a41a787b8b0041070ce609647ba12ea6f0', 'a6351de1e69a93fae2b8ef6fded8af04e3927257': 'a7709e73cd6e0f9d279a5c4c1462f043480f76f3', '7d5962d20e9ff3260c387a16245b8f71bd44d2b0': '7392b4e8f3d6cc57d2e4dad363722e367f3c2fd2', '9fa185f46f262776da22faec6cbe62d9a0375069': 'c43b62f38400ceef5674100239debd16bee65011', 'd428928c758b8cdac95a9593de473a4637b30d48': '556bba848003a2148abe34c97e4c059467c84035', 'd814824330d34006c9f93e9163bdfa72172892c9': '61b5f92040925acff7e1072588dddade79649230', '8caf2d5ab3c72453964a40308a9ba7ca964d1ffd': 'bb39795a3f8715b9a85d1e9143314ee9c9a6241a', 'ee6597b9023e0be69fea807902d612cfa8a812cf': '1a1c07afcd17f34d28d1642a0a1dc1836188bb17', '709feb228915e7b6c53c322e4101ac102c563b5b': 'e24d73c65f51f24ddba77b1644c713f8b6216e41'}
REFS.update({RUNNER:'99a73f64b82b8117b4acaa7caf086768a115af5f',RECEIPT:'27b3ef61a5afb7a3d98cc4782dee70f8a9870813'})
PACKAGES={
 'ci/b02-canopy-terminal-draft':('e8dfde6bf21f73a98031a93ffd0305e3948d333e',('README.md','canopy-terminal.patch','CanopyPlaybackGateChecks.swift','extract_gate.py','test_candidate.py')),
 'ci/b02-canopy-37-compile-draft':('3ad69e3740e5b8a511213b250d434ad4452cbe85',('README.md','run.py','test_run.py')),
 'ci/b02-real-canopy-failure-draft':(SOURCE,('B02RealCanopyFailureUITests.swift','README.md','adapter.py','evidence.py','prepare.py','test_source.py')),
 'ci/b02-real-canopy-native-runner-draft':(RUNNER,('README.md','lifecycle.py','test_runner.py')),
 'ci/b02-native-receipt-draft':(RECEIPT,('README.md','observation.py','receipt.py','pack_worker.py','run.py','test_receipt.py')),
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
 'ci/archive-live-generated-v5-draft/generated.py':'4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802',
 'ci/strict-swift-filelist-draft/filelist.py':'920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d',
 'ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',
 'ci/b08-native-runner-draft/observation.py':'bd771d49014bfe19475aa4f5b6d087fc027da3d91efa3929e7a90b3c8c60b070',
 'ci/receipt/verify.py':'3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1',
 'ci/a03-normal-receipt-draft/receipt.py':'8063fe0ac09474c1f4dbcee149c5dbfe9f797c776b482fd1f6d391e4ef102421',
 'ci/a03-normal-receipt-draft/setup.py':'91f43f2e30fe2d049e0ba6731fead28bee0002b8c7e1c19cab75817e86b15c3f',
 'ci/combined39-e06-b02-f05-a08-compile-draft/run.py':'82943130b6f1fd8da91910c52c52d6f53389c9c72ab448ab15353aa055e76951',
 'DuoReader/Genesis.mp4':'351a09948bf9865acb613033ca6da0cf7d187419b26a0d287a6a1894c871924e',
 'DuoReader/Assets.xcassets/CanopyRest.imageset/CanopyRest.png':'1d36c17473221c17727a46d2e666d9875c3f72d6d65234119a91ef737a12473f',
 'DuoReader/Assets.xcassets/BookCanopy.imageset/BookCanopy.png':'30a95150d6aa9356debbc6e1699afe25e5b04391f20001f026f254790fa0e82e',
 TEMPLATE:TEMPLATE_SHA,
}
DIR='ci/b02-native-workflow-draft';FILES=('README.md','generate.py','test_generate.py')
NEW='.github/workflows/duo-b02-decoder-failure-original-v1.yml'
MESSAGE='Verify B02 real decoder failure poster and actual entry with one untouched original [duo-b02-decoder-failure-original-v1]'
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
 need(not row(repo,parent,NEW) and not git(repo,'log','--format=%H',SOURCE+'..'+parent,'--',NEW) and not git(repo,'diff','--name-only',BASE,parent,'--',*FORMAL),'new path only/formal unchanged')
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines();counts={}
 for ref,tree in REFS.items():
  need(ref in chain and git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact source freeze and bounded ancestor');git(repo,'merge-base','--is-ancestor',ref,parent)
  counts[ref]=chain.index(ref)+1;need(counts[ref]+8<DEPTH,'bounded512 reserve exhausted')
 need(sha(blob(repo,ACT,TEMPLATE))==TEMPLATE_SHA,'exact prior transport')
 pins=dict(SUPPORT)
 def add(p,h):
  need(p not in pins or pins[p]==h,'contradictory source pin '+p);pins[p]=h
 for folder,(ref,names) in PACKAGES.items():
  need(row(repo,parent,folder)==row(repo,ref,folder),'frozen package tree '+folder)
  for p,h in package(repo,ref,folder,names).items():add(p,h)
 # Exact prior actual36 transitive input pin inventory; no old host tests run.
 template=blob(repo,ACT,TEMPLATE).decode()
 rows=re.findall(r'^          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)$',template,re.M)
 need(len(rows)==126 and len({p for _,p in rows})==126,'exact prior actual36 pin inventory')
 for h,p in rows:
  need(sha(blob(repo,ACT,p))==h,'exact actual36 source byte');add(p,h)
 for p,h in package(repo,parent,DIR,FILES).items():add(p,h)
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed renderer')
 for p,h in pins.items():need(sha(blob(repo,parent,p))==h,'exact pinned support '+p)
 # All pinned source/metadata/ref constraints also run in the shallow CI
 # checkout. No native/test scripts from the historical precedent execute.
 guards=''.join(f'          test "$(git rev-parse --verify HEAD~{n})" = "{r}"\n          git merge-base --is-ancestor {r} HEAD\n          test "$(git rev-parse {r}^{{tree}})" = "{REFS[r]}"\n' for r,n in counts.items())
 guards+=''.join(f'          git ls-tree -r HEAD -- {folder} | cmp - <(git ls-tree -r {ref} -- {folder})\n' for folder,(ref,names) in PACKAGES.items())
 guards+=''.join(f'          test "$(git rev-parse HEAD:{p})" = "{git(repo,"rev-parse",parent+":"+p).decode().strip()}"\n' for p in (*FORMAL,'ci'))
 text=BODY.replace('@PARENT@',parent).replace('@NEW@',NEW).replace('@MESSAGE@',MESSAGE).replace('@RECIPIENT@',RECIPIENT).replace('@BASE@',BASE).replace('@ANCESTRY@',guards.rstrip('\n')).replace('@INPUTS@','\n'.join(f'          {h}  {p}' for p,h in sorted(pins.items())))
 need(text.count('actions/upload-artifact@')==1 and text.count('ci/b02-native-receipt-draft/run.py --repo')==1 and text.count('runs-on: xcode-27')==1 and 'workflow_dispatch' not in text and 'secrets.' not in text and '@PARENT@' not in text,'sole exact native route')
 return text,pins,counts
def verify(repo,parent,head):
 t,_,_=render(repo,parent)
 need(re.fullmatch('[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct-child identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith(b'100644 blob ') and blob(repo,head,NEW)==t.encode(),'exact one-path activation')
BODY=r'''name: B02 actual decoder failure static poster and one original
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
      - name: Verify actual decoder failure and encrypt original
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
          temp="$(mktemp -d "$runner_temp/b02-canopy.XXXXXXXX")"
          trap 'cd /; rm -rf -- "$temp"' EXIT
          export TMPDIR="$temp"
          cd "$temp"
          test "$(pwd -P)" = "$TMPDIR"
          transfer="$runner_temp/b02-canopy-transfer-$GITHUB_RUN_ID"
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
          phase=B02_SOURCE
          env -u PYTHONPATH python3 -I -B ci/b02-real-canopy-failure-draft/prepare.py check --ref "$GITHUB_SHA" 3>&-
          env -u PYTHONPATH python3 -B ci/b02-real-canopy-failure-draft/test_source.py "$PWD" -q 3>&-
          env -u PYTHONPATH python3 -B ci/b02-real-canopy-native-runner-draft/test_runner.py "$PWD" -q 3>&-
          env -u PYTHONPATH python3 -B ci/b02-native-receipt-draft/test_receipt.py "$PWD" "$GITHUB_SHA" -q 3>&-
          test -z "$(git status --short --untracked-files=all)"
          printf 'B02 CANOPY SOURCE ONLY OK\n' >&3
          phase=ENCRYPTOR
          curl --fail --silent --location --proto '=https' --proto-redir '=https' --max-time 90 \
            https://github.com/FiloSottile/age/releases/download/v1.3.1/age-v1.3.1-darwin-arm64.tar.gz -o ../age.tgz
          echo '01120ea2cbf0463d4c6bd767f99f3271bbed1cdc8a9aa718a76ba1fe4f01998b  ../age.tgz' | shasum -a 256 -c -
          tar -C .. -xzf ../age.tgz age/age
          test "$(../age/age --version)" = v1.3.1
          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
          phase=NATIVE
          status=0
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" \
            LANG=en_US.UTF-8 USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" \
            GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 GITHUB_RUN_ID="$GITHUB_RUN_ID" GITHUB_SHA="$GITHUB_SHA" \
            python3 -B ci/b02-native-receipt-draft/run.py --repo "$PWD" --scratch "$temp/native-private" --cipher "$transfer/object.age" --age "$temp/age/age" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA" 3>&- || status=$?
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
          printf 'B02 CANOPY CIPHERTEXT SHA256 %s\n' "$digest" >&3
          printf 'B02 CANOPY SEALED; OPTICAL REVIEW SEPARATE\n' >&3
      - name: Transfer one ciphertext
        id: transfer_ciphertext
        if: ${{ success() && !cancelled() }}
        timeout-minutes: 3
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9
        with:
          name: b02-decoder-failure-original-v1-${{ github.run_id }}
          path: ${{ runner.temp }}/b02-canopy-transfer-${{ github.run_id }}/object.age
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
          test ! -e "$RUNNER_TEMP/b02-canopy-transfer-$GITHUB_RUN_ID/failed"
      - name: Remove only this native transfer
        if: ${{ always() && !cancelled() }}
        timeout-minutes: 1
        shell: bash
        run: |
          set +x
          set -euo pipefail
          exec >/dev/null 2>&1
          [[ "$GITHUB_RUN_ID" =~ ^[0-9]{1,20}$ ]]
          transfer="$RUNNER_TEMP/b02-canopy-transfer-$GITHUB_RUN_ID"
          test ! -L "$transfer"
          if [[ -d "$transfer" ]]; then rm -f -- "$transfer/object.age" "$transfer/failed"; rmdir -- "$transfer"; fi
'''
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('B02_CANOPY_WORKFLOW_SCOPE_ONLY_OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
