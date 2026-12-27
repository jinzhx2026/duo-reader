"""Dormant independent exact F02/F03 Apple host regression, compile-style ciphertext."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
V1_DIR='ci/f02-f03-host-workflow-draft'
DIR='ci/f02-f03-host-workflow-v2-draft';FILES=('README.md','generate.py','test_generate.py')
V1_EXEC='ci/f02-f03-host-execution-draft'
EXEC='ci/f02-f03-host-execution-v2-draft'
V1_WORKFLOW='.github/workflows/duo-f02-f03-exact-host-regression.yml';V1_WORKFLOW_SHA='f439baa3551f6edceed0c03c011eccc06b7f390a32000c3606e62cf19db80f49'
V1_MESSAGE='Verify exact F02 snapshot and F03 admitted-hit Swift host regressions [duo-f02-f03-exact-host-regression]'
V1_ACT='37c25886fc9aeb29bb3998f0914a94bc927b97b7';V1_PARENT='69d85438d4f126f2f2b53712b743d1c182ea3dbb'
NEW='.github/workflows/duo-f02-f03-exact-host-regression-v2.yml';MESSAGE='Verify exact F02 F03 Swift host regressions with observed Xcode RC SDK identity [duo-f02-f03-exact-host-regression-v2]'
HIST='78e94919ff2500b96f36e271248faf99b0763621';HIST_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0';COMP='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml';COMP_SHA='4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
FREEZES=(('226cae75d6d1144993e5d08d6ae1812d5e6ab1ea','8d56ac14549d661157cc9c097b18ba10463f800d'),('953fba5e9af4a768ce534b425882782e0fc56a31','c6c9c48d16f0ab8a8ab8d49e3510599ad6a2b0ac'),('4d5bac7f6c75ddf61701675e82fcaa239083fc8f','796853680072cd3f6e0c52d3cfd2c5c3a736424c'),('59cfb8fc7682b575150d6cb177b0bcd0f4bc3e4f','5dd2131a42f3f35f03d0bda04e4817d06539504f'),('d510b86eb2cd6ab18ec896d71fa3c2fddb0ae95c','45c6182172c454a6cc69c47f117f478f2fc23dda'),(V1_PARENT,'b5a49e9a902956cc0c57c2a078aadab7b6f21ec4'),(V1_ACT,'001125d8c01a1f339844e5622636b97226cda84e'),('768fd688631335f88d94c93edb14aa2e116ff529','f8fc51bbe168398ff8458357111fd77a73e197ee'))
PINS={'ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f','ci/archive-live-generated-v5-draft/cipher_sha.py':'bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c','ci/combined39-b-early-receiver-draft/verify.py':'d72d63aae2290abd3e92124d5c15c4c6effbe9f4a782e86f33a5a5f03392965b','ci/receipt/verify.py':'3146c2e1c472c573e440ba8fc5335c5a8385acf54689b6086538b54c107c7aa1'}
PINS[V1_WORKFLOW]=V1_WORKFLOW_SHA
SOURCES=(
 ('ci/f03-cold-count-draft',FREEZES[0][0],{'ColdCountCheck.swift':'56a3515d9c7fa1e729d720a6ba358efaea85d9a1ed70dc237dcab22ed3cdbf03','README.md':'2772ccae2c9537e003ccff6bcd863b14b53aeef45f15bf99474f63c077c4c735','cold-count.patch':'4eda8ff6d7a704abb31b477ca33cc7607bb87dc287b0d4c039cc313f37eb07c2','test_cold_count.py':'3e49c33c6c2ba240548075169da685ee59c14b4c86f25039b85dd74e3dba3af9'}),
 ('ci/f02-same-byte-snapshot-draft',FREEZES[1][0],{'README.md':'6eec3743bdc1ce54c22903034103cd32a61d4c5f1b4af1fdec620e570f42b1f6','same-byte-after-f03.patch':'601d7abb9a322cdd29c0428116813364a689b6369d3987aed5c258ad76f603f2','same-byte.patch':'6db808aa0ba3d2866125ea9d504c0575cb255c59bc7dffa3972f5ec328d418d8','test_source.py':'197a25a88bf668d999144b80e99c698d81dfc848ed4b36837a8946d95362d0dc'}),
 ('ci/f03-admitted-hit-cap-draft',FREEZES[1][0],{'README.md':'a100da9afadb415fa574916870c42e688e52d2b550853824c7ff7a6503cfe5ef','admitted-hit-cap.patch':'9634f0bdab26f379b98ac2041f9c424fde90665c12da259b0ebaf02ca88f035a','test_source.py':'ebb1a80a8fc233d1774ea526517bd96105e13932be6d38d905817c0b843c7d50'}),
 ('ci/f02-f03-host-fixture-draft',FREEZES[2][0],{'README.md':'1594b55edebd0a96dd6d7f38e066b994acf07ed3ee50a6fa9bd7033252590b48','AdmittedHitCapCheck.swift':'deb28a2bd88fd8e7086bb4f569a202f6f9eb5f5297028c2b27d62347a7e955b3','SyntheticImportedBook.swift':'9efd1df768e1e3ef359f5f0240abad212726a66f003a1682d77fa0e1d39618bb'}),
 ('ci/f02-snapshot-swap-host-draft',FREEZES[2][0],{'README.md':'18dc374301777c8b95ac59b25c7194921c782fd185331624acc45e237ceb2cb9','F02SnapshotSwapCheck.swift':'6391bbc10188e37d05d9d2193e42814adafdc86d9ba0f0c27463e56757647dbd','test_contract.py':'d21ea054771d0e1754018b156d570b87eb3fb299e324aea65917d9decb78d42a'}),
 (V1_EXEC,FREEZES[3][0],{'README.md':'d015aec31002ba6c63056a5f8b827faed65f144e44ec12f439c68343f999d41a','invoke.py':'9a52382e31efa055a8d7114093ca10267513102ca219a5804d9a5530f8960070','receipt.py':'55f3a1f0e2168a77fc1eeac521f4d2a8745398de8d617b7675bf478cc36beecb','test_execution.py':'3a04c4e832816db7500d051248e662da0a2ba95f7d3a81b3e36602a2697d1251'}),
 (V1_DIR,FREEZES[4][0],{'README.md':'27e0d1db8cc9e9ae7a6452505bb5279ab30ea4255e2105d168c4b56c47ca3a34','generate.py':'1fb730af221cc38523ad2025032c5c2fba958a0cdd79e4498af439a6949ddabf','test_generate.py':'0f438798d723952839b35efef4d995d4d466e9c4071bf0cf5ef939a965eee316'}),
 (EXEC,FREEZES[7][0],{'README.md':'d347ba6e93a6a433558cdd031e93a861929b3d9263d47d6517f343b7fe120356','invoke.py':'e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d','receipt.py':'a48829de3fa3a0a998a06ede9ce293588758bd9484036464f38a3c1dfc1fdb7b','test_execution.py':'cc2ec7629198217d571f73fcf20d93bc86a5a2aaae0dce232c5ff142c63269bd'}))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular blob '+p);return git(repo,'show',ref+':'+p)
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false' and git(repo,'rev-parse',parent).decode().strip()==parent and not row(repo,parent,NEW) and not git(repo,'log','--format=%H',FREEZES[2][0]+'..'+parent,'--',NEW),'exact fresh parent')
 for ref,tree in ((HIST,HIST_TREE),*FREEZES):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact historical source tree');git(repo,'merge-base','--is-ancestor',ref,parent)
 need(git(repo,'show','-s','--format=%P',V1_ACT).decode().strip()==V1_PARENT and git(repo,'show','-s','--format=%B',V1_ACT).decode().rstrip('\n')==V1_MESSAGE and git(repo,'diff','--no-renames','--name-status',V1_PARENT,V1_ACT,'--').decode().strip()=='A\t'+V1_WORKFLOW,'exact previous V1 activation')
 previous=blob(repo,V1_ACT,V1_WORKFLOW);need(sha(previous)==V1_WORKFLOW_SHA==sha(blob(repo,parent,V1_WORKFLOW)) and not git(repo,'log','--format=%H',V1_ACT+'..'+parent,'--',V1_WORKFLOW),'exact unmodified previous V1 workflow')
 for p in PROD:need(row(repo,parent,p)==row(repo,BASE,p),'formal source drift '+p)
 raw=blob(repo,HIST,COMP);need(sha(raw)==COMP_SHA==sha(blob(repo,parent,COMP)),'exact historical compiler template')
 old=raw.decode();pins={}
 block=re.search(r"          cat > ../inputs <<'END'\n(.*?)\n          END",old,re.S)[1]
 for line in block.splitlines():
  m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',line);need(m and m[2] not in pins and sha(blob(repo,HIST,m[2]))==m[1],'old compiler pin');pins[m[2]]=m[1]
 need(len(pins)==126,'exact prior compiler inventory');pins[COMP]=COMP_SHA
 def add(p,h):
  need((p not in pins or pins[p]==h) and sha(blob(repo,parent,p))==h,'exact input drift '+p);pins[p]=h
 for p,h in list(pins.items())+list(PINS.items()):add(p,h)
 for folder,ref,hashes in SOURCES:
  need(row(repo,parent,folder)==row(repo,ref,folder),'exact frozen folder '+folder)
  need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',folder).decode().splitlines())=={folder+'/'+n for n in hashes},'exact source inventory')
  for n,h in hashes.items():add(folder+'/'+n,h)
 own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+n for n in FILES},'exact outer inventory')
 for p in own:pins[p]=sha(blob(repo,parent,p))
 need(blob(repo,parent,DIR+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator')
 lines=old.split('          # BEGIN PINNED BASELINE ANCESTRY\n',1)[1].split('          # END PINNED BASELINE ANCESTRY',1)[0].strip('\n').splitlines();refs=[]
 for line in lines[::3]:
  m=re.fullmatch(r'          git cat-file -e ([a-f0-9]{40})\^\{commit\}',line);need(m and m[1] not in refs,'exact old ancestry list');refs.append(m[1])
 refs=list(dict.fromkeys([*refs,HIST,*(r for r,_ in FREEZES)]));counts={}
 for r in refs:git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 need(max(counts.values())+8<512,'bounded512 reserve')
 text=f"""name: F02 F03 exact Apple Swift host regressions V2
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
    timeout-minutes: 40
    steps:
      - name: Exact F02 F03 Swift host regressions V2 and private diagnostic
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
          [[ "$GITHUB_RUN_ID" =~ ^[1-9][0-9]{{0,19}}$ ]]
          [[ "$GITHUB_SHA" =~ ^[a-f0-9]{{40}}$ ]]
          runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"
          temp="$(mktemp -d "$runner_temp/f02-f03-host-v2.XXXXXXXX")"
          trap 'cd /; rm -rf -- "$temp"' EXIT
          transfer="$runner_temp/f02-f03-host-v2-transfer-$GITHUB_RUN_ID"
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
 text+=''.join('          git cat-file -e '+r+'^{commit}\n          git merge-base --is-ancestor '+r+' HEAD\n          test "$(git rev-list --count '+r+'..HEAD)" = "'+str(n)+'"\n' for r,n in counts.items())
 text+=''.join('          test "$(git rev-parse '+r+'^{tree})" = "'+t+'"\n' for r,t in ((HIST,HIST_TREE),*FREEZES))
 text+="          cat > ../inputs <<'END'\n"+''.join('          '+h+'  '+p+'\n' for p,h in sorted(pins.items()))+"          END\n          shasum -a 256 -c ../inputs\n"
 text+=f"""          phase=SOURCE_STATIC
          mkdir -m 700 "$temp/regression-tmp"
          export TMPDIR="$(cd "$temp/regression-tmp" && pwd -P)"
          python3 -B {EXEC}/test_execution.py "$PWD" -q 3>&-
          test -z "$(git status --short --untracked-files=all)"
          printf 'F02 F03 EXACT HOST REGRESSION V2 SOURCE ONLY OK\\n' >&3
          phase=ENCRYPTOR
          curl --fail --silent --location --proto '=https' --proto-redir '=https' --max-time 90 https://github.com/FiloSottile/age/releases/download/v1.3.1/age-v1.3.1-darwin-arm64.tar.gz -o ../age.tgz
          echo '01120ea2cbf0463d4c6bd767f99f3271bbed1cdc8a9aa718a76ba1fe4f01998b  ../age.tgz' | shasum -a 256 -c -
          tar -C .. -xzf ../age.tgz age/age
          test "$(../age/age --version)" = v1.3.1
          phase=HOST_REGRESSION
          mkdir -m 700 "$temp/scratch"
          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
          rc=0
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 GITHUB_RUN_ID="$GITHUB_RUN_ID" GITHUB_SHA="$GITHUB_SHA" \\
            python3 -I -B {EXEC}/invoke.py --repo "$PWD" --scratch "$temp/scratch" --out "$temp/scratch/report.json" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA" 3>&- || rc=$?
          phase=SEAL
          status=blocked
          if [[ "$rc" = 0 ]]; then status=complete; fi
          plain="$temp/scratch/report.json"
          if [[ "$rc" != 0 && "$rc" != 1 ]] || [[ ! -f "$plain" || -L "$plain" ]]; then
            status=blocked
            plain="$temp/scratch/fallback.json"
            python3 -I -B - "$plain" "$GITHUB_RUN_ID" "$GITHUB_SHA" 3>&- <<'HOST_FALLBACK'
          import json,sys
          with open(sys.argv[1],'x') as f:json.dump(dict(schema='F02-F03-EXACT-HOST-REGRESSION-2',run=sys.argv[2],commit=sys.argv[3],status='blocked',phaseLedger=[],blocker='UnexpectedInvocationExit'),f,sort_keys=True,separators=(',',':'),ensure_ascii=False)
          HOST_FALLBACK
          fi
          python3 -I -B - "$plain" "$status" "$GITHUB_RUN_ID" "$GITHUB_SHA" 3>&- <<'HOST_ENVELOPE'
          import json,pathlib,stat,sys
          p=pathlib.Path(sys.argv[1]);s=p.lstat()
          assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=1<<20
          r=json.loads(p.read_bytes())
          assert (r['schema'],r['status'],r['run'],r['commit'])==('F02-F03-EXACT-HOST-REGRESSION-2',sys.argv[2],sys.argv[3],sys.argv[4])
          assert ('result' in r)==(r['status']=='complete')
          HOST_ENVELOPE
          "$temp/age/age" --encrypt --recipient "$RECIPIENT" -o "$transfer/diagnostics.age" < "$plain" 3>&-
          [[ -s "$transfer/diagnostics.age" && -f "$transfer/diagnostics.age" && ! -L "$transfer/diagnostics.age" ]]
          test "$(find "$transfer" -mindepth 1 -maxdepth 1 | wc -l | tr -d ' ')" = 1
          cipher_sha="$(python3 -I -B ci/archive-live-generated-v5-draft/cipher_sha.py "$transfer/diagnostics.age" 3>&-)"
          [[ "$cipher_sha" =~ ^[a-f0-9]{{64}}$ ]]
          printf 'F02_F03_HOST_REGRESSION_V2 %s %s\\n' "$status" "$cipher_sha" >&3
          if [[ "$status" = blocked ]]; then touch "$runner_temp/f02-f03-host-v2-failed-$GITHUB_RUN_ID"; fi
      - name: Transfer only host regression ciphertext
        id: transfer_ciphertext
        if: ${{{{ success() && !cancelled() }}}}
        timeout-minutes: 3
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9
        with:
          name: f02-f03-exact-host-regression-v2-${{{{ github.run_id }}}}
          path: ${{{{ runner.temp }}}}/f02-f03-host-v2-transfer-${{{{ github.run_id }}}}/diagnostics.age
          retention-days: 1
          compression-level: 0
          if-no-files-found: error
      - name: Preserve actual host regression and transfer outcome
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
          test ! -e "$RUNNER_TEMP/f02-f03-host-v2-failed-$GITHUB_RUN_ID"
      - name: Remove only this host regression transfer
        if: ${{{{ always() && !cancelled() }}}}
        timeout-minutes: 1
        shell: bash
        run: |
          set +x
          set -euo pipefail
          exec >/dev/null 2>&1
          [[ "$GITHUB_RUN_ID" =~ ^[1-9][0-9]{{0,19}}$ ]]
          transfer="$RUNNER_TEMP/f02-f03-host-v2-transfer-$GITHUB_RUN_ID"
          test ! -L "$transfer"
          if [[ -d "$transfer" ]]; then rm -f -- "$transfer/diagnostics.age"; rmdir -- "$transfer"; fi
          rm -f -- "$RUNNER_TEMP/f02-f03-host-v2-failed-$GITHUB_RUN_ID"
"""
 expected=previous.decode().split('          phase=SOURCE_STATIC\n',1)[1]
 for a,b in ((V1_EXEC,EXEC),('f02-f03-host-transfer-','f02-f03-host-v2-transfer-'),('f02-f03-host-failed-','f02-f03-host-v2-failed-'),('name: f02-f03-exact-host-regression-','name: f02-f03-exact-host-regression-v2-'),('F02-F03-EXACT-HOST-REGRESSION-1','F02-F03-EXACT-HOST-REGRESSION-2'),('F02_F03_HOST_REGRESSION','F02_F03_HOST_REGRESSION_V2'),('F02 F03 EXACT HOST REGRESSION SOURCE ONLY OK','F02 F03 EXACT HOST REGRESSION V2 SOURCE ONLY OK')):expected=expected.replace(a,b)
 need(text.split('          phase=SOURCE_STATIC\n',1)[1]==expected,'exact V1 host/transfer body with only V2 source/schema/aliases')
 need(len(pins)==163,'exact V2 input inventory')
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact activation identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact direct-child scope')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F02 F03 EXACT HOST REGRESSION V2 SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
