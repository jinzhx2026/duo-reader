"""Dormant fresh exact one-time PDF dual activation from unassigned prior run."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
BASE='3b47add565c3a94a39ce16263a4518b222100315'
OLD_PARENT='57f582902fd2cf013a4f8a1d56a5b3ccb7a03a2b'
RUNBOOK='d5aa082cedfad3430e8c647efa872137582ca77a'
OLD='.github/workflows/duo-pdf-dual-deadline-d09.yml'
OLD_SHA='c40e3bef726371039e5e3794ad2b604c6ae1948547195fce0dd8ce287c076bf9'
OLD_MESSAGE='Verify actual dual PDF semantic picker and AX with cooperative 180m deadline [duo-pdf-dual-deadline]'
FOLDER='ci/pdf-deadline-fresh-workflow-draft'
NEW='.github/workflows/duo-pdf-dual-deadline-fresh-d09.yml'
MESSAGE='Verify actual dual PDF semantic picker and AX on fresh cooperative 180m lease [duo-pdf-dual-deadline-fresh]'
LABELS=('D09','PDF-SINGLE','PDF-DUAL','FORMAT','STRICT-ORIGINAL','SOURCE-LINKS','DECODER','PICKER','DEADLINE','ADMISSION','COORDINATOR','OUTER','OUTER-INDEPENDENT')
SCRIPTS=('ci/d09','ci/pdf-d09','ci/pdf-dual-d09','ci/format-candidates','ci/test_d09_original_gate.py','source-links','ci/cancel-decoder-preflight-draft','ci/pdf-dual-picker-draft','ci/native-deadline-draft','ci/pdf-deadline-admission-draft','ci/pdf-deadline-coordinator-draft/test_coordinator.py','ci/pdf-deadline-outer-draft/test_outer.py','ci/pdf-deadline-outer-draft/test_late_outer_independent.py')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def sha(b):return hashlib.sha256(b).hexdigest()
def entry(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def exact(s,a,b,n=1):
    need(s.count(a)==n,'old workflow anchor drift '+a[:60]);return s.replace(a,b)
def inputs(text):
    raw=text.split("          cat > ../inputs <<'END'\n",1)[1].split('\n          END',1)[0]
    pins={}
    for row in raw.splitlines():
        m=re.fullmatch(r'          ([a-f0-9]{64})  ([A-Za-z0-9_./-]+)',row)
        need(m is not None and m[2] not in pins,'old input ledger');pins[m[2]]=m[1]
    return pins
def validate(repo,parent):
    need(re.fullmatch(r'[0-9a-f]{40}',parent) and git(repo,'rev-parse','--verify',parent+'^{commit}').decode().strip()==parent,'exact parent')
    need(git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','full graph required')
    need(not entry(repo,parent,NEW),'fresh activation already exists')
    need(git(repo,'show','-s','--format=%P',BASE).decode().strip()==OLD_PARENT and git(repo,'show','-s','--format=%B',BASE).decode().rstrip('\n')==OLD_MESSAGE,'actual old activation identity')
    need(git(repo,'diff','--no-renames','--name-status',OLD_PARENT,BASE,'--').decode().strip()=='A\t'+OLD,'actual old activation scope')
    raw=git(repo,'show',BASE+':'+OLD);need(sha(raw)==OLD_SHA and entry(repo,BASE,OLD)==entry(repo,parent,OLD),'old exact activation drift')
    text=raw.decode();pins=inputs(text);need(len(pins)==98,'old pin count')
    for p,d in pins.items():need(sha(git(repo,'show',parent+':'+p))==d and entry(repo,parent,p)==entry(repo,BASE,p),'old exact pin drift '+p)
    for p,d in re.findall(r'test "\$\(git rev-parse HEAD:([^)]*)\)" = "([0-9a-f]{40})"',text):
        need(git(repo,'rev-parse',parent+':'+p).decode().strip()==d,'old exact tree drift '+p)
    old_refs=re.findall(r'(?m)^          git merge-base --is-ancestor ([0-9a-f]{40}) HEAD$',text)
    need(len(old_refs)==10 and len(set(old_refs))==10,'old ancestor inventory')
    counts={}
    for ref in (*old_refs,BASE,RUNBOOK):
        git(repo,'merge-base','--is-ancestor',ref,parent)
        distance=int(git(repo,'rev-list','--count',ref+'..'+parent))
        need(distance+2<=256,'depth256 insufficient');counts[ref]=distance+1
    files={FOLDER+'/'+n for n in ('build_wiring.py','test_wiring.py','README.md')}
    actual={row.split('\t',1)[1] for row in git(repo,'ls-tree','-r',parent,'--',FOLDER).decode().splitlines()}
    need(files==actual,'new source inventory')
    extra={OLD:OLD_SHA}
    for path in sorted(files):
        need(entry(repo,parent,path).startswith('100644 blob '),'new source mode')
        b=git(repo,'show',parent+':'+path)
        if path.endswith('/build_wiring.py'):need(b==Path(__file__).read_bytes(),'generator not exact committed bytes')
        extra[path]=sha(b)
    need(not set(extra)&set(pins),'duplicate new input')
    return text,counts,extra
def regression_prefix():
    return '''phase=REGRESSIONS
mkdir -m 700 "$temp/regression-tmp"
regression_tmp="$(cd "$temp/regression-tmp" && pwd -P)"
test "$regression_tmp" = "$temp/regression-tmp"
regression_python="$(TMPDIR="$regression_tmp" python3 -B -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 3>&-)"
regression_platform="$(/usr/bin/uname -s 3>&-)"
regression_arch="$(/usr/bin/uname -m 3>&-)"
[[ "$regression_python" =~ ^[0-9]{1,2}\\.[0-9]{1,3}\\.[0-9]{1,3}$ ]]
[[ "$regression_platform" =~ ^(Darwin|Linux)$ ]]
[[ "$regression_arch" =~ ^(arm64|aarch64|x86_64)$ ]]
printf 'PDF DUAL REGRESSION ENV python=%s platform=%s arch=%s\\n' "$regression_python" "$regression_platform" "$regression_arch" >&3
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
  printf 'PDF DUAL REGRESSION %s script=%s BEGIN utc=%s\\n' "$label" "$script" "$started" >&3
  if TMPDIR="$regression_tmp" "$@" 3>&-; then status=0; else status=$?; fi
  ended="$(regression_utc)" || return 1
  [[ "$status" =~ ^[0-9]{1,3}$ ]] && (( status <= 255 )) || return 1
  if (( status == 0 )); then outcome=PASS; else outcome=FAIL; fi
  printf 'PDF DUAL REGRESSION %s script=%s END utc=%s %s exit=%s\\n' "$label" "$script" "$ended" "$outcome" "$status" >&3
  return "$status"
}
'''
def regression_block(old):
    start='          python3 -I -B -m unittest discover -s ci/d09 -v 3>&-\n'
    end="          printf 'PDF_DUAL_DEADLINE_REGRESSIONS OK\\n' >&3\n"
    need(old.count(start)==old.count(end)==1,'old regression anchors')
    lines=(start+old.split(start,1)[1].split(end,1)[0]).splitlines()
    need(len(lines)==len(LABELS),'old regression inventory')
    out=regression_prefix()
    for label,script,line in zip(LABELS,SCRIPTS,lines):
        command=line.strip()
        if label=='SOURCE-LINKS':
            need(command.startswith('test -z "$(find ci/d09 ') and command.endswith(' -type l -print)"') and "'" not in command,'old symlink scope')
            command="bash -c '"+command+"'"
        else:
            need(command.startswith('python3 -I -B ') and script in command and command.endswith(' 3>&-'),'old exact regression command')
            command=command.removesuffix(' 3>&-')
        out+='run_regression '+label+' '+script+' '+command+'\n'
    return start+old.split(start,1)[1].split(end,1)[0],''.join('          '+x+'\n' for x in out.splitlines())
def render(repo,parent):
    repo=Path(repo).resolve();text,counts,pins=validate(repo,parent)
    text=exact(text,OLD,NEW,3);text=exact(text,OLD_PARENT,parent,3);text=exact(text,OLD_MESSAGE,MESSAGE)
    text=exact(text,'name: D09 actual dual PDF picker/AX with cooperative 180m boundary','name: D09 actual dual PDF picker/AX fresh cooperative 180m boundary')
    text=exact(text,'temp=$(mktemp -d "$RUNNER_TEMP/d09.XXXXXXXX")','runner_temp_canonical="$(cd "$RUNNER_TEMP" && pwd -P)"\n          temp=$(mktemp -d "$runner_temp_canonical/d09.XXXXXXXX")')
    start='          # BEGIN PINNED BASELINE ANCESTRY\n';end='          # END PINNED BASELINE ANCESTRY\n'
    a,b=text.split(start,1);_,c=b.split(end,1)
    lines=''.join('          git cat-file -e '+ref+'^{commit}\n          git merge-base --is-ancestor '+ref+' HEAD\n          test "$(git rev-list --count '+ref+'..HEAD)" = "'+str(n)+'"\n' for ref,n in counts.items())
    text=a+start+lines+end+c
    text=exact(text,'          base='+parent+'\n          test "$(git show -s --format=%P HEAD)" = "'+parent+'"','          base='+parent+'\n          test "$(git show -s --format=%P HEAD)" = "'+parent+'"\n          test "$(git show -s --format=%B HEAD)" = \''+MESSAGE+'\'')
    pin_lines=''.join('          '+digest+'  '+path+'\n' for path,digest in sorted(pins.items()))
    text=exact(text,'          END\n          printf',pin_lines+'          END\n          printf')
    before,after=regression_block(text);text=exact(text,before,after)
    old_age='          python3 -I -B ci/pdf-deadline-outer-draft/test_outer.py OuterTests.test_real_allowlist_age_pipeline_synthetic_failure_receipt OuterTests.test_real_allowlist_empty_proof_does_not_fabricate_receipt -v 3>&-'
    text=exact(text,old_age,'          run_regression AGE-SMOKE ci/pdf-deadline-outer-draft/test_outer.py '+old_age.strip().removesuffix(' 3>&-'))
    text=exact(text,'d09-pdf-dual-deadline-'+chr(36)+'{{ github.run_id }}','d09-pdf-dual-deadline-fresh-'+chr(36)+'{{ github.run_id }}')
    return text
def verify_activation(repo,parent,head):
    expected=render(repo,parent).encode();need(re.fullmatch(r'[0-9a-f]{40}',head),'exact head')
    need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'activation identity')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW and entry(repo,head,NEW).startswith('100644 blob '),'activation scope')
    need(git(repo,'show',head+':'+NEW)==expected,'activation bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify_activation(a.repo,a.parent,a.verify_head);print('PDF DUAL FRESH WORKFLOW SCOPE ONLY OK')
    else:sys.stdout.write(render(a.repo,a.parent))
