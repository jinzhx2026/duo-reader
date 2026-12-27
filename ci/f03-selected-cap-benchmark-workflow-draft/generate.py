"""Dormant independent actual Apple F03 paired benchmark, compile-style ciphertext."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
DIR='ci/f03-selected-cap-benchmark-workflow-draft';FILES=('README.md','generate.py','invoke.py','receipt.py','test_generate.py','test_receipt.py')
NEW='.github/workflows/duo-f03-selected-cap-host-benchmark.yml';MESSAGE='Measure exact F03 selected-cap synthetic Apple host benchmark [duo-f03-selected-cap-host-benchmark]'
HIST='78e94919ff2500b96f36e271248faf99b0763621';HIST_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0';COMP='.github/workflows/duo-combined36-d04-purge-exact-filelist.yml';COMP_SHA='4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';PROD=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
FREEZES=(('19e42f8d9d2877bcdbe676368aec7783bd31f795','c00e6dff20f2ed52cc36e6fd2d707a1238864781'),)
PINS={'ci/exact-uuid-cleanup-v2-draft/cleanup.py': '1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f', 'ci/archive-live-generated-v5-draft/cipher_sha.py': 'bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c', 'ci/combined39-b-early-receiver-draft/verify.py': 'd72d63aae2290abd3e92124d5c15c4c6effbe9f4a782e86f33a5a5f03392965b', 'ci/combined36-f02-f03-e06-d06-compile-draft/scope.py': '576bb41ec44f6401ca701b114164a4331505b8f24e7c4baa2730e279bad05220', 'ci/f02-f03-host-fixture-draft/SyntheticImportedBook.swift': '9efd1df768e1e3ef359f5f0240abad212726a66f003a1682d77fa0e1d39618bb'}
SOURCES=(('ci/f03-selected-cap-benchmark-draft',FREEZES[0][0],{'Benchmark.swift': '78a6cf85f58df57206c4508854e28e53716f7bda5435556c7bdcbc17ee7122fb', 'README.md': '1c5721ac2559f443cdddd8c881540cdc40e21b853658c356e5dcc0640d2bc374', 'driver.py': 'f24510f3050db57c5eea611a96531bcf670074d3b440517640db89a62a53c3b4', 'test_driver.py': '99e950d18c32aeabb90ea9b2ecdb42ec69c92f93cbd260136c26079e940053ab'}),)
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'exact regular blob '+p);return git(repo,'show',ref+':'+p)
def render(repo,parent):
 repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',parent) and git(repo,'rev-parse','--is-shallow-repository').strip()==b'false' and not row(repo,parent,NEW),'exact fresh parent')
 for ref,tree in ((HIST,HIST_TREE),*FREEZES):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact historical source tree');git(repo,'merge-base','--is-ancestor',ref,parent)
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
 for p in own:raw=blob(repo,parent,p);need((repo/p).read_bytes()==raw,'exact tracked outer source');pins[p]=sha(raw)
 lines=old.split('          # BEGIN PINNED BASELINE ANCESTRY\n',1)[1].split('          # END PINNED BASELINE ANCESTRY',1)[0].strip('\n').splitlines();refs=[]
 for line in lines[::3]:
  m=re.fullmatch(r'          git cat-file -e ([a-f0-9]{40})\^\{commit\}',line);need(m and m[1] not in refs,'exact old ancestry list');refs.append(m[1])
 refs=list(dict.fromkeys([*refs,HIST,*(r for r,_ in FREEZES)]));counts={}
 for r in refs:git(repo,'merge-base','--is-ancestor',r,parent);counts[r]=int(git(repo,'rev-list','--count',r+'..'+parent))+1
 need(max(counts.values())+8<512,'bounded512 reserve')
 text=f"""name: F03 exact selected-cap synthetic Apple host benchmark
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
      - name: Exact paired Apple host benchmark and private diagnostic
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
          temp="$(mktemp -d "$runner_temp/f03-selected-bench.XXXXXXXX")"
          trap 'cd /; rm -rf -- "$temp"' EXIT
          transfer="$runner_temp/f03-selected-bench-transfer-$GITHUB_RUN_ID"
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
          python3 -B ci/f03-selected-cap-benchmark-draft/test_driver.py "$PWD" -q 3>&-
          python3 -B {DIR}/test_receipt.py "$PWD" -q 3>&-
          test -z "$(git status --short --untracked-files=all)"
          printf 'F03 SELECTED CAP BENCHMARK SOURCE ONLY OK\\n' >&3
          phase=ENCRYPTOR
          curl --fail --silent --location --proto '=https' --proto-redir '=https' --max-time 90 https://github.com/FiloSottile/age/releases/download/v1.3.1/age-v1.3.1-darwin-arm64.tar.gz -o ../age.tgz
          echo '01120ea2cbf0463d4c6bd767f99f3271bbed1cdc8a9aa718a76ba1fe4f01998b  ../age.tgz' | shasum -a 256 -c -
          tar -C .. -xzf ../age.tgz age/age
          test "$(../age/age --version)" = v1.3.1
          phase=HOST_BENCHMARK
          mkdir -m 700 "$temp/scratch"
          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer
          rc=0
          env -i HOME="$HOME" PATH="$PATH" TMPDIR="$temp" LANG=en_US.UTF-8 USER="$(/usr/bin/id -un)" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 GIT_NO_REPLACE_OBJECTS=1 GITHUB_RUN_ID="$GITHUB_RUN_ID" GITHUB_SHA="$GITHUB_SHA" \\
            python3 -I -B {DIR}/invoke.py --repo "$PWD" --scratch "$temp/scratch" --out "$temp/scratch/report.json" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA" 3>&- || rc=$?
          phase=SEAL
          status=blocked
          if [[ "$rc" = 0 ]]; then status=complete; fi
          plain="$temp/scratch/report.json"
          if [[ "$rc" != 0 && "$rc" != 1 ]] || [[ ! -f "$plain" || -L "$plain" ]]; then
            status=blocked
            plain="$temp/scratch/fallback.json"
            python3 -I -B - "$plain" "$GITHUB_RUN_ID" "$GITHUB_SHA" 3>&- <<'F03_FALLBACK'
          import json,sys
          with open(sys.argv[1],'x') as f:json.dump(dict(schema='F03-SELECTED-CAP-HOST-BENCHMARK-1',run=sys.argv[2],commit=sys.argv[3],status='blocked',phaseLedger=[],blocker='UnexpectedInvocationExit'),f,sort_keys=True,separators=(',',':'),ensure_ascii=False)
          F03_FALLBACK
          fi
          python3 -I -B - "$plain" "$status" "$GITHUB_RUN_ID" "$GITHUB_SHA" 3>&- <<'F03_ENVELOPE'
          import json,pathlib,stat,sys
          p=pathlib.Path(sys.argv[1]);s=p.lstat()
          assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and 0<s.st_size<=1<<20
          r=json.loads(p.read_bytes())
          assert (r['schema'],r['status'],r['run'],r['commit'])==('F03-SELECTED-CAP-HOST-BENCHMARK-1',sys.argv[2],sys.argv[3],sys.argv[4])
          assert ('result' in r)==(r['status']=='complete')
          F03_ENVELOPE
          "$temp/age/age" --encrypt --recipient "$RECIPIENT" -o "$transfer/diagnostics.age" < "$plain" 3>&-
          [[ -s "$transfer/diagnostics.age" && -f "$transfer/diagnostics.age" && ! -L "$transfer/diagnostics.age" ]]
          test "$(find "$transfer" -mindepth 1 -maxdepth 1 | wc -l | tr -d ' ')" = 1
          cipher_sha="$(python3 -I -B ci/archive-live-generated-v5-draft/cipher_sha.py "$transfer/diagnostics.age" 3>&-)"
          [[ "$cipher_sha" =~ ^[a-f0-9]{{64}}$ ]]
          printf 'F03_SELECTED_CAP_BENCHMARK %s %s\\n' "$status" "$cipher_sha" >&3
          if [[ "$status" = blocked ]]; then touch "$runner_temp/f03-selected-bench-failed-$GITHUB_RUN_ID"; fi
      - name: Transfer only benchmark ciphertext
        id: transfer_ciphertext
        if: ${{{{ success() && !cancelled() }}}}
        timeout-minutes: 3
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9
        with:
          name: f03-selected-cap-host-benchmark-${{{{ github.run_id }}}}
          path: ${{{{ runner.temp }}}}/f03-selected-bench-transfer-${{{{ github.run_id }}}}/diagnostics.age
          retention-days: 1
          compression-level: 0
          if-no-files-found: error
      - name: Preserve actual benchmark and transfer outcome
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
          test ! -e "$RUNNER_TEMP/f03-selected-bench-failed-$GITHUB_RUN_ID"
      - name: Remove only this benchmark transfer
        if: ${{{{ always() && !cancelled() }}}}
        timeout-minutes: 1
        shell: bash
        run: |
          set +x
          set -euo pipefail
          exec >/dev/null 2>&1
          [[ "$GITHUB_RUN_ID" =~ ^[1-9][0-9]{{0,19}}$ ]]
          transfer="$RUNNER_TEMP/f03-selected-bench-transfer-$GITHUB_RUN_ID"
          test ! -L "$transfer"
          if [[ -d "$transfer" ]]; then rm -f -- "$transfer/diagnostics.age"; rmdir -- "$transfer"; fi
          rm -f -- "$RUNNER_TEMP/f03-selected-bench-failed-$GITHUB_RUN_ID"
"""
 return text,pins,counts
def verify(repo,parent,head):
 need(re.fullmatch(r'[a-f0-9]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact activation identity')
 need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and row(repo,head,NEW).startswith('100644 blob ') and blob(repo,head,NEW)==render(repo,parent)[0].encode(),'exact direct-child scope')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
 if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F03 SELECTED CAP BENCHMARK SCOPE ONLY OK')
 else:sys.stdout.write(render(a.repo,a.parent)[0])
