"""Dormant independent D04 purge durability diagnostic outer, no native."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/d04-purge-durability-outer-draft';FILES=('README.md','diagnostic.py','generate.py','invoke.py','test_generate.py','test_invoke.py')
NEW='.github/workflows/duo-d04-synthetic-purge-durability-diagnostic.yml';MESSAGE='Verify synthetic selected purge persistence across normal stop and relaunch [duo-d04-synthetic-purge-durability-diagnostic]'
HIST='78e94919ff2500b96f36e271248faf99b0763621';HIST_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0';COMP='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml';COMP_SHA='4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
FREEZES=(('226cae75d6d1144993e5d08d6ae1812d5e6ab1ea','8d56ac14549d661157cc9c097b18ba10463f800d'),('f9111e032d1734ff9175d69ae90ecb6b086a7171','058705dda895f79dec58fc388b2428ca6f88b626'),('63452ab3b7dd11ae38c886190506c486ec0b79c4','0d628a7c713c2604a531173fcc3863a484e41370'),('aa04f94d15169fa9c9ee2a7a3e09982685c7bb5a','c9e4f99d5f0ed553728eb5c6961b1fb53bd26b30'),('a863e5a48a1856b3845cbb356f601d45fe31edba','919e0e454d42c19620d54b19f48707adaa91fe5f'),('73f118fd761b1503bc6a95afa05569e48b4c9db0','14c585c2da5ce53dbdde568a75c9984f4b27818c'))
PRECEDENT='.github/workflows/duo-d04-extracted-purge-leaf-host-v1.yml';PRECEDENT_SHA='c47dcb415faa85774c34163a1f59bce5ac77d61480f5b76319e73b119191f269'
PINS={'ci/compile_inner_ticks.py':'bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4','ci/duo-pose-mapping-diagnostic-draft/diagnostic.py':'ca7ad66d0ad36ba87c154f58035aa0cf22cb746b33cf026474e25d8e1382b24a','ci/archive-live-host-draft/host.py':'944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699','ci/knowledge-two-files-host-draft/host.py':'4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07','ci/e07-consent-native-draft/lifecycle.py':'cb2a32a999181442161f916244ba8e665edc273d72235ea7809c79152cc5e876','ci/archive-live-generated-v5-draft/generated.py':'4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802','ci/knowledge-two-files-lifecycle-draft/prepare_build.py':'4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7','ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f','ci/archive-live-generated-v5-draft/cipher_sha.py':'bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c','ci/d09/seal.py':'906db615efd5539be3cdadcc06d4ed0aaf20ba6c472e7eba0fba4d5b719d3b4f','ci/receipt/verify.py':'3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1','ci/consolidated-42-integration-draft/manifest.json':'b7b423c3c30486bc68a96bc35efd6d3538af48a593e9cfe2d17a4b830fdf4ca6'}
SOURCES=(
('ci/d10-history-boundary-draft',FREEZES[0][0],{'README.md':'3f31c6c6a094238e42afa022243e6f52a74d8301400edc2474fca7626d73a1ba','check.py':'00376dc6d82a17d099f10e5c367cffb9d34a3ef180ab55d8cbc82803e0833f50','history-boundary.patch':'5b976685bfa26a73368e9a5b742ca07de64f5fb83a49902ad6432e9ffc1e5168','test_check.py':'6102a5284089a3756d814a68a54eda12930ca705cb675dae0213bdd57916a615'}),
('ci/d04-purge-leaf-draft',FREEZES[1][0],{'README.md':'d933e7d7328740f4d339a29c16e86eed2b2cf29fb8993498826535f02244fd8b','hashes.json':'d65b11cfb1cc47739f3eeceaeddd1dda6c9c9a4a79e4d1b018eda92ab72770f2','purge-leaf.patch':'a3556a9d0b707bf07cbf727803018bde075d7b2b5c84730055d5f78839055719','test_source.py':'3f35ef8aa217048407e28ee1c2625ffe7877a3d232117bbf83eb1875c28ff6ed'}),
('ci/d04-purge-durability-draft',FREEZES[2][0],{'D04PurgeDurabilityUITests.swift':'770f2817faeae89dd7eb102ca5282115301e1ba1787d79588d966e1122d2b867','fixture.py':'b70e6dc582d140a538308470c213487a2a0a9d85ab0209006b32e3385cea8412','prepare.py':'db77481e6e7f1c7776849ce79ce43c94fd932b7c94496556da1b7bd27a3fc580','test_check.py':'54862290429699d9599993f7c042d687a98a5576b1c0efa879e09a0760a454fa'}),
('ci/d04-purge-durability-native-draft',FREEZES[3][0],{'bridge.py':'cda3bbc4edc95a1eb7af2f6d1d0e7eb1afdc032cb3136e54dea80130918477d6','lifecycle.py':'83b9ccd7bad87299377a65cdacba51a1ef43dd9f9d152da853ebfae046bab829','receipt.py':'f3186a7e1402b1822175c4e631f34df581fa179a7c8f6ba986ebfa0e52fc7bdf','test_native.py':'15539ca992f36f1b9f339270b42b1001043adae7b556e43b1178496296aded3a'}))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular blob '+p);return git(repo,'show',ref+':'+p)
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false' and not row(repo,parent,NEW) and not git(repo,'log','--format=%H',HIST+'..'+parent,'--',NEW),'exact fresh parent')
 for ref,tree in ((HIST,HIST_TREE),*FREEZES):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact historical source tree');git(repo,'merge-base','--is-ancestor',ref,parent)
 for p in PROD:need(row(repo,parent,p)==row(repo,BASE,p),'formal source drift '+p)
 raw=blob(repo,HIST,COMP);need(sha(raw)==COMP_SHA==sha(blob(repo,parent,COMP)),'exact actual compiler template')
 old=raw.decode();pins={}
 block=re.search(r"          cat > ../inputs <<'END'\n(.*?)\n          END",old,re.S)[1]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(repo,HIST,m[2]))==m[1],'old compiler pin');pins[m[2]]=m[1]
 need(len(pins)==126,'exact historical compiler input inventory');pins[COMP]=COMP_SHA
 need(sha(blob(repo,FREEZES[4][0],PRECEDENT))==PRECEDENT_SHA and not git(repo,'log','--format=%H',FREEZES[4][0]+'..'+parent,'--',PRECEDENT),'exact actual extracted D04 host precedent');pins[PRECEDENT]=PRECEDENT_SHA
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
 for r in refs:git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 need(max(counts.values())+8<1024,'bounded1024 insufficient reserve')
 text=f"""name: D09 D04 independent synthetic purge durability diagnostic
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
      - name: D04 synthetic purge persistence and private phase diagnostic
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
          temp="$(mktemp -d "$runner_temp/d04-purge-durable.XXXXXXXX")"
          trap 'cd /; rm -rf -- "$temp"' EXIT
          transfer="$runner_temp/d04-purge-durable-transfer-$GITHUB_RUN_ID"
          mkdir -m 700 "$transfer"
          cd "$temp"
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
 text+=''.join('          git cat-file -e '+r+'^{commit}\n          git merge-base --is-ancestor '+r+' HEAD\n          test "$(git rev-list --count '+r+'..HEAD)" = "'+str(n)+'"\n' for r,n in counts.items())
 text+=''.join('          test "$(git rev-parse '+r+'^{tree})" = "'+t+'"\n' for r,t in ((HIST,HIST_TREE),*FREEZES))
 text+="          cat > ../inputs <<'END'\n"+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+"          END\n          shasum -a 256 -c ../inputs\n"
 text+=f"""          phase=SOURCE_STATIC
          mkdir -m 700 "$temp/regression-tmp"
          export TMPDIR="$(cd "$temp/regression-tmp" && pwd -P)"
          python3 -B ci/d04-purge-durability-draft/test_check.py "$PWD" -q 3>&-
          python3 -B ci/d04-purge-durability-native-draft/test_native.py "$PWD" -q 3>&-
          python3 -B {DIR}/test_invoke.py "$PWD" -q 3>&-
          test -z "$(git status --short --untracked-files=all)"
          printf 'D04 PURGE DURABILITY SOURCE REGRESSIONS OK\\n' >&3
          phase=ENCRYPTOR
          curl --fail --silent --location --proto '=https' --proto-redir '=https' --max-time 90 https://github.com/FiloSottile/age/releases/download/v1.3.1/age-v1.3.1-darwin-arm64.tar.gz -o ../age.tgz
          echo '01120ea2cbf0463d4c6bd767f99f3271bbed1cdc8a9aa718a76ba1fe4f01998b  ../age.tgz' | shasum -a 256 -c -
          tar -C .. -xzf ../age.tgz age/age
          test "$(../age/age --version)" = v1.3.1
          phase=D04_SYNTHETIC_NATIVE
          mkdir -m 700 "$temp/scratch"
          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
          host_rc=0
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 \\
            python3 -I -B {DIR}/invoke.py --repo "$PWD" --scratch "$temp/scratch" --proof "$temp/citation-proof" 3>&- || host_rc=$?
          seal_root="$temp"
          if [[ "$host_rc" != 2 ]]; then
            seal_root="$temp/fallback"
            mkdir -m 700 "$seal_root" "$seal_root/citation-proof"
            python3 -I -B - "$seal_root/citation-proof" "$host_rc" 3>&- <<'D04_FALLBACK'
          import json,pathlib,sys
          root=pathlib.Path(sys.argv[1]);status=int(sys.argv[2])
          report=dict(kind='d04-synthetic-purge-durability-diagnostic-v2',scope='synthetic-purge-normal-stop-relaunch-state-only',syntheticSeed=True,productEvidence=False,recordingAttempted=False,visual='not-evaluated',crashConsistency='not-evaluated',diagnosticCompleted=False,cases=[],phaseLedger=[],setupLedger=[],blocker='UnexpectedInvocationExit',outerError=dict(type='UnexpectedInvocationExit',detail=str(status),returnCode=status))
          (root/'checks.json').write_text(json.dumps(report,sort_keys=True)+'\\n')
          (root/'run.log').write_text('D04 invocation incomplete; no synthetic-native proof.\\n')
          D04_FALLBACK
          fi
          phase=SEAL
          cd "$seal_root"
          python3 -I -B - 3>&- <<'D04_ALLOWLIST'
          import pathlib,stat
          root=pathlib.Path('citation-proof')
          assert root.is_dir() and not root.is_symlink()
          names={{p.name for p in root.iterdir()}}
          assert {{'checks.json','run.log'}}<=names<={{'checks.json','run.log','toolchain.txt'}}
          for p in root.iterdir():
              s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=32<<20
          D04_ALLOWLIST
          python3 -I -B "$temp/repo/ci/d09/seal.py" fail "$GITHUB_RUN_ID" "$GITHUB_SHA" 3>&- | "$temp/age/age" --encrypt --recipient "$RECIPIENT" -o "$temp/private.age" 3>&-
          test -s "$temp/private.age"
          [[ -f "$temp/private.age" && ! -L "$temp/private.age" ]]
          mv "$temp/private.age" "$transfer/object.age"
          test "$(find "$transfer" -mindepth 1 -maxdepth 1 | wc -l | tr -d ' ')" = 1
          cipher_sha="$(python3 -I -B "$temp/repo/ci/archive-live-generated-v5-draft/cipher_sha.py" "$transfer/object.age" 3>&-)"
          [[ "$cipher_sha" =~ ^[a-f0-9]{{64}}$ ]]
          printf 'SEALED %s\\n' "$cipher_sha" >&3
          printf 'D04 SYNTHETIC DIAGNOSTIC NOT PRODUCT PASS\\n' >&3
      - name: Transfer one diagnostic ciphertext
        id: transfer_ciphertext
        if: ${{{{ success() && !cancelled() }}}}
        timeout-minutes: 3
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9
        with:
          name: d09-d04-synthetic-purge-durability-diagnostic-${{{{ github.run_id }}}}
          path: ${{{{ runner.temp }}}}/d04-purge-durable-transfer-${{{{ github.run_id }}}}/object.age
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
          runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"
          transfer="$runner_temp/d04-purge-durable-transfer-$GITHUB_RUN_ID"
          test ! -L "$transfer"
          if [[ -d "$transfer" ]]; then rm -f -- "$transfer/object.age"; rmdir -- "$transfer"; fi
"""
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact activation identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact direct-child scope')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('D10 SYNTHETIC STARTUP OUTER SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
