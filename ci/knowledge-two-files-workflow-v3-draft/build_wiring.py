"""Dormant exact parent K2-STATE-3 / K2-STRUCTURAL-3 one-time workflow renderer."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
BASE='df09e4fcc327975993468f20de9d3a19dd0a301a';BASE_TREE='bdc0b743225dccf0ba7931333896867fe468e231'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60';TEMPLATE_REF='3b47add565c3a94a39ce16263a4518b222100315'
TEMPLATE='.github/workflows/duo-pdf-dual-deadline-d09.yml';TEMPLATE_SHA='c40e3bef726371039e5e3794ad2b604c6ae1948547195fce0dd8ce287c076bf9'
SPAN_REF='07b1b32f821f7617f26c8b3838a6f0d2cfb10da6';SPAN_TREE='f4aff50f178dcf511b278244257260db70023484'
WRAPPER_REF='5b8e7a0e7397c4a408ec111fcd5d5d336347e43f';WRAPPER_TREE='52a6f67315d8ff1dae0367e6f083b1cdcdb80701'
OLD_WIRING_REF='2328c449e210c8de31a6f86ebb4691db25a0a5af';OLD_WIRING_TREE='f7be0e27e41a7dd601119c7005ae53597c662007'
BASELINES=('de2f9c57f752ec1bc0b961b2becc6a8107b866e5',FORMAL,TEMPLATE_REF,'d5aa082cedfad3430e8c647efa872137582ca77a','6edafba310c68da5f1fc8882a52af853862f2935','877b22122b2fc6f8ac8e5073c039ddb5294a6e9b',BASE,OLD_WIRING_REF,SPAN_REF,WRAPPER_REF)
TREES=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
DIR='ci/knowledge-two-files-workflow-v3-draft';WRAP='ci/knowledge-two-files-native-wrapper-v3-draft'
OLD_WIRING='ci/knowledge-two-files-workflow-v2-draft';SPAN='ci/knowledge-two-files-span-draft'
NEW_ROOTS={OLD_WIRING:OLD_WIRING_REF,SPAN:SPAN_REF,WRAP:WRAPPER_REF}
ROOTS=tuple('ci/knowledge-two-files-'+x for x in ('draft','ui-draft','host-draft','lifecycle-draft','original-draft','state-evidence-draft','build-revision-draft','structural-receipt-draft','callback-prefix-v2-draft','native-wrapper-v2-draft'))
EXTRAS=(TEMPLATE,'ci/txt-passage-d09/FilesPassageTests.swift','ci/duo-files-picker-draft/picker_prepare.py','ci/share-persistence-draft/save_root.swift.txt','ci/d09/Donor/Courier.swift','ci/d09/Donor/project.yml','ci/epub-d09/Courier.swift','ci/epub-d09/project.yml','ci/epub-d09/build_fixture.py','ci/original_sample_table.py','ci/docx-provenance-native/Decode.swift','ci/archive-live-generated-v5-draft/generated.py','ci/modular-compile-final-audit-draft/audit.py','ci/modular-compile-gate-draft/gate.py','ci/pdf-deadline-outer-draft/outer.py','ci/compile_inner_ticks.py')
NEW='.github/workflows/duo-knowledge-two-files-structural-v3.yml';MESSAGE='Verify actual K2 two Files knowledge return with immutable callback prefix and original span [k2-structural-v3]'
OLD_WORKFLOW='.github/workflows/duo-knowledge-two-files-structural-v2.yml'
OUTER_SHA='2b76c76146a2be3fd5f08318b83b408fcc1a38410cfae0fcaa1f99b96b96a815'
FILES=('README.md','build_wiring.py','test_wiring.py')
SUITES=(('CONTRACT','ci/knowledge-two-files-draft/test_contract.py'),('UI','ci/knowledge-two-files-ui-draft/test_prepare.py'),('HOST','ci/knowledge-two-files-host-draft/test_host.py'),('LIFECYCLE','ci/knowledge-two-files-lifecycle-draft/test_lifecycle.py'),('ORIGINAL','ci/knowledge-two-files-original-draft/test_gate.py'),('STATE','ci/knowledge-two-files-state-evidence-draft/test_state_evidence.py'))
DISCOVER=(('BUILD-REV','ci/knowledge-two-files-build-revision-draft'),('RECEIPT','ci/knowledge-two-files-structural-receipt-draft'))
OUTER_NON_AGE=('test_decode_late_guard_and_final_late','test_late_fsync_and_rename_no_publication','test_old_transfer_and_boundary_identity_rejected','test_pipeline_failure_and_known_cancel','test_success_guard_final_and_tamper')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(*args):return sp.check_output(['git','--no-replace-objects',*args],timeout=120)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def row(ref,path):return git('ls-tree',ref,'--',path).decode().strip()
def blob(ref,path):
    need(re.fullmatch(r'100(?:644|755) blob [0-9a-f]{40}\t'+re.escape(path),row(ref,path)),'unsafe input '+path)
    return git('show',ref+':'+path)
def source(ref,path):
    need(row(BASE,path)==row(ref,path),'frozen source drift '+path)
    return blob(ref,path)
def exact_parent(parent):
    need(re.fullmatch(r'[0-9a-f]{40}',parent) and git('rev-parse','--verify',parent+'^{commit}').decode().strip()==parent,'exact parent')
    need(git('rev-parse','--is-shallow-repository').strip()==b'false','full graph required')
    need(git('rev-parse',BASE+'^{tree}').decode().strip()==BASE_TREE,'exact frozen base tree')
    need(not row(parent,NEW) and not row(parent,OLD_WORKFLOW) and not git('log','--format=%H',BASE+'..'+parent,'--',NEW,OLD_WORKFLOW),'one-time workflow already exists or prior K2 activation')
    need(not git('log','--format=%H','-G',WRAP+'/run.py|'+NEW,WRAPPER_REF+'..'+parent,'--','.github/workflows'),'later same v3 workflow history')
    for ref,tree in ((OLD_WIRING_REF,OLD_WIRING_TREE),(SPAN_REF,SPAN_TREE),(WRAPPER_REF,WRAPPER_TREE)):
        need(git('rev-parse',ref+'^{tree}').decode().strip()==tree,'exact additional frozen source tree')
    counts={}
    for ref in BASELINES:
        git('merge-base','--is-ancestor',ref,parent);distance=int(git('rev-list','--count',ref+'..'+parent));need(distance+2<=512,'bounded depth512 insufficient');counts[ref]=distance+1
    need(not git('diff','--name-only',FORMAL,parent,'--',*TREES),'formal source drift')
    trees={};pins={}
    for p in (*TREES,*ROOTS):
        need(row(parent,p)==row(BASE,p),'frozen tree drift '+p);trees[p]=git('rev-parse',parent+':'+p).decode().strip()
    for p in ROOTS:
        for name in git('ls-tree','-r','--name-only',parent,'--',p).decode().splitlines():pins[name]=sha(source(parent,name))
    for p,freeze in NEW_ROOTS.items():
        need(row(parent,p)==row(freeze,p),'new frozen package tree drift '+p)
        trees[p]=git('rev-parse',parent+':'+p).decode().strip()
        for name in git('ls-tree','-r','--name-only',parent,'--',p).decode().splitlines():
            need(row(parent,name)==row(freeze,name),'new frozen source drift '+name)
            pins[name]=sha(blob(parent,name))
    for p in EXTRAS:pins[p]=sha(source(parent,p))
    for p in git('ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines():
        b=blob(parent,p);need(Path(p).read_bytes()==b,'generator checkout source drift '+p);pins[p]=sha(b)
    need({p for p in pins if p.startswith(DIR+'/')}=={DIR+'/'+f for f in FILES},'exact generator inventory')
    need(pins[TEMPLATE]==TEMPLATE_SHA and blob(parent,TEMPLATE)==blob(TEMPLATE_REF,TEMPLATE),'exact template identity')
    need(pins[WRAP+'/outer.py']==OUTER_SHA,'exact K2 copied outer')
    return counts,trees,pins,blob(parent,TEMPLATE).decode()

def regression_prefix():
    return r'''phase=REGRESSIONS
mkdir -m 700 "$temp/regression-tmp"
regression_tmp="$(cd "$temp/regression-tmp" && pwd -P)"
test "$regression_tmp" = "$temp/regression-tmp"
regression_python="$(TMPDIR="$regression_tmp" python3 -B -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 3>&-)"
regression_platform="$(/usr/bin/uname -s 3>&-)"
regression_arch="$(/usr/bin/uname -m 3>&-)"
[[ "$regression_python" =~ ^[0-9]{1,2}\.[0-9]{1,3}\.[0-9]{1,3}$ ]]
[[ "$regression_platform" =~ ^(Darwin|Linux)$ ]]
[[ "$regression_arch" =~ ^(arm64|aarch64|x86_64)$ ]]
printf 'K2 V3 REGRESSION ENV python=%s platform=%s arch=%s\n' "$regression_python" "$regression_platform" "$regression_arch" >&3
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
  printf 'K2 V3 REGRESSION %s script=%s BEGIN utc=%s\n' "$label" "$script" "$started" >&3
  if TMPDIR="$regression_tmp" "$@" 3>&-; then status=0; else status=$?; fi
  ended="$(regression_utc)" || return 1
  [[ "$status" =~ ^[0-9]{1,3}$ ]] && (( status <= 255 )) || return 1
  if (( status == 0 )); then outcome=PASS; else outcome=FAIL; fi
  printf 'K2 V3 REGRESSION %s script=%s END utc=%s %s exit=%s\n' "$label" "$script" "$ended" "$outcome" "$status" >&3
  return "$status"
}
'''
def indent(s):return ''.join('          '+x+'\n' for x in s.splitlines())
def render(parent):
    counts,trees,pins,template=exact_parent(parent)
    depth=256 if max(counts.values())+1<=256 else 512
    text=f'''name: K2 actual two Files knowledge return immutable callback prefix and original span structural only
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
      github.event.before == '{parent}' &&
      github.event.head_commit.message == '{MESSAGE}'
    runs-on: xcode-27
    timeout-minutes: 180
    steps:
      - name: Verify and encrypt K2 structural only
        shell: bash
        run: |
'''
    setup=f'''set +x
set -euo pipefail
umask 077
exec 3>&1
exec >/dev/null 2>&1
setup_start=$(python3 -I -B -c 'import time; print(time.monotonic())')
phase=INPUTS
trap 'printf "%s FAIL\\n" "$phase" >&3' ERR
test -z "${{RUNNER_DEBUG:-}}"
runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"
temp=$(mktemp -d "$runner_temp/k2-v3.XXXXXXXX")
trap 'cd /; rm -rf -- "$temp"' EXIT
cd "$temp"
mkdir -m 700 "$runner_temp/k2-v3-private"
mkdir -m 700 "$runner_temp/k2-v3-private/transfer"
export GIT_TERMINAL_PROMPT=0
git init -q repo
cd repo
git -c credential.helper= fetch -q --no-tags --depth={depth} https://github.com/jinzhx2026/duo-reader.git "$GITHUB_SHA"
git checkout -q --detach FETCH_HEAD
test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
base={parent}
test "$(git show -s --format=%P HEAD)" = "$base"
test "$(git show -s --format=%B HEAD)" = '{MESSAGE}'
# BEGIN PINNED BASELINE ANCESTRY
'''
    for ref,n in counts.items():setup+=f'git cat-file -e {ref}^{{commit}}\ngit merge-base --is-ancestor {ref} HEAD\ntest "$(git rev-list --count {ref}..HEAD)" = "{n}"\n'
    setup+="# END PINNED BASELINE ANCESTRY\ncat > ../inputs <<'END'\n"+''.join(h+'  '+p+'\n' for p,h in sorted(pins.items()))+f'''END
test "$(git diff --no-renames --name-status "$base" HEAD --)" = "$(printf 'A\\t%s' '{NEW}')"
git diff --quiet {FORMAL} HEAD -- {' '.join(TREES)}
'''
    for p,h in trees.items():setup+=f'test "$(git rev-parse HEAD:{p})" = "{h}"\n'
    setup+='shasum -a 256 -c ../inputs\n'+ 'test -z "$(git status --short --untracked-files=all)"\n' + "printf 'INPUTS OK\\n' >&3\n"
    text+=indent(setup+regression_prefix())
    cmds=''.join(f'run_regression {label} {p} python3 -B {p} "$PWD" -q\n' for label,p in SUITES)
    cmds+=''.join(f'run_regression {label} {p} python3 -I -B -m unittest discover -s {p} -v\n' for label,p in DISCOVER)
    cmds+=f'run_regression SPAN {SPAN}/test_span.py python3 -B {SPAN}/test_span.py "$PWD" -q\n'
    prefix='ci/knowledge-two-files-callback-prefix-v2-draft/test_prefix.py';cmds+=f'run_regression PREFIX {prefix} python3 -I -B {OLD_WIRING}/prefix_regression.py "$PWD" -q\n'
    cmds+=f'run_regression OUTER {WRAP}/test_outer.py python3 -B {WRAP}/test_outer.py '+' '.join('Outer.'+x for x in OUTER_NON_AGE)+' -v\n'
    cmds+=f'run_regression DRIVER {WRAP}/test_run.py python3 -I -B -m unittest discover -s {WRAP} -p test_run.py -v\n'
    cmds+=f'run_regression REPLAY-V3 {WRAP}/test_worker.py python3 -B {WRAP}/test_worker.py Worker.test_v3_roundtrip_and_old_version_isolation Worker.test_short_original_and_prefix_rejected_before_stream Worker.test_exact_frozen_span_tree_rejects_tracked_drift -v\n'
    cmds+="test -z \"$(git status --short --untracked-files=all)\"\nprintf 'K2 V3 SOURCE REGRESSIONS OK\\n' >&3\n"
    text+=indent(cmds)
    a='          export DEVELOPER_DIR=/Applications/Xcode_27.3.app/Contents/Developer\n';b='          test -x ../tools-local/age/age\n'
    need(template.count(a)==template.count(b)==1,'shared reviewed toolchain/age anchors')
    text+=a+template.split(a,1)[1].split(b,1)[0]+b
    text+=indent(f'''run_regression AGE-PIPE {WRAP}/test_outer.py python3 -B {WRAP}/test_outer.py Outer.test_actual_local_age_synthetic_pipe -v
run_regression AGE-K2 {WRAP}/test_worker.py python3 -B {WRAP}/test_worker.py Worker.test_actual_age_pipe_synthetic -v
test -z "$(git status --short --untracked-files=all)"
printf 'K2 V3 AGE REGRESSIONS OK\\n' >&3
phase=NATIVE
mkdir -m 700 "$temp/native-run"
python3 -I -B {WRAP}/outer.py init --repo "$PWD" --folder "$runner_temp/k2-v3-private/boundary" --setup "$setup_start" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA" 3>&-
account="$(/usr/bin/id -un)"
test -n "$account"
sealed=$(env -i HOME="$HOME" PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH" TMPDIR="$temp" \\
  LANG=en_US.UTF-8 USER="$account" LOGNAME="$account" DEVELOPER_DIR="$DEVELOPER_DIR" GIT_TERMINAL_PROMPT=0 \\
  python3 -I -B {WRAP}/run.py --repo "$PWD" --scratch "$temp/native-run" \\
  --folder "$runner_temp/k2-v3-private/boundary" --transfer "$runner_temp/k2-v3-private/transfer" \\
  --age "$temp/age/age" --archive "$temp/age.tgz" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA" 3>&-)
[[ "$sealed" =~ ^K2\\ STRUCTURAL\\ COVERAGE\\ SEALED\\ [a-f0-9]{{64}}$ ]]
printf '%s\\n' "$sealed" >&3
printf 'K2 V3 STRUCTURAL ONLY; VISUAL NOT EVALUATED\\n' >&3
''')
    text+=f'''      - name: Admit private K2 ciphertext transfer
        id: transfer_admit
        if: ${{{{ success() && !cancelled() }}}}
        timeout-minutes: 1
        shell: bash
        run: |
          set +x
          set -euo pipefail
          umask 077
          exec >/dev/null 2>&1
          p="$RUNNER_TEMP/k2-v3-private/boundary"
          echo "{OUTER_SHA}  $p/outer.py" | shasum -a 256 -c -
          python3 -I -B "$p/outer.py" guard --folder "$p" --transfer "$RUNNER_TEMP/k2-v3-private/transfer" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA"
      - name: Transfer one structural-only ciphertext
        id: transfer_ciphertext
        if: ${{{{ success() && !cancelled() && steps.transfer_admit.outcome == 'success' && steps.transfer_admit.outputs.allowed == 'true' }}}}
        timeout-minutes: 3
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9
        with:
          name: k2-structural-v3-${{{{ github.run_id }}}}
          path: ${{{{ runner.temp }}}}/k2-v3-private/transfer/object.age
          retention-days: 1
          compression-level: 0
          if-no-files-found: error
      - name: Preserve structural and actual transfer outcome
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
          umask 077
          exec >/dev/null 2>&1
          p="$RUNNER_TEMP/k2-v3-private/boundary"
          echo "{OUTER_SHA}  $p/outer.py" | shasum -a 256 -c -
          python3 -I -B "$p/outer.py" finalize --folder "$p" --transfer "$RUNNER_TEMP/k2-v3-private/transfer" --run "$GITHUB_RUN_ID" --commit "$GITHUB_SHA"
'''
    return text

def verify(parent,head):
    expected=render(parent).encode();need(re.fullmatch(r'[a-f0-9]{40}',head) and git('show','-s','--format=%P',head).decode().strip()==parent and git('show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'activation identity')
    need(git('diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW,'one exact workflow only');need(row(head,NEW).startswith('100644 blob ') and blob(head,NEW)==expected,'activation bytes and mode')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.parent,a.verify_head);print('K2 V3 WORKFLOW SCOPE ONLY OK')
    else:sys.stdout.write(render(a.parent))
