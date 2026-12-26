"""Dormant exact D10 V5 generated plist audit workflow from actual V4 activation."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
BASE='8a10d83ba17c743df801d50c269ecde4689b5c1e';BASE_TREE='ae090e667723f2158c23df5274514ae8097490b6'
OLD_PARENT='42ea71af9c366ded62f3b450dc8d91d67bd77972';REVIEW='3d093c8e209da4e3058379ac5f5c7ed16027f483'
SOURCE_FREEZE='564daddc99e0e9d1654ac8397945f5148881bbcc';SOURCE_TREE='8ff371524fbda4b9af923c12cbf6c2c5f08bf0fa'
OLD_PATH='.github/workflows/duo-d10-archive-live-structural-v4.yml';OLD_SHA='4c5420ea2b05de9f4061e6eaeb44422b477469f4057aa62459cff83cbf11b8fc'
OLD_MESSAGE='Verify actual D10 Files archive recover structural evidence v4 [duo-d10-archive-live-structural-v4]'
PATH='.github/workflows/duo-d10-archive-live-generated-v5.yml';MESSAGE='Verify actual D10 Files archive recover generated plist audit v5 [duo-d10-archive-live-generated-v5]'
FOLDER='ci/archive-live-workflow-v5-draft';V5='ci/archive-live-generated-v5-draft'
V5_TREE='07331bcbe3c84311d02198ab8e8534677bec0958'
V5_PINS={'generated.py':'4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802','lifecycle.py':'46734335b8dff3a36294c802dbf8b4c16f4563e4e72196cf39a7efe1b6b7d875','structural.py':'a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317','run.py':'d37f305aeae1ee49452e90949c9c8f6bc0c4217bbdbc23b0fede62c38d4643b5','cipher_sha.py':'bf6270ee19d0816cbe6a1578a004293c08b49a5aaedae8742a4095a8c38f5a5c','test_lifecycle.py':'572c84b837f21d779126612bb5928eb94db41215b9cca96268a78bdf0c8d9736','test_structural.py':'a4f50fefbfd078c1aa7ec8799bfe88f1931dcb3078d2aea9f03d96752d886cf8','test_generated_v5.py':'834537298512d5b945ec0a8b28a7717ad0a1c85aeb5da5ac7a5128463be35cbb','README.md':'77b6122edeb2a2f5aca26f4b455b73bb0673a8fd84ded145590c3f6cb90d3a8a'}
AUDIT_PINS={'ci/modular-compile-final-audit-draft/audit.py':'17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927','ci/modular-compile-gate-draft/gate.py':'032bb34a89ae82eb36dc8fd0c41c124e75e16ee6d52fd520f551a58c0e05cdb4'}
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
NEW_LABELS=('LIFECYCLE','STRUCTURAL','GENERATED-AUDIT','CLEAN')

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
    need(not entry(repo,parent,PATH),'one-time V5 workflow exists')
    need(git(repo,'rev-parse',BASE+'^{tree}').decode().strip()==BASE_TREE,'actual activation tree drift')
    need(git(repo,'show','-s','--format=%P',BASE).decode().strip()==OLD_PARENT and git(repo,'show','-s','--format=%B',BASE).decode().rstrip('\n')==OLD_MESSAGE,'actual old activation identity')
    need(git(repo,'diff','--no-renames','--name-status',OLD_PARENT,BASE,'--').decode().strip()=='A\t'+OLD_PATH,'actual old activation scope')
    raw=git(repo,'show',BASE+':'+OLD_PATH);need(sha(raw)==OLD_SHA and entry(repo,BASE,OLD_PATH)==entry(repo,parent,OLD_PATH),'actual old workflow drift');text=raw.decode()
    ancestors=re.findall(r'(?m)^          git merge-base --is-ancestor ([0-9a-f]{40}) HEAD$',text)
    need(len(ancestors)==10 and len(set(ancestors))==10,'old exact ancestor inventory')
    need(git(repo,'rev-parse',SOURCE_FREEZE+'^{tree}').decode().strip()==SOURCE_TREE,'actual V5 source freeze tree drift')
    need(entry(repo,SOURCE_FREEZE,V5)=='040000 tree '+V5_TREE+'\t'+V5,'actual V5 committed tree drift')
    for a in (*ancestors,BASE,REVIEW,SOURCE_FREEZE):
        git(repo,'merge-base','--is-ancestor',a,parent);need(int(git(repo,'rev-list','--count',a+'..'+parent))+2+8<=256,'bounded depth256 insufficient')
    for row in here_rows(text,'TREE_PINS'):
        _,path=row.split('\t',1);need(entry(repo,parent,path)==row,'old exact tree drift '+path)
    oldpins={}
    for row in here_rows(text,'INPUTS'):
        digest,path=row.split('  ',1);need(re.fullmatch(r'[0-9a-f]{64}',digest) and re.fullmatch(r'[A-Za-z0-9_./-]+',path) and path not in oldpins,'old exact pin schema')
        need(sha(git(repo,'show',parent+':'+path))==digest and entry(repo,parent,path)==entry(repo,BASE,path),'old exact source drift '+path);oldpins[path]=digest
    newpins={OLD_PATH:OLD_SHA,**folder_pins(repo,parent,V5,V5_PINS,V5_TREE)}
    for path,digest in AUDIT_PINS.items():
        need(entry(repo,parent,path)==entry(repo,REVIEW,path) and entry(repo,parent,path).startswith('100644 blob ') and sha(git(repo,'show',parent+':'+path))==digest,'exact generated audit dependency drift '+path)
        newpins[path]=digest
    # Generator's own three committed files; rendered YAML is distinct.
    own={name:sha(git(repo,'show',parent+':'+FOLDER+'/'+name)) for name in ('README.md','generate.py','test_wiring.py')}
    need(git(repo,'show',parent+':'+FOLDER+'/generate.py')==Path(__file__).read_bytes(),'generator not exact committed source')
    newpins.update(folder_pins(repo,parent,FOLDER,own))
    need(not set(oldpins)&set(newpins),'duplicate new pin')
    return text,newpins

def v5_regressions():
    return '''# Old complete 85 + V4 36 tests and both CLEAN checks above remain byte-identical.
run_v5_regression() {
  local label="$1" script="$2" started ended status outcome
  shift 2
  started="$(regression_utc)" || return 1
  printf 'D10 V5 REGRESSION %s script=%s BEGIN utc=%s\\n' "$label" "$script" "$started" >&3
  if TMPDIR="$regression_tmp" "$@" 3>&-; then status=0; else status=$?; fi
  ended="$(regression_utc)" || return 1
  [[ "$status" =~ ^[0-9]{1,3}$ ]] && (( status <= 255 )) || return 1
  if (( status == 0 )); then outcome=PASS; else outcome=FAIL; fi
  printf 'D10 V5 REGRESSION %s script=%s END utc=%s %s exit=%s\\n' "$label" "$script" "$ended" "$outcome" "$status" >&3
  return "$status"
}
run_v5_regression LIFECYCLE archive-live-generated-v5-draft/test_lifecycle.py python3 -B ci/archive-live-generated-v5-draft/test_lifecycle.py "$PWD"
run_v5_regression STRUCTURAL archive-live-generated-v5-draft/test_structural.py python3 -B ci/archive-live-generated-v5-draft/test_structural.py "$PWD"
run_v5_regression GENERATED-AUDIT archive-live-generated-v5-draft/test_generated_v5.py python3 -B ci/archive-live-generated-v5-draft/test_generated_v5.py "$PWD"
run_v5_regression CLEAN git-status bash -c 'test -z "$(git status --short --untracked-files=all)"'
printf 'D10 V5 SOURCE REGRESSIONS OK\\n' >&3
'''

def render(repo,parent):
    text,pins=validate(repo,parent)
    text=replace(text,OLD_PATH,PATH,3);text=replace(text,OLD_MESSAGE,MESSAGE,2);text=replace(text,OLD_PARENT,parent,2)
    text=replace(text,'name: D10 actual Files archive structural native diagnostic v4 event-only lifecycle','name: D10 actual Files archive structural native diagnostic v5 generated plist audit')
    text=replace(text,'d10v4-transfer-','d10v5-transfer-',4);text=replace(text,'d10v4-failed-','d10v5-failed-',3);text=replace(text,'d10v4-native.','d10v5-native.')
    text=replace(text,'d10-archive-live-structural-v4-${{ github.run_id }}','d10-archive-live-generated-v5-${{ github.run_id }}')
    text=replace(text,'          cat > ../trees',f'          git merge-base --is-ancestor {BASE} HEAD\n          git merge-base --is-ancestor {REVIEW} HEAD\n          git merge-base --is-ancestor {SOURCE_FREEZE} HEAD\n          test "$(git rev-parse {SOURCE_FREEZE}^{{tree}})" = {SOURCE_TREE}\n          cat > ../trees')
    old_rows=here_rows(text,'TREE_PINS');extra=[entry(repo,parent,path) for path in (OLD_PATH,V5,*AUDIT_PINS,FOLDER)]
    need(all(extra),'missing new exact tree');all_rows=sorted(old_rows+extra,key=lambda r:r.split('\t',1)[1])
    text=replace(text,'\n'.join('          '+r for r in old_rows),'\n'.join('          '+r for r in all_rows))
    line=next(x for x in text.splitlines() if x.startswith('          git ls-tree HEAD -- '));text=replace(text,line,line.replace(' | LC_ALL=C',' '+' '.join((OLD_PATH,V5,*AUDIT_PINS,FOLDER))+' | LC_ALL=C'))
    pin_lines=''.join('          '+digest+'  '+path+'\n' for path,digest in sorted(pins.items()))
    text=replace(text,'          INPUTS\n          shasum',pin_lines+'          INPUTS\n          shasum')
    # Preserve all old recipient/version checks; append exact new V5.
    text=replace(text,'          phase=REGRESSIONS\n','          test "$(grep \'^RECIPIENT=\' '+V5+'/structural.py)" = "RECIPIENT=\''+RECIPIENT+'\'"\n          grep -Fq "VERSION=\'D10-ARCHIVE-5\'" '+V5+'/structural.py\n          phase=REGRESSIONS\n')
    text=replace(text,'          phase=TOOLCHAIN\n',''.join('          '+x+'\n' for x in v5_regressions().splitlines())+'          phase=TOOLCHAIN\n')
    text=replace(text,'ci/archive-live-integrated-v4-draft/run.py --repo',V5+'/run.py --repo')
    text=replace(text,'python3 -I -B ci/archive-live-integrated-v4-draft/cipher_sha.py', 'python3 -I -B '+V5+'/cipher_sha.py')
    need(text.count('actions/upload-artifact@')==1 and 'duo-d09-root-273' in text and 'cancel-in-progress: false' in text and 'workflow_dispatch' not in text and 'secrets.' not in text,'workflow invariant')
    need(text.count(V5+'/run.py --repo')==1 and text.count('D10 CIPHERTEXT SHA256 %s')==1,'V5 wrapper/marker scope')
    return text

def verify_activation(repo,parent,head):
    exact(head);wanted=render(repo,parent).encode();need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'V5 activation identity')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+PATH and entry(repo,head,PATH).startswith('100644 blob '),'V5 activation scope')
    need(git(repo,'show',head+':'+PATH)==wanted,'V5 activation bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',required=True,type=Path);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify_activation(a.repo,a.parent,a.verify_head);print('D10 V5 WORKFLOW SCOPE ONLY OK')
    else:sys.stdout.write(render(a.repo,a.parent))
