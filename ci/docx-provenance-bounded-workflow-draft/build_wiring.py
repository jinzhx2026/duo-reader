"""Dormant current-parent DOCX provenance renderer, exact frozen old native/receipt."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
OLD_GEN='ci/docx-provenance-workflow-draft/generate_docx_workflow.py';OLD_GEN_SHA='bf7bbea15a728f3021b817415620f1868ce645cd6543eb05bafda490a8d413f4'
OLD_TEST='ci/docx-provenance-workflow-draft/test_generate_docx_workflow.py';OLD_TEST_SHA='d44344f067de63f49d5eb48f6ed85d6c39fa57bb27560f4b3f1260b79b1d597e'
NATIVE_FREEZE='6307a6f8d22b24dc4fe1f5fec93c9da1a18d36d4';RUNBOOK='d5aa082cedfad3430e8c647efa872137582ca77a'
DIR='ci/docx-provenance-bounded-workflow-draft';FILES=('README.md','build_wiring.py','test_wiring.py')
NEW='.github/workflows/duo-docx-provenance-native-bounded.yml';MESSAGE='Verify actual DOCX provenance Files search tamper restore on bounded history [docx-provenance-bounded]'
SUITES=(('NATIVE','ci/docx-provenance-native'),('RECEIPT','ci/receipt'),('D09','ci/d09'),('FORMAT','ci/format-candidates'))
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(*args):return sp.check_output(['git','--no-replace-objects',*args],timeout=120)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def row(ref,path):return git('ls-tree',ref,'--',path).decode().strip()
def blob(ref,path):
    need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(path),row(ref,path)),'unsafe exact input '+path)
    return git('show',ref+':'+path)
def once(text,a,b,n=1):
    need(text.count(a)==n,'template drift '+a[:70]);return text.replace(a,b)
def original(parent):
    raw=blob(parent,OLD_GEN);need(sha(raw)==OLD_GEN_SHA and sha(blob(parent,OLD_TEST))==OLD_TEST_SHA,'frozen old generator/test drift')
    text=raw.decode();text=once(text,'<120,"checkout depth insufficient"','<255,"checkout depth insufficient"')
    # Only the old generator's history precondition is replaced in memory;
    # its exact tree, critical hashes, allowlist and native body still run.
    m=types.ModuleType('reviewed_docx_provenance_generator');m.__file__=str(Path.cwd()/OLD_GEN);exec(compile(text,m.__file__,'exec'),m.__dict__);return m

def regression(original_text):
    start='          python3 -I -B -m unittest discover -s ci/docx-provenance-native -q 3>&-\n';end="          printf 'DOCX_PROVENANCE_REGRESSIONS OK\\n' >&3\n"
    need(original_text.count(start)==original_text.count(end)==1,'old regression scope')
    old=start+original_text.split(start,1)[1].split(end,1)[0];lines=old.splitlines();need(len(lines)==len(SUITES),'exact old suite inventory')
    prefix=r'''phase=REGRESSIONS
mkdir -m 700 "$temp/regression-tmp"
regression_tmp="$(cd "$temp/regression-tmp" && pwd -P)"
test "$regression_tmp" = "$temp/regression-tmp"
regression_python="$(TMPDIR="$regression_tmp" python3 -B -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 3>&-)"
regression_platform="$(/usr/bin/uname -s 3>&-)"
regression_arch="$(/usr/bin/uname -m 3>&-)"
[[ "$regression_python" =~ ^[0-9]{1,2}\.[0-9]{1,3}\.[0-9]{1,3}$ ]]
[[ "$regression_platform" =~ ^(Darwin|Linux)$ ]]
[[ "$regression_arch" =~ ^(arm64|aarch64|x86_64)$ ]]
printf 'DOCX PROVENANCE REGRESSION ENV python=%s platform=%s arch=%s\n' "$regression_python" "$regression_platform" "$regression_arch" >&3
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
  printf 'DOCX PROVENANCE REGRESSION %s script=%s BEGIN utc=%s\n' "$label" "$script" "$started" >&3
  if TMPDIR="$regression_tmp" "$@" 3>&-; then status=0; else status=$?; fi
  ended="$(regression_utc)" || return 1
  [[ "$status" =~ ^[0-9]{1,3}$ ]] && (( status <= 255 )) || return 1
  if (( status == 0 )); then outcome=PASS; else outcome=FAIL; fi
  printf 'DOCX PROVENANCE REGRESSION %s script=%s END utc=%s %s exit=%s\n' "$label" "$script" "$ended" "$outcome" "$status" >&3
  return "$status"
}
'''
    for (label,script),line in zip(SUITES,lines):
        command=line.strip();need(command=='python3 -I -B -m unittest discover -s '+script+' -q 3>&-','old exact suite drift')
        prefix+='run_regression '+label+' '+script+' '+command.removesuffix(' 3>&-')+'\n'
    return once(original_text,old,''.join('          '+x+'\n' for x in prefix.splitlines()))

def render(parent):
    need(re.fullmatch(r'[a-f0-9]{40}',parent) and git('rev-parse','--verify',parent+'^{commit}').decode().strip()==parent,'exact parent')
    need(git('rev-parse','--is-shallow-repository').strip()==b'false','full graph required')
    old=original(parent);need(not row(parent,NEW) and not row(parent,old.PATH),'one-time provenance workflow not previously activated')
    counts={}
    for ref in (old.COMBINED,old.FORMAL,old.BASELINE,NATIVE_FREEZE,RUNBOOK):
        git('merge-base','--is-ancestor',ref,parent);n=int(git('rev-list','--count',ref+'..'+parent));need(n+2<=256,'depth256 insufficient');counts[ref]=n+1
    text=old.render(Path.cwd(),parent)
    # Exact original support pins generated from their hardcoded tree IDs.
    # Extend with full current committed generator support, never dynamic
    # product re-pins.
    files=git('ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(files)=={DIR+'/'+f for f in FILES},'new source inventory')
    additions={OLD_GEN:OLD_GEN_SHA,OLD_TEST:OLD_TEST_SHA}
    for p in files:
        raw=blob(parent,p);need(Path(p).read_bytes()==raw,'new source checkout drift');additions[p]=sha(raw)
    text=once(text,old.PATH,NEW,3);text=once(text,old.MESSAGE,MESSAGE,2)
    text=once(text,'name: D09 actual DOCX provenance search and restore on iPhone 17','name: D09 actual DOCX provenance search and restore on bounded history')
    text=once(text,'      github.repository ==','      success() && !cancelled() && github.repository ==')
    text=once(text,'    timeout-minutes: 75','    timeout-minutes: 180')
    text=once(text,'--depth=128 ','--depth=256 ')
    anchor='          git merge-base --is-ancestor '+old.COMBINED+' HEAD\n'
    ancestors='          # BEGIN EXACT BOUNDED ANCESTRY\n'+''.join('          git cat-file -e '+ref+'^{commit}\n          git merge-base --is-ancestor '+ref+' HEAD\n          test "$(git rev-list --count '+ref+'..HEAD)" = "'+str(n)+'"\n' for ref,n in counts.items())+'          # END EXACT BOUNDED ANCESTRY\n'
    text=once(text,anchor,anchor+ancestors)
    text=once(text,'          INPUTS\n          shasum',''.join('          '+h+'  '+p+'\n' for p,h in sorted(additions.items()))+'          INPUTS\n          shasum')
    text=regression(text)
    start='          result=pass\n';end='          phase=SEALED\n'
    need(text.count(start)==text.count(end)==1,'exact old native invocation boundaries')
    old_body=start+text.split(start,1)[1].split(end,1)[0]
    invocation=old_body.removeprefix(start).removesuffix(' >&3 3>&- || result=fail\n')
    need(invocation.startswith('          env -i ') and invocation.endswith('"$GITHUB_SHA"'),'exact original native command drift')
    # Capture only the frozen wrapper's two public marker lines. Both actual
    # success and actual encrypted failure diagnostics remain transferable;
    # partial/no-cipher status cannot create a successful transfer.
    new_body=start+'          if sealed=$('+invocation.lstrip()+' 3>&-); then\n            result=pass\n          else\n            result=fail\n          fi\n'
    text=once(text,old_body,new_body)
    text=once(text,'          if [[ "$result" == fail ]]; then touch "$runner_temp/d09-failed"; fi',r'''          digest="$(shasum -a 256 "$runner_temp/d09-transfer/object.age" | cut -d' ' -f1)"
          [[ "$digest" =~ ^[a-f0-9]{64}$ ]]
          test "$sealed" = "$(printf 'SEALED %s\nDOCX_PROVENANCE_NATIVE_%s' "$digest" "$result")"
          python3 -I -B - "$runner_temp/d09-transfer/object.age" 3>&- <<'CIPHER'
          import os,stat,sys
          p=sys.argv[1];s=os.lstat(p)
          assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o600
          CIPHER
          printf '%s\n' "$sealed" >&3
          if [[ "$result" == fail ]]; then touch "$runner_temp/d09-failed"; fi''')
    text=once(text,'      - name: Transfer one ciphertext\n        uses:','      - name: Transfer one ciphertext\n        id: transfer_ciphertext\n        if: ${{ success() && !cancelled() }}\n        timeout-minutes: 3\n        uses:')
    text=once(text,'name: d09-docx-provenance-','name: d09-docx-provenance-bounded-')
    text=once(text,'      - name: Preserve the native outcome\n        shell: bash\n        run: test ! -e "$RUNNER_TEMP/d09-failed"','''      - name: Preserve the native and actual transfer outcome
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
          test ! -e "$RUNNER_TEMP/d09-failed"''')
    return text

def verify(parent,head):
    expected=render(parent).encode();need(re.fullmatch(r'[a-f0-9]{40}',head) and git('show','-s','--format=%P',head).decode().strip()==parent and git('show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'activation identity')
    need(git('diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW,'one new workflow only');need(blob(head,NEW)==expected,'activation exact bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.parent,a.verify_head);print('DOCX PROVENANCE BOUNDED WORKFLOW SCOPE ONLY OK')
    else:sys.stdout.write(render(a.parent))
