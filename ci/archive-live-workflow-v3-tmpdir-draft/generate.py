"""Dormant D10 V3 canonical regression TMPDIR follow-up, exact old activation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
BASE='fdf98336046c9d4a7b0f4f9b86cf599d130b45a9'
RUNBOOK='d5aa082cedfad3430e8c647efa872137582ca77a'
OLD_PARENT='aeacf9f2ac150d74a8fa13c479642215dba4841c'
OLD_PATH='.github/workflows/duo-d10-archive-live-structural-v3.yml'
OLD_MESSAGE='Verify actual D10 Files archive recover structural evidence v3 [duo-d10-archive-live-structural-v3]'
OLD_SHA='d1879a100d963d1877c7c1ef830326cb1f8fc33cc523d912d55b83f9249a5c41'
FOLDER='ci/archive-live-workflow-v3-tmpdir-draft'
PATH='.github/workflows/duo-d10-archive-live-structural-v3-canonical-tmp.yml'
MESSAGE='Verify actual D10 Files archive recover v3 canonical regression temporary path [duo-d10-archive-live-structural-v3-canonical-tmp]'
LABELS=('CANDIDATE','HOST','ORIGINAL','LIFECYCLE','STATE','STRUCTURAL-V2','STRUCTURAL-V3','REVIEW-V3','CLEAN')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def sha(b):return hashlib.sha256(b).hexdigest()
def entry(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def exact_replace(s,a,b,count=1):
    need(s.count(a)==count,'old workflow anchor drift: '+a[:80]);return s.replace(a,b)
def here_rows(text,tag):
    start="<<'"+tag+"'\n";need(text.count(start)==1,'old pin block drift')
    rows=text.split(start,1)[1].split('\n          '+tag,1)[0].splitlines()
    need(rows and all(r.startswith('          ') for r in rows),'old pin indentation');return [r[10:] for r in rows]
def old_workflow(repo,parent):
    need(re.fullmatch(r'[0-9a-f]{40}',parent) and git(repo,'rev-parse','--verify',parent+'^{commit}').decode().strip()==parent,'exact parent')
    need(git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','full generator history required')
    need(not entry(repo,parent,PATH),'follow-up path already exists')
    need(git(repo,'show','-s','--format=%P',BASE).decode().strip()==OLD_PARENT and git(repo,'show','-s','--format=%B',BASE).decode().rstrip('\n')==OLD_MESSAGE,'old actual activation identity')
    need(git(repo,'diff','--no-renames','--name-status',OLD_PARENT,BASE,'--').decode().strip()=='A\t'+OLD_PATH,'old actual activation scope')
    raw=git(repo,'show',BASE+':'+OLD_PATH)
    need(sha(raw)==OLD_SHA and entry(repo,BASE,OLD_PATH)==entry(repo,parent,OLD_PATH) and entry(repo,BASE,OLD_PATH).startswith('100644 blob '),'old workflow drift')
    text=raw.decode()
    ancestors=re.findall(r'(?m)^          git merge-base --is-ancestor ([0-9a-f]{40}) HEAD$',text)
    need(len(ancestors)==5 and len(set(ancestors))==5,'old ancestor inventory')
    for a in (*ancestors,BASE,RUNBOOK):
        git(repo,'merge-base','--is-ancestor',a,parent)
        need(int(git(repo,'rev-list','--count',a+'..'+parent))+2<=256,'depth256 insufficient')
    for row in here_rows(text,'TREE_PINS'):
        meta,path=row.split('\t',1);need(entry(repo,parent,path)==row,'old exact tree drift '+path)
    seen=set()
    for row in here_rows(text,'INPUTS'):
        digest,path=row.split('  ',1)
        need(re.fullmatch(r'[0-9a-f]{64}',digest) and re.fullmatch(r'[A-Za-z0-9_./-]+',path) and path not in seen,'old pin schema')
        seen.add(path);need(sha(git(repo,'show',parent+':'+path))==digest and entry(repo,parent,path)==entry(repo,BASE,path),'old exact source drift '+path)
    paths={FOLDER+'/'+n for n in ('generate.py','test_wiring.py','README.md')}
    actual={r.split('\t',1)[1] for r in git(repo,'ls-tree','-r',parent,'--',FOLDER).decode().splitlines()}
    need(actual==paths,'follow-up source inventory')
    pins={OLD_PATH:OLD_SHA}
    for path in sorted(paths):
        need(entry(repo,parent,path).startswith('100644 blob '),'follow-up source mode')
        source=git(repo,'show',parent+':'+path)
        if path==FOLDER+'/generate.py':need(source==Path(__file__).read_bytes(),'generator != committed source')
        pins[path]=sha(source)
    need(not seen&set(pins),'duplicate added pin')
    return text,pins
def regression_script():
    # Only fixed labels are public. Each real original command runs exactly
    # once with a canonical private TMPDIR; raw output/FD3 remain suppressed.
    return '''phase=REGRESSIONS
mkdir -m 700 "$temp/regression-tmp"
regression_tmp="$(cd "$temp/regression-tmp" && pwd -P)"
test "$regression_tmp" = "$temp/regression-tmp"
# Runbook diagnostics: only validated fixed-format metadata; never raw
# interpreter/tool output. The same interpreter executes each original suite.
regression_python="$(TMPDIR="$regression_tmp" python3 -B -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 3>&-)"
regression_platform="$(/usr/bin/uname -s 3>&-)"
regression_arch="$(/usr/bin/uname -m 3>&-)"
[[ "$regression_python" =~ ^[0-9]{1,2}\\.[0-9]{1,3}\\.[0-9]{1,3}$ ]]
[[ "$regression_platform" =~ ^(Darwin|Linux)$ ]]
[[ "$regression_arch" =~ ^(arm64|aarch64|x86_64)$ ]]
printf 'D10 V3 REGRESSION ENV python=%s platform=%s arch=%s\\n' "$regression_python" "$regression_platform" "$regression_arch" >&3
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
  printf 'D10 V3 REGRESSION %s script=%s BEGIN utc=%s\\n' "$label" "$script" "$started" >&3
  if TMPDIR="$regression_tmp" "$@" 3>&-; then status=0; else status=$?; fi
  ended="$(regression_utc)" || return 1
  [[ "$status" =~ ^[0-9]{1,3}$ ]] && (( status <= 255 )) || return 1
  if (( status == 0 )); then outcome=PASS; else outcome=FAIL; fi
  printf 'D10 V3 REGRESSION %s script=%s END utc=%s %s exit=%s\\n' "$label" "$script" "$ended" "$outcome" "$status" >&3
  return "$status"
}
run_regression CANDIDATE archive-live-native-draft/test_candidate.py python3 -B ci/archive-live-native-draft/test_candidate.py "$PWD"
run_regression HOST archive-live-host-draft/test_host.py python3 -B ci/archive-live-host-draft/test_host.py "$PWD"
run_regression ORIGINAL archive-live-host-draft/test_original.py python3 -B ci/archive-live-host-draft/test_original.py "$PWD"
run_regression LIFECYCLE archive-live-lifecycle-draft/test_lifecycle.py python3 -B ci/archive-live-lifecycle-draft/test_lifecycle.py "$PWD"
run_regression STATE archive-live-receipt-draft/test_state.py python3 -B ci/archive-live-receipt-draft/test_state.py "$PWD"
run_regression STRUCTURAL-V2 archive-live-structural-draft/test_structural.py python3 -B ci/archive-live-structural-draft/test_structural.py "$PWD"
run_regression STRUCTURAL-V3 archive-live-structural-v3-draft/test_structural.py python3 -B ci/archive-live-structural-v3-draft/test_structural.py "$PWD"
run_regression REVIEW-V3 archive-live-structural-v3-draft/test_review.py env D10_REPO="$PWD" python3 -B ci/archive-live-structural-v3-draft/test_review.py
run_regression CLEAN git-status bash -c 'test -z "$(git status --short --untracked-files=all)"'
printf 'D10 V3 SOURCE REGRESSIONS OK\\n' >&3
'''
def render(repo,parent):
    repo=Path(repo).resolve();text,pins=old_workflow(repo,parent)
    text=exact_replace(text,OLD_PATH,PATH,3)
    text=exact_replace(text,OLD_MESSAGE,MESSAGE,2)
    text=exact_replace(text,OLD_PARENT,parent,2)
    text=exact_replace(text,'name: D10 actual Files archive structural native diagnostic v3','name: D10 actual Files archive structural native diagnostic v3 canonical TMPDIR')
    text=exact_replace(text,'d10v3-transfer-','d10v3tmp-transfer-',4)
    text=exact_replace(text,'d10v3-failed-','d10v3tmp-failed-',3)
    text=exact_replace(text,'d10v3-native.','d10v3tmp-native.')
    old_artifact='d10-archive-live-structural-v3-'+chr(36)+'{{ github.run_id }}'
    text=exact_replace(text,old_artifact,'d10-archive-live-structural-v3-canonical-tmp-'+chr(36)+'{{ github.run_id }}')
    text=exact_replace(text,'          cat > ../trees','          git merge-base --is-ancestor '+BASE+' HEAD\n          git merge-base --is-ancestor '+RUNBOOK+' HEAD\n          cat > ../trees')
    pin_lines=''.join('          '+digest+'  '+path+'\n' for path,digest in sorted(pins.items()))
    text=exact_replace(text,'          INPUTS\n          shasum',pin_lines+'          INPUTS\n          shasum')
    start='          phase=REGRESSIONS\n';end='          phase=TOOLCHAIN\n'
    need(text.count(start)==text.count(end)==1,'old regression phase drift')
    before,rest=text.split(start,1);_,after=rest.split(end,1)
    text=before+''.join('          '+line+'\n' for line in regression_script().splitlines())+end+after
    return text
def verify_activation(repo,parent,head):
    wanted=render(repo,parent).encode();need(re.fullmatch(r'[0-9a-f]{40}',head),'exact head')
    need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'follow-up activation identity')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+PATH and entry(repo,head,PATH).startswith('100644 blob '),'follow-up activation scope')
    need(git(repo,'show',head+':'+PATH)==wanted,'follow-up activation bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify_activation(a.repo,a.parent,a.verify_head);print('D10 V3 CANONICAL TMPDIR WORKFLOW SCOPE ONLY OK')
    else:sys.stdout.write(render(a.repo,a.parent))
