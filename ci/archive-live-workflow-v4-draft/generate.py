"""Dormant exact D10 integrated V4 native workflow from actual canonical TMP activation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
BASE='0e410406aa3b8551312cddfd6262a6a0a6ec976f';BASE_TREE='7fce43e322cd4f5fb2a2b21bec564f77176eba94'
OLD_PARENT='74b118b7c987d0a556d9ece244ca516c454a480b';REVIEW='029f6fb8ff9ce69c43b1ec78c2cb34ad1ae6442f'
SOURCE_FREEZE='97e3940c4e06c5510e71b928607437072374eaef';SOURCE_TREE='3685335e4fd3d78d29d3ce2a74cdd4fc8c14beab'
OLD_PATH='.github/workflows/duo-d10-archive-live-structural-v3-canonical-tmp.yml';OLD_SHA='99b26da6b78e031a201a95306a32ee0aa946d48e7216d7cdfb7d8440f2117221'
OLD_MESSAGE='Verify actual D10 Files archive recover v3 canonical regression temporary path [duo-d10-archive-live-structural-v3-canonical-tmp]'
PATH='.github/workflows/duo-d10-archive-live-structural-v4.yml';MESSAGE='Verify actual D10 Files archive recover structural evidence v4 [duo-d10-archive-live-structural-v4]'
FOLDER='ci/archive-live-workflow-v4-draft';V4='ci/archive-live-integrated-v4-draft';EVENT='ci/archive-live-created-event-draft'
V4_TREE='c8ad85357387727a502ea122049ff4b40e295869';EVENT_TREE='c1a5ad779e53425a156c33d9664bea696517f0a1'
V4_PINS={
 'lifecycle.py':'425fb85b925da291c8d13d4c6e3fb11d83acc58a01ff6aa86eeccab70f04d862','structural.py':'61389b2275def6b304b6827e1d477730fce684fc70127f2bccc94a7a271267ab','run.py':'36b2491e912d1c264c1c63f6a3b6a33e8b2390db76959e329d8cbd20f4d33f1f','cipher_sha.py':'bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c','test_creation_event.py':'452a0916e0274530b1f0a798d250b0b53be78743a10aa7cd4361ef0a48b91560','test_failure_diagnostic.py':'8b4889c6578df3ae56adb1c1e856ac088f9be7cdaff06fa4e0da2cb6f3e4897e','test_lifecycle.py':'572c84b837f21d779126612bb5928eb94db41215b9cca96268a78bdf0c8d9736','test_review.py':'a46983d0b56a21d96b525fb69608524638a922a19eb974973cc88ce7214c47c5','test_structural.py':'a4f50fefbfd078c1aa7ec8799bfe88f1931dcb3078d2aea9f03d96752d886cf8','test_integration.py':'ccd846a10cacb92a7ea2cca87a1f19a2bd78f23ff4e1f2635e8372cc059ae78e','README.md':'f267c7b595a73d9c2caa254b4aee1cf040c12339933ee5ae037587a34c2e3a03'}
EVENT_PINS={'README.md':'6a13ad052887c777730a8a8ce145ac86c8436aff148023ff43cea35cd606135a','device-created-event-name.patch':'5b7295876bde807c4e623652dac807cc9097df57cb7e126b796247f1701a934d','test_creation_event.py':'1544f6cb397ce3caa325049ce7e3727fbdc3b7190bbde6db16f9fdc20281659a'}
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
OLD_LABELS=('CANDIDATE','HOST','ORIGINAL','LIFECYCLE','STATE','STRUCTURAL-V2','STRUCTURAL-V3','REVIEW-V3','CLEAN')
NEW_LABELS=('LIFECYCLE','STRUCTURAL','REVIEW','CREATION-EVENT','FAILURE-DIAGNOSTIC','INTEGRATION','CLEAN')

def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def sha(b):return hashlib.sha256(b).hexdigest()
def entry(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def replace(s,a,b,count=1):
    need(s.count(a)==count,'exact old workflow anchor drift '+a[:80]);return s.replace(a,b)
def here_rows(text,tag):
    start="<<'"+tag+"'\n";need(text.count(start)==1,'old pin block drift')
    rows=text.split(start,1)[1].split('\n          '+tag,1)[0].splitlines();need(rows and all(r.startswith('          ') for r in rows),'old pin indentation');return [r[10:] for r in rows]
def exact(x):need(re.fullmatch(r'[0-9a-f]{40}',x) is not None,'exact full SHA required')
def folder_pins(repo,parent,folder,pins,tree=None):
    if tree:need(entry(repo,parent,folder)=='040000 tree '+tree+'\t'+folder,'exact new tree drift '+folder)
    rows=git(repo,'ls-tree','-r',parent,'--',folder).decode().splitlines();seen={r.split('\t',1)[1]:r.split('\t',1)[0] for r in rows}
    need(set(seen)=={folder+'/'+name for name in pins},'exact folder inventory drift '+folder)
    out={}
    for name,digest in pins.items():
        path=folder+'/'+name;need(seen[path].startswith('100644 blob '),'new source mode drift '+path)
        data=git(repo,'show',parent+':'+path);need(sha(data)==digest,'exact new file drift '+path);out[path]=digest
    return out

def validate(repo,parent):
    exact(parent);need(git(repo,'rev-parse','--verify',parent+'^{commit}').decode().strip()==parent,'exact parent commit');need(git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete generator history required')
    need(not entry(repo,parent,PATH),'one-time V4 workflow exists')
    need(git(repo,'rev-parse',BASE+'^{tree}').decode().strip()==BASE_TREE,'actual activation tree drift')
    need(git(repo,'show','-s','--format=%P',BASE).decode().strip()==OLD_PARENT and git(repo,'show','-s','--format=%B',BASE).decode().rstrip('\n')==OLD_MESSAGE,'actual old activation identity')
    need(git(repo,'diff','--no-renames','--name-status',OLD_PARENT,BASE,'--').decode().strip()=='A\t'+OLD_PATH,'actual old activation scope')
    raw=git(repo,'show',BASE+':'+OLD_PATH);need(sha(raw)==OLD_SHA and entry(repo,BASE,OLD_PATH)==entry(repo,parent,OLD_PATH),'actual old workflow drift');text=raw.decode()
    ancestors=re.findall(r'(?m)^          git merge-base --is-ancestor ([0-9a-f]{40}) HEAD$',text)
    need(len(ancestors)==7 and len(set(ancestors))==7,'old exact ancestor inventory')
    need(git(repo,'rev-parse',SOURCE_FREEZE+'^{tree}').decode().strip()==SOURCE_TREE,'actual V4 source freeze tree drift')
    need(entry(repo,SOURCE_FREEZE,V4)=='040000 tree '+V4_TREE+'\t'+V4,'actual V4 committed tree drift')
    for a in (*ancestors,BASE,REVIEW,SOURCE_FREEZE):
        git(repo,'merge-base','--is-ancestor',a,parent);need(int(git(repo,'rev-list','--count',a+'..'+parent))+2+8<=256,'bounded depth256 insufficient')
    for row in here_rows(text,'TREE_PINS'):
        _,path=row.split('\t',1);need(entry(repo,parent,path)==row,'old exact tree drift '+path)
    oldpins={}
    for row in here_rows(text,'INPUTS'):
        digest,path=row.split('  ',1);need(re.fullmatch(r'[0-9a-f]{64}',digest) and re.fullmatch(r'[A-Za-z0-9_./-]+',path) and path not in oldpins,'old exact pin schema')
        need(sha(git(repo,'show',parent+':'+path))==digest and entry(repo,parent,path)==entry(repo,BASE,path),'old exact source drift '+path);oldpins[path]=digest
    newpins={OLD_PATH:OLD_SHA,**folder_pins(repo,parent,V4,V4_PINS,V4_TREE),**folder_pins(repo,parent,EVENT,EVENT_PINS,EVENT_TREE)}
    # Generator's own three committed files; rendered YAML is distinct.
    own={name:sha(git(repo,'show',parent+':'+FOLDER+'/'+name)) for name in ('README.md','generate.py','test_wiring.py')}
    need(git(repo,'show',parent+':'+FOLDER+'/generate.py')==Path(__file__).read_bytes(),'generator not exact committed source')
    newpins.update(folder_pins(repo,parent,FOLDER,own))
    need(not set(oldpins)&set(newpins),'duplicate new pin')
    return text,newpins

def v4_regressions():
    return '''# Old complete 85 tests and CLEAN above remain byte-identical.
run_v4_regression() {
  local label="$1" script="$2" started ended status outcome
  shift 2
  started="$(regression_utc)" || return 1
  printf 'D10 V4 REGRESSION %s script=%s BEGIN utc=%s\\n' "$label" "$script" "$started" >&3
  if TMPDIR="$regression_tmp" "$@" 3>&-; then status=0; else status=$?; fi
  ended="$(regression_utc)" || return 1
  [[ "$status" =~ ^[0-9]{1,3}$ ]] && (( status <= 255 )) || return 1
  if (( status == 0 )); then outcome=PASS; else outcome=FAIL; fi
  printf 'D10 V4 REGRESSION %s script=%s END utc=%s %s exit=%s\\n' "$label" "$script" "$ended" "$outcome" "$status" >&3
  return "$status"
}
run_v4_regression LIFECYCLE archive-live-integrated-v4-draft/test_lifecycle.py python3 -B ci/archive-live-integrated-v4-draft/test_lifecycle.py "$PWD"
run_v4_regression STRUCTURAL archive-live-integrated-v4-draft/test_structural.py python3 -B ci/archive-live-integrated-v4-draft/test_structural.py "$PWD"
run_v4_regression REVIEW archive-live-integrated-v4-draft/test_review.py env D10_REPO="$PWD" python3 -B ci/archive-live-integrated-v4-draft/test_review.py
run_v4_regression CREATION-EVENT archive-live-integrated-v4-draft/test_creation_event.py python3 -B ci/archive-live-integrated-v4-draft/test_creation_event.py "$PWD"
run_v4_regression FAILURE-DIAGNOSTIC archive-live-integrated-v4-draft/test_failure_diagnostic.py env D10_REPO="$PWD" python3 -B ci/archive-live-integrated-v4-draft/test_failure_diagnostic.py
run_v4_regression INTEGRATION archive-live-integrated-v4-draft/test_integration.py python3 -B ci/archive-live-integrated-v4-draft/test_integration.py "$PWD"
run_v4_regression CLEAN git-status bash -c 'test -z "$(git status --short --untracked-files=all)"'
printf 'D10 V4 SOURCE REGRESSIONS OK\\n' >&3
'''

def render(repo,parent):
    text,pins=validate(repo,parent)
    text=replace(text,OLD_PATH,PATH,3);text=replace(text,OLD_MESSAGE,MESSAGE,2);text=replace(text,OLD_PARENT,parent,2)
    text=replace(text,'name: D10 actual Files archive structural native diagnostic v3 canonical TMPDIR','name: D10 actual Files archive structural native diagnostic v4 event-only lifecycle')
    text=replace(text,'d10v3tmp-transfer-','d10v4-transfer-',4);text=replace(text,'d10v3tmp-failed-','d10v4-failed-',3);text=replace(text,'d10v3tmp-native.','d10v4-native.')
    text=replace(text,'d10-archive-live-structural-v3-canonical-tmp-${{ github.run_id }}','d10-archive-live-structural-v4-${{ github.run_id }}')
    text=replace(text,'          cat > ../trees',f'          git merge-base --is-ancestor {BASE} HEAD\n          git merge-base --is-ancestor {REVIEW} HEAD\n          git merge-base --is-ancestor {SOURCE_FREEZE} HEAD\n          test "$(git rev-parse {SOURCE_FREEZE}^{{tree}})" = {SOURCE_TREE}\n          cat > ../trees')
    old_rows=here_rows(text,'TREE_PINS');extra=[entry(repo,parent,path) for path in (OLD_PATH,V4,EVENT,FOLDER)]
    need(all(extra),'missing new exact tree');all_rows=sorted(old_rows+extra,key=lambda r:r.split('\t',1)[1])
    text=replace(text,'\n'.join('          '+r for r in old_rows),'\n'.join('          '+r for r in all_rows))
    line=next(x for x in text.splitlines() if x.startswith('          git ls-tree HEAD -- '));text=replace(text,line,line.replace(' | LC_ALL=C',' '+' '.join((OLD_PATH,V4,EVENT,FOLDER))+' | LC_ALL=C'))
    pin_lines=''.join('          '+digest+'  '+path+'\n' for path,digest in sorted(pins.items()))
    text=replace(text,'          INPUTS\n          shasum',pin_lines+'          INPUTS\n          shasum')
    # Old version checks remain; add exact V4 sender checks separately.
    text=replace(text,'          phase=REGRESSIONS\n','          test "$(grep \'^RECIPIENT=\' '+V4+'/structural.py)" = "RECIPIENT=\''+RECIPIENT+'\'"\n          grep -Fq "VERSION=\'D10-ARCHIVE-4\'" '+V4+'/structural.py\n          phase=REGRESSIONS\n')
    text=replace(text,'          phase=TOOLCHAIN\n',''.join('          '+x+'\n' for x in v4_regressions().splitlines())+'          phase=TOOLCHAIN\n')
    text=replace(text,'ci/archive-live-workflow-v3-draft/run.py --repo','ci/archive-live-integrated-v4-draft/run.py --repo')
    marker='          if [[ "$result" = 1 ]]; then touch "$runner_temp/d10v4-failed-$GITHUB_RUN_ID"; fi'
    text=replace(text,marker,'          cipher_sha="$(python3 -I -B '+V4+'/cipher_sha.py "$transfer/object.age" 3>&-)"\n          [[ "$cipher_sha" =~ ^[0-9a-f]{64}$ ]]\n          printf \'D10 CIPHERTEXT SHA256 %s\\n\' "$cipher_sha" >&3\n'+marker)
    need(text.count('actions/upload-artifact@')==1 and 'duo-d09-root-273' in text and 'cancel-in-progress: false' in text and 'workflow_dispatch' not in text and 'secrets.' not in text,'workflow invariant')
    need(text.count(V4+'/run.py --repo')==1 and text.count('D10 CIPHERTEXT SHA256 %s')==1,'V4 wrapper/marker scope')
    return text

def verify_activation(repo,parent,head):
    exact(head);wanted=render(repo,parent).encode();need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'V4 activation identity')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+PATH and entry(repo,head,PATH).startswith('100644 blob '),'V4 activation scope')
    need(git(repo,'show',head+':'+PATH)==wanted,'V4 activation bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify_activation(a.repo,a.parent,a.verify_head);print('D10 V4 WORKFLOW SCOPE ONLY OK')
    else:sys.stdout.write(render(a.repo,a.parent))
