"""Distinct dormant F04 negative-state V2 exact one-case outer."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
OLD='ci/f04-native-workflow-draft/generate.py';OLD_SHA='54a316959b9fe00b943bfc6021b992aa112c6ee4b6e201d997fc4da89d4fbea9'
OLD_TEST='ci/f04-native-workflow-draft/test_wiring.py';OLD_TEST_SHA='a7e32c9b2cf265028a9cbebc6f526c8dbbba4dbf903b5a8a8bd3586b3bf30793'
FREEZE='2fe3a6ebcc1a4fbdd72115a863decbc7c953e539';TREE='54d769ba6262cebcee095241f3ed476e648883b1'
V2='ci/f04-negative-state-v2-draft';DIR='ci/f04-negative-v2-workflow-draft';FILES=('README.md','generate.py','test_wiring.py')
PINS={V2+'/README.md':'f867484ca53cdd8faef8a4b3280dfce15d4465de92b61cf1ae95964eb64d681c',V2+'/receipt_v2.py':'47f2c185b99cc82e56657187f8c82678791ec04528ed93cf270642f522e7e44c',V2+'/run.py':'f6f436aa05569579ae8b269eaa144bc28268726d870ccdeff67b0776d4d6fca5',V2+'/test_replay.py':'fde5f7d0cd51fe3a369fec228b8a40964bb2722d434e0f1ada2d4e84ca093e9d'}
NEW='.github/workflows/duo-f04-negative-structural-v2.yml';MESSAGE='Verify F04 negative decision with corrected immutable checkpoint replay [duo-f04-negative-structural-v2]'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120)
def row(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def blob(repo,ref,p):
    need(re.fullmatch(r'100644 blob [a-f0-9]{40}\t'+re.escape(p),row(repo,ref,p)),'unsafe exact source '+p)
    return git(repo,'show',ref+':'+p)
def once(s,a,b,n=1):need(s.count(a)==n,'old F04 template drift '+a[:60]);return s.replace(a,b)
def original(repo,parent):
    raw=blob(repo,parent,OLD);need(sha(raw)==OLD_SHA and sha(blob(repo,parent,OLD_TEST))==OLD_TEST_SHA,'exact old generator sources')
    m=types.ModuleType('f04_negative_old_generator');m.__file__=str(repo/OLD);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m

def labeled(text):
    start='          TMPDIR="$regression_tmp" python3 -B ci/f04-decision-failclosed-draft/test_source.py "$PWD" 3>&-\n';end='          test -z "$(git status --short --untracked-files=all)"\n'
    need(text.count(start)==1,'old regression start scope');before,rest=text.split(start,1);need(rest.count(end)==1,'old regression end scope');body,after=rest.split(end,1);old=start+body
    lines=old.splitlines();need(len(lines)==8,'old four exact regression suites')
    prefix=r'''regression_python="$(TMPDIR="$regression_tmp" python3 -B -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])' 3>&-)"
regression_platform="$(/usr/bin/uname -s 3>&-)"
regression_arch="$(/usr/bin/uname -m 3>&-)"
[[ "$regression_python" =~ ^[0-9]{1,2}\.[0-9]{1,3}\.[0-9]{1,3}$ ]]
[[ "$regression_platform" =~ ^(Darwin|Linux)$ ]]
[[ "$regression_arch" =~ ^(arm64|aarch64|x86_64)$ ]]
printf 'F04 V2 REGRESSION ENV python=%s platform=%s arch=%s\n' "$regression_python" "$regression_platform" "$regression_arch" >&3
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
  printf 'F04 V2 REGRESSION %s script=%s BEGIN utc=%s\n' "$label" "$script" "$started" >&3
  if TMPDIR="$regression_tmp" "$@" 3>&-; then status=0; else status=$?; fi
  ended="$(regression_utc)" || return 1
  [[ "$status" =~ ^[0-9]{1,3}$ ]] && (( status <= 255 )) || return 1
  if (( status == 0 )); then outcome=PASS; else outcome=FAIL; fi
  printf 'F04 V2 REGRESSION %s script=%s END utc=%s %s exit=%s\n' "$label" "$script" "$ended" "$outcome" "$status" >&3
  return "$status"
}
'''
    for i,(label,script) in enumerate((('FAILCLOSED','ci/f04-decision-failclosed-draft/test_source.py'),('COMBINED35','ci/f04-native-35-draft/test_prepare.py'),('HOST','ci/f04-native-host-draft/test_state.py'),('RECEIPT','ci/f04-native-receipt-draft/test_receipt.py'))):
        want='          TMPDIR="$regression_tmp" python3 -B '+script+' "$PWD" 3>&-';need(lines[2*i]==want and lines[2*i+1].startswith("          printf 'F04 "),'exact old suite drift')
        prefix+='run_regression '+label+' '+script+' python3 -B '+script+' "$PWD"\n'
    prefix+='run_regression V2-REPLAY '+V2+' python3 -I -B -m unittest discover -s '+V2+' -v\n'
    return before+''.join('          '+x+'\n' for x in prefix.splitlines())+end+after

def render(repo,parent):
    repo=Path(repo).resolve();need(re.fullmatch(r'[a-f0-9]{40}',parent) and not row(repo,parent,NEW),'exact fresh F04 V2 path')
    old=original(repo,parent);need(not row(repo,parent,old.PATH),'old negative V1 workflow present')
    need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact V2 freeze tree')
    need(row(repo,parent,V2)==row(repo,FREEZE,V2),'V2 source tree drift')
    need(set(git(repo,'ls-tree','-r','--name-only',parent,'--',V2).decode().splitlines())==set(PINS),'V2 exact source inventory')
    extra={OLD:OLD_SHA,OLD_TEST:OLD_TEST_SHA,**PINS}
    own=git(repo,'ls-tree','-r','--name-only',parent,'--',DIR).decode().splitlines();need(set(own)=={DIR+'/'+f for f in FILES},'exact new source inventory')
    for p in own:
        raw=blob(repo,parent,p);need((repo/p).read_bytes()==raw,'new source checkout drift');extra[p]=sha(raw)
    for p,h in extra.items():need(sha(blob(repo,parent,p))==h,'exact new source '+p)
    text=old.render(repo,parent);counts={}
    for ref in (old.FORMAL,old.OLD,old.HOST_FREEZE,old.SOURCE_FREEZE,old.RECEIPT_FREEZE,FREEZE):
        git(repo,'merge-base','--is-ancestor',ref,parent);distance=int(git(repo,'rev-list','--count',ref+'..'+parent));need(distance+2<=256,'bounded ancestry insufficient');counts[ref]=distance+1
    text=once(text,old.PATH,NEW,3);text=once(text,old.MESSAGE,MESSAGE,2)
    text=once(text,'name: F04 actual negative citation decision structural diagnostic v1','name: F04 actual negative citation decision structural diagnostic v2')
    text=once(text,'      github.repository ==','      success() && !cancelled() && github.repository ==')
    text=text.replace('f04v1-','f04v2-').replace('f04-negative-structural-v1-','f04-negative-structural-v2-')
    text=once(text,'python3 -B '+old.RECEIPT+'/run.py --repo','python3 -B '+V2+'/run.py --repo')
    a='          cat > ../trees <<\'TREE_PINS\'\n';lines='          # BEGIN EXACT V2 ANCESTRY\n'+''.join('          git cat-file -e '+ref+'^{commit}\n          git merge-base --is-ancestor '+ref+' HEAD\n          test "$(git rev-list --count '+ref+'..HEAD)" = "'+str(n)+'"\n' for ref,n in counts.items())+'          # END EXACT V2 ANCESTRY\n'
    text=once(text,a,lines+a)
    text=once(text,'          INPUTS\n          shasum',''.join('          '+h+'  '+p+'\n' for p,h in sorted(extra.items()))+'          INPUTS\n          shasum')
    text=labeled(text)
    text=once(text,'      - name: Transfer ciphertext only\n        uses:','      - name: Transfer ciphertext only\n        id: transfer_ciphertext\n        if: ${{ success() && !cancelled() }}\n        timeout-minutes: 3\n        uses:')
    text=once(text,'      - name: Preserve native outcome (visual review separate)\n        shell: bash\n        run: test ! -e "$RUNNER_TEMP/f04v2-failed-$GITHUB_RUN_ID"','''      - name: Preserve native and actual transfer outcome (visual review separate)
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
          test ! -e "$RUNNER_TEMP/f04v2-failed-$GITHUB_RUN_ID"''')
    return text

def verify(repo,parent,head):
    need(re.fullmatch(r'[a-f0-9]{40}',head),'exact head');want=render(repo,parent).encode()
    need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'activation identity');need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW,'activation scope');need(blob(repo,head,NEW)==want,'activation bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('F04 NEGATIVE V2 WORKFLOW SCOPE ONLY OK')
    else:sys.stdout.write(render(a.repo,a.parent))
