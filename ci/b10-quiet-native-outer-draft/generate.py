"""Dormant independent B10 phone cover diagnostic outer, no native."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/b10-quiet-native-outer-draft';FILES=('README.md','diagnostic.py','generate.py','invoke.py','test_generate.py','test_invoke.py')
NEW='.github/workflows/duo-b10-phone-cover-quiet-diagnostic.yml';MESSAGE='Verify exact ordinary phone cover quiet policy with private diagnostics [duo-b10-phone-cover-quiet-diagnostic]'
HIST='78e94919ff2500b96f36e271248faf99b0763621';HIST_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0';COMP='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml';COMP_SHA='4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
FREEZES=(('73f118fd761b1503bc6a95afa05569e48b4c9db0', '14c585c2da5ce53dbdde568a75c9984f4b27818c'), ('d5764651361f335e6152e507a1995969e722b157', '12797d130359325242a8183e1bfe8090054798ba'), ('7751f0aae46023e1e939c38a228b8c9d0ad16fb9', '0ed0d31096b0fc05246bc182d25ef60551c69f40'), ('c16ee711c7c336e8fff9986312ef790c17799974', '98afa4b3783f156d7de53c7b5ae0647a3b8d64c2'))
PINS={'ci/compile_inner_ticks.py': 'bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4', 'ci/duo-pose-mapping-diagnostic-draft/diagnostic.py': 'ca7ad66d0ad36ba87c154f58035aa0cf22cb746b33cf026474e25d8e1382b24a', 'ci/archive-live-host-draft/host.py': '944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699', 'ci/knowledge-two-files-host-draft/host.py': '4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07', 'ci/e07-consent-native-draft/lifecycle.py': 'cb2a32a999181442161f916244ba8e665edc273d72235ea7809c79152cc5e876', 'ci/archive-live-generated-v5-draft/generated.py': '4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802', 'ci/knowledge-two-files-lifecycle-draft/prepare_build.py': '4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7', 'ci/exact-uuid-cleanup-v2-draft/cleanup.py': '1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f', 'ci/archive-live-generated-v5-draft/cipher_sha.py': 'bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c', 'ci/d09/seal.py': '906db615efd5539be3cdadcc06d4ed0aaf20ba6c472e7eba0fba4d5b719d3b4f', 'ci/receipt/verify.py': '3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1', 'ci/d10-startup-catalog-native-draft/bridge.py': 'd2526cedb7d781e395b6c3db89c7d8219c7e00fbd98a09f52503ec5232ee10b0', 'ci/d10-startup-catalog-native-draft/lifecycle.py': '507e5988fddbc073728aa44df953fe9dce069ed80b4dcaef22e774059675c4e5', 'ci/b08-native-runner-draft/observation.py': 'bd771d49014bfe19475aa4f5b6d087fc027da3d91efa3929e7a90b3c8c60b070', 'ci/strict-swift-filelist-draft/filelist.py': '920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d', 'ci/modular-compile-final-audit-draft/audit.py': '17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927', 'ci/modular-compile-gate-draft/gate.py': '032bb34a89ae82eb36dc8fd0c41c124e75e16ee6d52fd520f551a58c0e05cdb4', 'ci/duo-pose-afterboot-retry-draft/run.py': '9adc991d3d3691675c7815f69a936ec899c5d732b556507b3ebb4730c42e311b'}
SOURCES=(('ci/b10-closing-quiet-draft', '73f118fd761b1503bc6a95afa05569e48b4c9db0', {'README.md': 'a7e490cd840d23fe65d8bc073dfa560529d878577634177dddde53796ab32273', 'closing-quiet.patch': 'aa2b43b2c666d03442f687854adddaecc07312e0398b50267bb38d82783875ad', 'test_source.py': '52d012006133b5bd75012677a0e52c1262248f290663eb26a5c66b69635a588b'}), ('ci/b10-cover-audit-draft', '73f118fd761b1503bc6a95afa05569e48b4c9db0', {'README.md': '111bfb5f51e051d86945fa9347f591e5b716d5f9c43c53fae11b4b0fa51c296d', 'cover-audit.patch': 'a86eda9b455839051e8162c5559e325d57a64d57c776c2418c257d11acbf81c5', 'test_source.py': 'dd94ced2733fd5c153e09af13b61b321760c167d41f6914e115f31d1eda91837'}), ('ci/b10-quiet-native-draft', '73f118fd761b1503bc6a95afa05569e48b4c9db0', {'B10QuietCoverUITests.swift': '7cc1407b1b27d142fb66f435760a1c878983a201ad4e528c905a2aa0f7bbf8b9', 'README.md': '50efbc61619449c05aa315f73af588bc61a5b2f4130576b85fffba8e8ffb70a0', 'adapter.py': 'e22a89a479418ffc33b0ad85be94fd5af35c1e60ff7eb149709ccaedf5bc5ee3', 'bridge.py': '494b84b1b38b0c766382ae73ffc704359c60263b4070d4af04a8e9a097902871', 'test_adapter.py': 'e0838b1ebc745f640d61ccab3061d521c5ee42386d7d41dc8c236c496edd2896', 'test_bridge.py': '121b1a6dd235f20a1108ca0bb195b97bf6da6618abd7dc5e393bb3c48bc4f15b'}), ('ci/b10-quiet-native-runner-draft', 'd5764651361f335e6152e507a1995969e722b157', {'README.md': '0c77f58900cea0fe6edbd7a051018089dd8fd2967b58b58414f8458f5b13f066', 'lifecycle.py': '493afd8ee02a809b5bf44578582ace0f74137119c4f3e60e5e2940dd7fc4258b', 'prepare.py': 'b08f6d6bbcf1d5231d2569d4963d91a745661106fa8a30d19e2ac1a643295125', 'receipt.py': 'bee6199b036d12f73cbdb3d8616a9f9897ff2c24bd1362e2aadc4ac4d8f4b2ee', 'state_replay.py': '51527b17fd59877588ba81cd402796c3b640c7bb86dde5ea89c4b6548276b137', 'test_native.py': '563c70fdb5cfc4e6f41ded492f5cfe12f7ffcd140210496f76ce71c481737ffa'}), ('ci/duo-pose-metal-toolchain-draft', '7751f0aae46023e1e939c38a228b8c9d0ad16fb9', {'README.md': '9bcea6409e510f32b5ec706a9abade78b785aeaa360497e8a0e2f550e26dfaff', 'diagnostic.py': '83fceb74fd34aceaaf9528e8ead3118b52cf4e057146fb027a7fefac1544dbf1', 'run.py': '337a6ffffed3198f9dde1b31bddd7e1fa436251e604757e7c62ba4789d0aad05', 'test_metal.py': 'b6df5aad0ade675aed1594ffe69e844e137f4e4f255dab4b06d88564ac311740'}))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular blob '+p);return git(repo,'show',ref+':'+p)
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse',parent).decode().strip()==parent and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false' and not row(repo,parent,NEW) and not git(repo,'log','--format=%H',FREEZES[1][0]+'..'+parent,'--',NEW),'exact fresh parent')
 for ref,tree in ((HIST,HIST_TREE),*FREEZES):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact historical source tree');git(repo,'merge-base','--is-ancestor',ref,parent)
 for p in PROD:need(row(repo,parent,p)==row(repo,BASE,p),'formal source drift '+p)
 raw=blob(repo,HIST,COMP);need(sha(raw)==COMP_SHA==sha(blob(repo,parent,COMP)),'exact actual compiler template')
 old=raw.decode();pins={}
 block=re.search(r"          cat > ../inputs <<'END'\n(.*?)\n          END",old,re.S)[1]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(repo,HIST,m[2]))==m[1],'old compiler pin');pins[m[2]]=m[1]
 need(len(pins)==126,'exact historical compiler input inventory');pins[COMP]=COMP_SHA
 def add(p,h):
  need((p not in pins or pins[p]==h) and sha(blob(repo,parent,p))==h,'exact input drift '+p);pins[p]=h
 for p,h in list(pins.items())+list(PINS.items()):add(p,h)
 for folder,ref,hashes in SOURCES:
  need(row(repo,parent,folder)==row(repo,ref,folder),'exact frozen folder '+folder)
  need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines())=={folder+'/'+n for n in hashes},'exact source inventory')
  for n,h in hashes.items():add(folder+'/'+n,h)
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in FILES},'exact outer inventory')
 for p in own:raw=blob(repo,parent,p);need((repo/p).read_bytes()==raw,'exact tracked outer source');pins[p]=sha(raw)
 lines=old.split('          # BEGIN PINNED BASELINE ANCESTRY\n',1)[1].split('          # END PINNED BASELINE ANCESTRY',1)[0].strip('\n').splitlines()
 refs=[]
 for line in lines[::3]:
  m=re.fullmatch(r'          git cat-file -e ([a-f0-9]{40})\^\{commit\}',line);need(m and m[1] not in refs,'exact old ancestry list');refs.append(m[1])
 refs=list(dict.fromkeys([*refs,HIST,*(r for r,_ in FREEZES)]));counts={}
 chain=git(repo,'rev-list','--first-parent','--max-count=511',parent).decode().splitlines()
 for r in refs:
  need(r in chain,'exact first-parent ancestor absent');git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=chain.index(r)+1
 need(max(counts.values())+8<512,'bounded512 insufficient reserve')
 text=f"""name: D09 B10 independent ordinary phone cover policy diagnostic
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
    timeout-minutes: 85
    steps:
      - name: B10 phone cover policy and private phase diagnostic
        env:
          RECIPIENT: age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg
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
          temp="$(mktemp -d "$runner_temp/b10-cover.XXXXXXXX")"
          trap 'cd /; rm -rf -- "$temp"' EXIT
          transfer="$runner_temp/b10-cover-transfer-$GITHUB_RUN_ID"
          mkdir -m 700 "$transfer"
          cd "$temp"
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
 text+=''.join('          git cat-file -e '+r+'^{commit}\n          git merge-base --is-ancestor '+r+' HEAD\n          test "$(git rev-parse --verify HEAD~'+str(n)+')" = "'+r+'"\n' for r,n in counts.items())
 text+=''.join('          test "$(git rev-parse '+r+'^{tree})" = "'+t+'"\n' for r,t in ((HIST,HIST_TREE),*FREEZES))
 text+="          cat > ../inputs <<'END'\n"+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+"          END\n          shasum -a 256 -c ../inputs\n"
 text+=f"""          phase=SOURCE_STATIC
          mkdir -m 700 "$temp/regression-tmp"
          export TMPDIR="$(cd "$temp/regression-tmp" && pwd -P)"
          python3 -B ci/b10-quiet-native-runner-draft/test_native.py "$PWD" -q 3>&-
          python3 -B {DIR}/test_invoke.py "$PWD" -q 3>&-
          test -z "$(git status --short --untracked-files=all)"
          printf 'B10 COVER SOURCE REGRESSIONS OK\\n' >&3
          phase=ENCRYPTOR
          curl --fail --silent --location --proto '=https' --proto-redir '=https' --max-time 90 https://github.com/FiloSottile/age/releases/download/v1.3.1/age-v1.3.1-darwin-arm64.tar.gz -o ../age.tgz
          echo '01120ea2cbf0463d4c6bd767f99f3271bbed1cdc8a9aa718a76ba1fe4f01998b  ../age.tgz' | shasum -a 256 -c -
          tar -C .. -xzf ../age.tgz age/age
          test "$(../age/age --version)" = v1.3.1
          phase=B10_PHONE_NATIVE
          mkdir -m 700 "$temp/scratch"
          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
          host_rc=0
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 \\
            python3 -I -B {DIR}/invoke.py --repo "$PWD" --scratch "$temp/scratch" --proof "$temp/citation-proof" 3>&- || host_rc=$?
          seal_root="$temp"
          if [[ "$host_rc" != 2 ]]; then
            seal_root="$temp/fallback"
            mkdir -m 700 "$seal_root" "$seal_root/citation-proof"
            python3 -I -B - "$seal_root/citation-proof" "$host_rc" 3>&- <<'B10_FALLBACK'
          import json,pathlib,sys
          root=pathlib.Path(sys.argv[1]);status=int(sys.argv[2])
          report=dict(kind='b10-phone-cover-policy-outer-v1',scope='ordinary-phone-cover-policy-00-01-only',productEvidence=False,recordingAttempted=False,opticalEvidence=False,physicalDeviceEvidence=False,systemSettingChanged=False,diagnosticCompleted=False,setupLedger=[],setupCommands=[],metalReport={{}},native=None,blocker='UnexpectedInvocationExit',outerError=dict(type='UnexpectedInvocationExit',detail=str(status),returnCode=status))
          (root/'checks.json').write_text(json.dumps(report,sort_keys=True)+'\\n')
          (root/'run.log').write_text('B10 invocation incomplete; no actual phone cover proof.\\n')
          B10_FALLBACK
          fi
          phase=SEAL
          cd "$seal_root"
          python3 -I -B - 3>&- <<'B10_ALLOWLIST'
          import pathlib,stat
          root=pathlib.Path('citation-proof')
          assert root.is_dir() and not root.is_symlink()
          names={{p.name for p in root.iterdir()}}
          assert {{'checks.json','run.log'}}<=names<={{'checks.json','run.log','toolchain.txt'}}
          for p in root.iterdir():
              s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=32<<20
          B10_ALLOWLIST
          python3 -I -B "$temp/repo/ci/d09/seal.py" fail "$GITHUB_RUN_ID" "$GITHUB_SHA" 3>&- | "$temp/age/age" --encrypt --recipient "$RECIPIENT" -o "$temp/private.age" 3>&-
          test -s "$temp/private.age"
          [[ -f "$temp/private.age" && ! -L "$temp/private.age" ]]
          mv "$temp/private.age" "$transfer/object.age"
          test "$(find "$transfer" -mindepth 1 -maxdepth 1 | wc -l | tr -d ' ')" = 1
          cipher_sha="$(python3 -I -B "$temp/repo/ci/archive-live-generated-v5-draft/cipher_sha.py" "$transfer/object.age" 3>&-)"
          [[ "$cipher_sha" =~ ^[a-f0-9]{{64}}$ ]]
          printf 'SEALED %s\\n' "$cipher_sha" >&3
          printf 'B10 PHONE DIAGNOSTIC NOT PRODUCT PASS\\n' >&3
      - name: Transfer one diagnostic ciphertext
        id: transfer_ciphertext
        if: ${{{{ success() && !cancelled() }}}}
        timeout-minutes: 3
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9
        with:
          name: d09-b10-phone-cover-quiet-diagnostic-${{{{ github.run_id }}}}
          path: ${{{{ runner.temp }}}}/b10-cover-transfer-${{{{ github.run_id }}}}/object.age
          retention-days: 1
          compression-level: 0
          if-no-files-found: error
      - name: Preserve intentional diagnostic failure and actual transfer identity
        if: ${{{{ !cancelled() }}}}
        timeout-minutes: 1
        env:
          TRANSFER_OUTCOME: ${{{{ steps.transfer_ciphertext.outcome }}}}
          TRANSFER_ID: ${{{{ steps.transfer_ciphertext.outputs['artifact-id'] }}}}
          TRANSFER_DIGEST: ${{{{ steps.transfer_ciphertext.outputs['artifact-digest'] }}}}
        shell: bash
        run: |
          set +x
          set -euo pipefail
          exec >/dev/null 2>&1
          test "$TRANSFER_OUTCOME" = success
          [[ "$TRANSFER_ID" =~ ^[1-9][0-9]*$ ]]
          [[ "$TRANSFER_DIGEST" =~ ^[a-f0-9]{{64}}$ ]]
          exit 1
      - name: Remove only this run ciphertext
        if: ${{{{ always() && !cancelled() }}}}
        timeout-minutes: 1
        shell: bash
        run: |
          set +x
          set -euo pipefail
          exec >/dev/null 2>&1
          [[ "$GITHUB_RUN_ID" =~ ^[0-9]{{1,20}}$ ]]
          transfer="$RUNNER_TEMP/b10-cover-transfer-$GITHUB_RUN_ID"
          test ! -L "$transfer"
          if [[ -d "$transfer" ]]; then rm -f -- "$transfer/object.age"; rmdir -- "$transfer"; fi
"""
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact activation identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact direct-child scope')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('B10 PHONE COVER OUTER SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
