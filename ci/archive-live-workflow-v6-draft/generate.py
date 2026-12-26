"""Exact D10 V6 callback-stream native workflow, derived from actual V5 activation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
BASE='f3203e5861106c1a91ec063e1dbfe47be0bc0e5a';BASE_TREE='0fe9760af79865f7880db7d92f933a1dede108b1'
OLD_PARENT='ba9cccd1dba766c38709e33d1b4df55d9e12206a'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
SOURCE_FREEZE='a011625c439ed46f4de59482897aef401bc02391';SOURCE_TREE='eeacf1423794a4d2a05d0ca025d60dc36ef6b0ad'
OLD_PATH='.github/workflows/duo-d10-archive-live-generated-v5.yml';OLD_SHA='5ef4a8cd66cd87b35656e194edfa9cb9f74b89102844dcbf4f9af34afd239f07'
OLD_MESSAGE='Verify actual D10 Files archive recover generated plist audit v5 [duo-d10-archive-live-generated-v5]'
PATH='.github/workflows/duo-d10-archive-live-callback-v6.yml';MESSAGE='Verify actual D10 Files archive recover live callback stream v6 [duo-d10-archive-live-callback-v6]'
FOLDER='ci/archive-live-workflow-v6-draft';V6='ci/archive-live-callback-v6-draft'
V6_PINS={'callback_stream.py':'57a675d3a7ca0d2ab009f261acf332f4d613d8bec67fc8a9ae9c2ebd135b15c1','lifecycle.py':'b6b0f92d70053392367e4a9a3a20977c52ead148a086fbc0c2d705288f2e3dd3','structural.py':'47ad9ccb53e43a8d7efc7ad0355002afd2803afd30f53dfd665bcd65b9fb50ed','run.py':'6e0ef5d9d40e765fe022d1ed9a43a8a762395f4d987a077584d6527a6e26b6fa','test_callback_stream.py':'1ba760cb1cdbcf49df8a0947507a02f93141dc224c5afdb53a258ac9cbf40b57'}
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
NEW_LABELS=('CALLBACK-STREAM','CLEAN')

def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def sha(b):return hashlib.sha256(b).hexdigest()
def entry(repo,ref,p):return git(repo,'ls-tree',ref,'--',p).decode().strip()
def replace(s,a,b,count=1):
    need(s.count(a)==count,'exact historical workflow anchor drift '+a[:80]);return s.replace(a,b)
def here_rows(text,tag):
    start="<<'"+tag+"'\n";need(text.count(start)==1,'old pin block drift')
    rows=text.split(start,1)[1].split('\n          '+tag,1)[0].splitlines();need(rows and all(r.startswith('          ') for r in rows),'old pin indentation');return [r[10:] for r in rows]
def exact(x):need(re.fullmatch(r'[0-9a-f]{40}',x) is not None,'exact full SHA required')
def folder_pins(repo,parent,folder,pins):
    rows=git(repo,'ls-tree','-r',parent,'--',folder).decode().splitlines();seen={r.split('\t',1)[1]:r.split('\t',1)[0] for r in rows}
    need(set(seen)=={folder+'/'+name for name in pins},'exact folder inventory drift '+folder)
    out={}
    for name,digest in pins.items():
        path=folder+'/'+name;need(seen[path].startswith('100644 blob '),'new source mode drift '+path)
        data=git(repo,'show',parent+':'+path);need(sha(data)==digest,'exact new file drift '+path);out[path]=digest
    return out

def validate(repo,parent):
    exact(parent);need(git(repo,'rev-parse','--verify',parent+'^{commit}').decode().strip()==parent,'exact parent commit');need(git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete generator history required')
    need(not entry(repo,parent,PATH),'one-time V6 workflow exists')
    need(git(repo,'rev-parse',BASE+'^{tree}').decode().strip()==BASE_TREE,'actual activation tree drift')
    need(git(repo,'show','-s','--format=%P',BASE).decode().strip()==OLD_PARENT and git(repo,'show','-s','--format=%B',BASE).decode().rstrip('\n')==OLD_MESSAGE,'actual old activation identity')
    need(git(repo,'diff','--no-renames','--name-status',OLD_PARENT,BASE,'--').decode().strip()=='A\t'+OLD_PATH,'actual old activation scope')
    raw=git(repo,'show',BASE+':'+OLD_PATH);need(sha(raw)==OLD_SHA and entry(repo,BASE,OLD_PATH)==entry(repo,parent,OLD_PATH),'actual old workflow drift');text=raw.decode()
    ancestors=re.findall(r'(?m)^          git merge-base --is-ancestor ([0-9a-f]{40}) HEAD$',text)
    need(len(ancestors)==13 and len(set(ancestors))==13,'old exact ancestor inventory')
    freeze=SOURCE_FREEZE;freeze_tree=SOURCE_TREE
    need(git(repo,'rev-parse',freeze+'^{tree}').decode().strip()==freeze_tree,'actual V6 source freeze tree drift')
    need(entry(repo,freeze,V6)==entry(repo,parent,V6),'V6 source freeze folder drift')
    for a in (*ancestors,BASE,FORMAL,freeze):
        git(repo,'merge-base','--is-ancestor',a,parent);need(int(git(repo,'rev-list','--count',a+'..'+parent))+2+8<=256,'bounded depth256 insufficient')
    for row in here_rows(text,'TREE_PINS'):
        _,path=row.split('\t',1);need(entry(repo,parent,path)==row,'old exact tree drift '+path)
    oldpins={}
    for row in here_rows(text,'INPUTS'):
        digest,path=row.split('  ',1);need(re.fullmatch(r'[0-9a-f]{64}',digest) and re.fullmatch(r'[A-Za-z0-9_./-]+',path) and path not in oldpins,'old exact pin schema')
        need(sha(git(repo,'show',parent+':'+path))==digest and entry(repo,parent,path)==entry(repo,BASE,path),'old exact source drift '+path);oldpins[path]=digest
    newpins={OLD_PATH:OLD_SHA,**folder_pins(repo,parent,V6,V6_PINS)}
    # Generator's exact three committed files, never the future YAML itself.
    own={name:sha(git(repo,'show',parent+':'+FOLDER+'/'+name)) for name in ('README.md','generate.py','test_wiring.py')}
    need(git(repo,'show',parent+':'+FOLDER+'/generate.py')==Path(__file__).read_bytes(),'generator not exact committed source')
    newpins.update(folder_pins(repo,parent,FOLDER,own));need(not set(oldpins)&set(newpins),'duplicate new pin')
    return text,newpins,freeze,freeze_tree

def v6_regressions():
    return '''# Old complete 146 tests and all three CLEAN checks above remain byte-identical.
run_v6_regression() {
  local label="$1" script="$2" started ended status outcome
  shift 2
  started="$(regression_utc)" || return 1
  printf 'D10 V6 REGRESSION %s script=%s BEGIN utc=%s\\n' "$label" "$script" "$started" >&3
  if TMPDIR="$regression_tmp" "$@" 3>&-; then status=0; else status=$?; fi
  ended="$(regression_utc)" || return 1
  [[ "$status" =~ ^[0-9]{1,3}$ ]] && (( status <= 255 )) || return 1
  if (( status == 0 )); then outcome=PASS; else outcome=FAIL; fi
  printf 'D10 V6 REGRESSION %s script=%s END utc=%s %s exit=%s\\n' "$label" "$script" "$ended" "$outcome" "$status" >&3
  return "$status"
}
run_v6_regression CALLBACK-STREAM archive-live-callback-v6-draft/test_callback_stream.py python3 -B ci/archive-live-callback-v6-draft/test_callback_stream.py "$PWD"
run_v6_regression CLEAN git-status bash -c 'test -z "$(git status --short --untracked-files=all)"'
printf 'D10 V6 SOURCE REGRESSIONS OK\\n' >&3
'''

def render(repo,parent):
    text,pins,freeze,freeze_tree=validate(repo,parent)
    text=replace(text,OLD_PATH,PATH,3);text=replace(text,OLD_MESSAGE,MESSAGE,2);text=replace(text,OLD_PARENT,parent,2)
    text=replace(text,'name: D10 actual Files archive structural native diagnostic v5 generated plist audit','name: D10 actual Files archive structural native diagnostic v6 live callback stream')
    text=replace(text,'d10v5-transfer-','d10v6-transfer-',4);text=replace(text,'d10v5-failed-','d10v6-failed-',3);text=replace(text,'d10v5-native.','d10v6-native.')
    text=replace(text,'d10-archive-live-generated-v5-${{ github.run_id }}','d10-archive-live-callback-v6-${{ github.run_id }}')
    text=replace(text,'          cat > ../trees',f'          git merge-base --is-ancestor {BASE} HEAD\n          git merge-base --is-ancestor {FORMAL} HEAD\n          git merge-base --is-ancestor {freeze} HEAD\n          test "$(git rev-parse {freeze}^{{tree}})" = {freeze_tree}\n          cat > ../trees')
    old_rows=here_rows(text,'TREE_PINS');extra=[entry(repo,parent,path) for path in (OLD_PATH,V6,FOLDER)]
    need(all(extra),'missing new exact tree');all_rows=sorted(old_rows+extra,key=lambda r:r.split('\t',1)[1])
    text=replace(text,'\n'.join('          '+r for r in old_rows),'\n'.join('          '+r for r in all_rows))
    line=next(x for x in text.splitlines() if x.startswith('          git ls-tree HEAD -- '));text=replace(text,line,line.replace(' | LC_ALL=C',' '+' '.join((OLD_PATH,V6,FOLDER))+' | LC_ALL=C'))
    pin_lines=''.join('          '+digest+'  '+path+'\n' for path,digest in sorted(pins.items()))
    text=replace(text,'          INPUTS\n          shasum',pin_lines+'          INPUTS\n          shasum')
    text=replace(text,'          phase=REGRESSIONS\n','          test "$(grep \'^RECIPIENT=\' '+V6+'/structural.py)" = "RECIPIENT=\''+RECIPIENT+'\'"\n          grep -Fq "VERSION=\'D10-ARCHIVE-6\'" '+V6+'/structural.py\n          phase=REGRESSIONS\n')
    text=replace(text,'          phase=TOOLCHAIN\n',''.join('          '+x+'\n' for x in v6_regressions().splitlines())+'          phase=TOOLCHAIN\n')
    text=replace(text,'ci/archive-live-generated-v5-draft/run.py --repo',V6+'/run.py --repo')
    # Existing pinned V5 stable-cipher SHA helper is explicitly reused; no raw callback or diagnostics leave fd3.
    need(text.count('actions/upload-artifact@')==1 and 'duo-d09-root-273' in text and 'cancel-in-progress: false' in text and 'workflow_dispatch' not in text and 'secrets.' not in text,'workflow invariant')
    need(text.count(V6+'/run.py --repo')==1 and text.count('ci/archive-live-generated-v5-draft/cipher_sha.py')>=1 and text.count('D10 CIPHERTEXT SHA256 %s')==1,'V6 wrapper/marker scope')
    return text

def verify_activation(repo,parent,head):
    exact(head);wanted=render(repo,parent).encode();need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'V6 activation identity')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+PATH and entry(repo,head,PATH).startswith('100644 blob '),'V6 activation scope')
    need(git(repo,'show',head+':'+PATH)==wanted,'V6 activation bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify_activation(a.repo,a.parent,a.verify_head);print('D10 V6 WORKFLOW SCOPE ONLY OK')
    else:sys.stdout.write(render(a.repo,a.parent))
