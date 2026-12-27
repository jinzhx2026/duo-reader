"""Exact pinned native paired transition outer; only bounded ancestry and distinct activation change."""
import argparse,hashlib,re,subprocess as sp,sys,types
from pathlib import Path
OLD_DIR='ci/duo-transition-workflow-draft'
DIR='ci/duo-transition-512-workflow-draft'
OLD=OLD_DIR+'/build_wiring.py';OLD_SHA='0ea427b6f66f0f2ead92f83dbc3dd3f9193f025cb5cd49db74d77e3920f95419'
OLD_TREE='9365f642f49e1241e9d7b8b8c97c885fc2f92caa'
FREEZE='95ea86c0d356fb5593273cdf1121d8fc1da91f81';FREEZE_TREE='76f788ad9fe212f3099f362c42a3a174b3ff4291'
OLD_WORKFLOW='.github/workflows/duo-transition-d09.yml'
WORKFLOW='.github/workflows/duo-transition-bounded512-d09.yml'
MESSAGE='Verify actual native Duo TXT outer-inner-outer transition bounded512 [duo-transition-bounded512]'
FILES=('README.md','build_wiring.py','test_wiring.py')
def git(*a):return sp.check_output(['git','--no-replace-objects',*a],timeout=120)
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def once(text,a,b):need(text.count(a)==1,'exact transition template anchor '+a);return text.replace(a,b,1)
def old_module(parent):
    need(re.fullmatch(r'[a-f0-9]{40}',parent) and git('rev-parse',parent).decode().strip()==parent and git('rev-parse','--is-shallow-repository').strip()==b'false','exact full parent history')
    need(git('rev-parse',FREEZE+'^{tree}').decode().strip()==FREEZE_TREE,'exact frozen generator commit');git('merge-base','--is-ancestor',FREEZE,parent)
    need(git('rev-parse',parent+':'+OLD_DIR).decode().strip()==OLD_TREE,'exact historical generator tree')
    need(not git('ls-tree',parent,'--',OLD_WORKFLOW,WORKFLOW),'previous or new workflow already present')
    rows=git('ls-tree','-r',parent,'--',DIR).decode().splitlines()
    need(sorted(row.split('\t')[1] for row in rows)==[DIR+'/'+n for n in FILES] and all(row.startswith('100644 blob ') for row in rows),'exact successor package inventory')
    raw=git('show',parent+':'+OLD);need(sha(raw)==OLD_SHA,'exact historical generator')
    text=raw.decode()
    text=once(text,'DEPTHS=(128,256)','DEPTHS=(512,)')
    text=once(text,'--max-count=256','--max-count=512')
    text=once(text,'baseline outside bounded 256-commit activation history','baseline outside bounded 512-commit activation history')
    text=once(text,'WORKFLOW="'+OLD_WORKFLOW+'"','WORKFLOW="'+WORKFLOW+'"')
    text=once(text,'MESSAGE="Verify actual native Duo TXT outer-inner-outer transition [duo-transition]"','MESSAGE="'+MESSAGE+'"')
    text=once(text,'ARTIFACT="d09-duo-transition-${{ github.run_id }}"','ARTIFACT="d09-duo-transition-bounded512-${{ github.run_id }}"')
    text=once(text,'"ci/start-ab","ci/receipt","ci/duo-transition-workflow-draft")','"ci/start-ab","ci/receipt","ci/duo-transition-workflow-draft","'+DIR+'")')
    # Pin newly added regular workflow mode and previous generator tree in the shallow outer. No native changes.
    text=once(text,'*tree_pins])','*tree_pins,\n        \'          test "$(git ls-tree HEAD -- \'+WORKFLOW+\' | cut -d\\\' \\\' -f1)" = 100644\',\n        \'          test "$(git rev-parse HEAD:'+OLD_DIR+')" = "'+OLD_TREE+'"\'])')
    text=once(text,'def git(*args):\n    return subprocess.check_output(["git",*args])','def git(*args):\n    return subprocess.check_output(["git","--no-replace-objects",*args])')
    m=types.ModuleType('exact_transition_512');exec(compile(text,OLD,'exec'),m.__dict__)
    return m
def build(parent,out):return old_module(parent).build(parent,out)
def verify(parent,head):
    import tempfile
    need(re.fullmatch(r'[a-f0-9]{40}',head) and git('show','-s','--format=%P',head).decode().strip()==parent and git('show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact activation identity')
    need(git('diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+WORKFLOW and git('ls-tree',head,'--',WORKFLOW).decode().startswith('100644 blob '),'exact activation scope')
    with tempfile.TemporaryDirectory() as d:
        path=build(parent,Path(d));need(path.read_bytes()==git('show',head+':'+WORKFLOW),'exact activation bytes')
def main():
    p=argparse.ArgumentParser();p.add_argument('--parent',required=True);p.add_argument('--out',type=Path);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.parent,a.verify_head);print('DUO_TRANSITION_512_SCOPE_ONLY_OK')
    else:need(a.out is not None,'output required');build(a.parent,a.out)
if __name__=='__main__':main()
