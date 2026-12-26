"""Dormant DOCX one-time semantic reader picker activation renderer."""
import argparse,contextlib,hashlib,importlib.util,io,re,subprocess as sp,sys,tempfile
from pathlib import Path
BASE_GEN='ci/docx-anchor-native-draft/build_wiring.py'
BASE_GEN_SHA='57e9233dff6144464494392c4415654cdfc6e912d0c781e530f266caaa9b66c3'
BASE_TEST='ci/docx-anchor-native-draft/test_wiring.py'
BASE_TEST_SHA='ea7355935de86b9c1a851074d01c6e6cf126f6c75a78eafbe8cbc3087e453e8c'
PICKER_DIR='ci/docx-anchor-picker-draft'
PDF='ci/pdf-dual-picker-draft/root_ready.py'
PICKER_PINS={PICKER_DIR+'/README.md':'a8e894305b2a97547ddeca13f8102ea82d75b7ba16e0ba5e1fdc00af23b4164b',PICKER_DIR+'/picker.py':'991102cca26825df7aafafcb7b17d2a72c50a3b3c825ddb121596c9263bdb13e',PICKER_DIR+'/test_picker.py':'59453e9391270a046e941e2399dbd09a155e54b1bafc8fc66cc28afac0ce62e9',PDF:'21d64d628ce2ad4b530926bf834949c0c717cd4fee8ec820b1d649f4bdead877'}
DIR='ci/docx-anchor-semantic-workflow-draft'
FILES=('README.md','build_wiring.py','run.py','test_run.py','test_wiring.py')
NEW='.github/workflows/duo-docx-anchor-semantic-d09.yml'
MESSAGE='Verify actual long DOCX nonzero restoration with semantic Files picker [duo-docx-anchor-semantic]'
LABELS=('D09','EPUB-LEGACY','FORMAT','EPUB-RETURN','SOURCE-LINKS','BOOT','STRICT-ORIGINAL','DECODER','EPUB-PREFLIGHT','DOCX-ANCHOR','DOCX-SUPPORT','DOCX-PICKER','DOCX-WRAPPER')
SCRIPTS=('ci/d09','ci/epub-d09','ci/format-candidates','ci/epub-return-controls','source-links','ci/start-ab','ci/test_d09_original_gate.py','ci/cancel-decoder-preflight-draft','ci/epub-return-preflight-draft','ci/docx-nonzero-anchor-draft','ci/docx-anchor-native-draft',PICKER_DIR,DIR)
def need(ok,why):
    if not ok:raise RuntimeError(why)
def git(*args):return sp.check_output(['git','--no-replace-objects',*args],timeout=60)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(ref,path):
    row=git('ls-tree',ref,'--',path).decode().strip()
    need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(path),row),'unsafe source '+path)
    return git('show',ref+':'+path)
def once(text,old,new,n=1):
    need(text.count(old)==n,'template anchor '+old[:65]);return text.replace(old,new)
def old_generator(parent):
    raw=blob(parent,BASE_GEN);need(sha(raw)==BASE_GEN_SHA and Path(BASE_GEN).read_bytes()==raw,'exact old generator')
    spec=importlib.util.spec_from_file_location('old_docx_generator',BASE_GEN);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod

def canonical_regressions(text):
    first='          python3 -I -B -m unittest discover -s ci/d09 -v 3>&-\n';end="          printf 'DOCX_ANCHOR_LONG_REGRESSIONS OK\\n' >&3";need(text.count(first)==text.count(end)==1,'regression boundaries')
    old=first+text.split(first,1)[1].split(end,1)[0];lines=old.splitlines()
    need(len(lines)==11,'old exact regression inventory')
    lines += ['          python3 -I -B -m unittest discover -s '+PICKER_DIR+' -v 3>&-','          python3 -I -B -m unittest discover -s '+DIR+' -p test_run.py -v 3>&-']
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
printf 'DOCX ANCHOR REGRESSION ENV python=%s platform=%s arch=%s\n' "$regression_python" "$regression_platform" "$regression_arch" >&3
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
  printf 'DOCX ANCHOR REGRESSION %s script=%s BEGIN utc=%s\n' "$label" "$script" "$started" >&3
  if TMPDIR="$regression_tmp" "$@" 3>&-; then status=0; else status=$?; fi
  ended="$(regression_utc)" || return 1
  [[ "$status" =~ ^[0-9]{1,3}$ ]] && (( status <= 255 )) || return 1
  if (( status == 0 )); then outcome=PASS; else outcome=FAIL; fi
  printf 'DOCX ANCHOR REGRESSION %s script=%s END utc=%s %s exit=%s\n' "$label" "$script" "$ended" "$outcome" "$status" >&3
  return "$status"
}
'''
    for label,script,command in zip(LABELS,SCRIPTS,lines):
        command=command.strip()
        if label=='SOURCE-LINKS':
            need(command.startswith('test -z "$(find ci/epub-d09 ') and command.endswith(' -type l -print)"') and "'" not in command,'old symlink check drift')
            command="bash -c '"+command+"'"
        else:
            need(command.startswith('python3 -I -B ') and script in command and command.endswith(' 3>&-'),'old regression command drift')
            command=command.removesuffix(' 3>&-')
        prefix+='run_regression '+label+' '+script+' '+command+'\n'
    # A separate new symlink check includes the two new support folders.
    prefix+="run_regression NEW-LINKS source-links bash -c 'test -z \"$(find "+PICKER_DIR+' '+DIR+' '+PDF+" -type l -print)\"'\n"
    return once(text,old,''.join('          '+line+'\n' for line in prefix.splitlines()))

def render(parent):
    need(re.fullmatch(r'[a-f0-9]{40}',parent) and git('rev-parse','--verify',parent+'^{commit}').decode().strip()==parent,'exact parent')
    need(not git('ls-tree',parent,'--',NEW),'new workflow already present')
    old=old_generator(parent)
    with tempfile.TemporaryDirectory() as t:
        with contextlib.redirect_stdout(io.StringIO()):old.build(parent,Path(t))
        text=(Path(t)/old.NEW).read_text()
    pins={p:h for h,p in re.findall(r'^          ([a-f0-9]{64})  ([A-Za-z0-9_/.-]+)$',text,re.M)}
    need(len(pins)==82,'old exact rendered pins')
    extra={**PICKER_PINS,BASE_GEN:BASE_GEN_SHA,BASE_TEST:BASE_TEST_SHA}
    actual=git('ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(actual)=={DIR+'/'+f for f in FILES},'new exact source inventory')
    need(set(git('ls-tree','-r','--name-only',parent,'--',PICKER_DIR).decode().splitlines())=={p for p in PICKER_PINS if p.startswith(PICKER_DIR+'/')},'picker exact source inventory')
    for path in actual:
        raw=blob(parent,path);need(Path(path).read_bytes()==raw,'new source checkout drift '+path);extra[path]=sha(raw)
    for path,digest in extra.items():need(sha(blob(parent,path))==digest,'new exact source '+path)
    need(not set(extra)&set(pins),'new source pin duplicate')
    text=once(text,old.NEW,NEW,3);text=once(text,old.MESSAGE,MESSAGE)
    text=once(text,'name: D09 actual long DOCX nonzero semantic restoration on iPhone 17','name: D09 actual long DOCX nonzero restoration with exact semantic Files picker')
    text=once(text,'      github.repository ==','      success() && !cancelled() && github.repository ==')
    # Standard public runner cap, not a cooperative process deadline.
    text=once(text,'    timeout-minutes: 60','    timeout-minutes: 180')
    text=once(text,'temp=$(mktemp -d "$RUNNER_TEMP/d09.XXXXXXXX")','runner_temp_canonical="$(cd "$RUNNER_TEMP" && pwd -P)"\n          temp=$(mktemp -d "$runner_temp_canonical/d09.XXXXXXXX")')
    text=once(text,'          # BEGIN PINNED BASELINE ANCESTRY','          test "$(git show -s --format=%B HEAD)" = \''+MESSAGE+'\'\n          # BEGIN PINNED BASELINE ANCESTRY')
    text=once(text,'          END\n          printf',''.join('          '+h+'  '+p+'\n' for p,h in sorted(extra.items()))+'          END\n          printf')
    text=canonical_regressions(text)
    text=once(text,'GIT_TERMINAL_PROMPT=0 bash ci/docx-anchor-native-draft/run.sh','GIT_TERMINAL_PROMPT=0 python3 -I -B '+DIR+'/run.py')
    text=once(text,'name: d09-docx-anchor-','name: d09-docx-anchor-semantic-')
    # Exact encrypted transfer and terminal result, no claim about cancellation
    # after an immutable upload completes. No inherited PDF deadline ledger.
    text=once(text,'      - name: Transfer one ciphertext\n        uses:','      - name: Transfer one ciphertext\n        id: transfer\n        if: ${{ success() && !cancelled() }}\n        timeout-minutes: 3\n        uses:')
    text=once(text,'      - name: Preserve the native outcome\n        shell: bash\n        run: test ! -e "$RUNNER_TEMP/d09-failed"','''      - name: Preserve the native outcome
        if: ${{ !cancelled() }}
        timeout-minutes: 1
        shell: bash
        env:
          TRANSFER_OUTCOME: ${{ steps.transfer.outcome }}
          TRANSFER_ID: ${{ steps.transfer.outputs.artifact-id }}
          TRANSFER_DIGEST: ${{ steps.transfer.outputs.artifact-digest }}
        run: |
          set -euo pipefail
          test "$TRANSFER_OUTCOME" = success
          [[ "$TRANSFER_ID" =~ ^[0-9]+$ ]]
          [[ "$TRANSFER_DIGEST" =~ ^[a-f0-9]{64}$ ]]
          test ! -e "$RUNNER_TEMP/d09-failed"''')
    return text

def verify(parent,head):
    expected=render(parent).encode()
    need(git('show','-s','--format=%P',head).decode().strip()==parent and git('show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'activation identity')
    need(git('diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW,'activation scope')
    need(blob(head,NEW)==expected,'activation bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.parent,a.verify_head);print('DOCX SEMANTIC WORKFLOW SCOPE ONLY OK')
    else:sys.stdout.write(render(a.parent))
