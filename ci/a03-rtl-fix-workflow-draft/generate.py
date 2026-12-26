"""One exact A03 phone RTL corrected-source activation derived from actual failed run."""
import argparse,hashlib,re,subprocess as sp,sys
from pathlib import Path
BASE='3d093c8e209da4e3058379ac5f5c7ed16027f483'
BASE_TREE='4e11bdb64820af0f1f7658fb20864fb2f3c6f614'
OLD_PARENT='8c52defc9fe7e5939d9ed5e7c628b8ac9f1e47c4'
FREEZE='d68114cb1a26fbdeba28fbeccd47204cc9435784'
FREEZE_TREE='d208c80a902949fd868b1b7de282040f3aa16a0c'
OLD='.github/workflows/duo-a03-geometry-phone-decoder-preflight.yml'
OLD_SHA='fc533a66357c12d4331881d127e98021fc42c2022dbe30580c290e6f2b561f95'
NEW='.github/workflows/duo-a03-geometry-phone-rtl-logical-offset.yml'
MESSAGE='Verify actual A03 unscaled RTL phone logical offset correction [duo-a03-phone-rtl-logical-offset]'
OLD_MESSAGE='Verify actual A03 unscaled RTL phone geometry with precompiled HEVC decoder [duo-a03-phone-decoder-preflight]'
DIR='ci/a03-rtl-logical-offset-draft';LOCAL='ci/a03-rtl-fix-workflow-draft'
PINS={OLD:OLD_SHA,DIR+'/README.md':'7a82d00d7949d1eeefe178d2e32c8ea4a34e761242e3fb2921fc6af6c17ac4f9',DIR+'/RTLToolOffsetChecks.swift':'9597af4b7b6a4673ec94e4c3f99f46f273f76530072b42d8962ebdb427a28884',DIR+'/a03-rtl-logical-offset.patch':'54541e0fc8543b8a031f0845a4670dfa4888b3d7607b4e8940703d688c92c5f2',DIR+'/test_candidate.py':'3d2d71b4e9e4db113df3fd7a98a03baf6d1da9e08fed894dc079d27911f0aa5d',LOCAL+'/runner.py':'fa077edfb8535b94177d2daac5e882ba32e0a4f7a3073679cf38d052d488b34d',LOCAL+'/test_runner.py':'3ccfd3e1841013fa6d1270cb1ca766fef4e9ea22ad3fe91cce73bf1dc3459c7a'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(repo,ref,path):
    row=git(repo,'ls-tree','-z',ref,'--',path)
    need(re.fullmatch(rb'100644 blob [a-f0-9]{40}\t'+re.escape(path.encode())+rb'\0',row) is not None,'unsafe or missing exact path '+path)
    return git(repo,'show',ref+':'+path)
def once(s,a,b):
    need(s.count(a)==1,'historical template anchor drift '+a[:60]);return s.replace(a,b)
def render(repo,parent):
    need(re.fullmatch(r'[0-9a-f]{40}',parent) is not None,'exact full parent required')
    for ref,tree in ((BASE,BASE_TREE),(FREEZE,FREEZE_TREE)):
        need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'historical tree drift')
        git(repo,'merge-base','--is-ancestor',ref,parent)
    need(git(repo,'show','-s','--format=%P',BASE).decode().strip()==OLD_PARENT,'wrong historical direct parent')
    need(not git(repo,'ls-tree',parent,'--',NEW),'activation already exists')
    raw=blob(repo,BASE,OLD);need(sha(raw)==OLD_SHA,'historical actual workflow drift');text=raw.decode()
    for path,h in PINS.items():need(sha(blob(repo,parent,path))==h,'new exact input drift '+path)
    tree=git(repo,'ls-tree','-r',FREEZE,'--',DIR);need(tree==git(repo,'ls-tree','-r',parent,'--',DIR),'RTL candidate tree drift')
    for section in ('INPUTS','PREFLIGHT_INPUTS'):
        rows=re.search(r"<<'"+section+r"'\n(.*?)\n          "+section,text,re.S);need(rows is not None,'missing old input pins')
        for row in rows[1].splitlines():
            h,path=row.strip().split('  ',1);need(sha(blob(repo,parent,path))==h,'old pinned source drift '+path)
    for section in ('TREE_PINS','PREFLIGHT_TREE'):
        rows=re.search(r"<<'"+section+r"'\n(.*?)\n          "+section,text,re.S);need(rows is not None,'missing old tree pins')
        for row in rows[1].splitlines():
            row=row.strip();path=row.split('\t')[1];need(git(repo,'ls-tree',parent,'--',path).decode().strip()==row,'old exact tree drift '+path)
    ancestors=re.search(r'for ancestor in (.*?)\; do',text)[1].split()+[BASE,FREEZE]
    for ref in ancestors:
        git(repo,'merge-base','--is-ancestor',ref,parent)
        need(int(git(repo,'rev-list','--count',ref+'..'+parent))<=246,'history too distant for exact 256 checkout')
    text=text.replace(OLD_PARENT,parent).replace(OLD,NEW).replace(OLD_MESSAGE,MESSAGE)
    text=once(text,'A03 actual RTL phone geometry with exact precompiled HEVC decoder','A03 actual RTL phone geometry logical offset correction')
    text=once(text,'name: a03-geo-phone-preflight-','name: a03-geo-phone-rtl-logical-offset-')
    text=once(text,'; do\n            git cat-file -e "$ancestor^{commit}"',f' {BASE} {FREEZE}; do\n            git cat-file -e "$ancestor^{{commit}}"')
    anchor='          shasum -a 256 -c ../preflight-inputs\n'
    pinlines=['          cat > ../rtl-fix-inputs <<\'RTL_FIX_INPUTS\'']+['          '+h+'  '+p for p,h in sorted(PINS.items())]+['          RTL_FIX_INPUTS','          shasum -a 256 -c ../rtl-fix-inputs',f'          test "$(git rev-parse {BASE}^{{tree}})" = {BASE_TREE}',f'          test "$(git rev-parse {FREEZE}^{{tree}})" = {FREEZE_TREE}',f'          git ls-tree -r HEAD -- {DIR} | cmp - <(git ls-tree -r {FREEZE} -- {DIR})',f'          test -z "$(find {DIR} {LOCAL} -type l -print)"']
    text=once(text,anchor,anchor+'\n'.join(pinlines)+'\n')
    marker="          printf 'A03_REGRESSIONS OK\\n' >&3\n"
    text=once(text,marker,f'          python3 -I -B {DIR}/test_candidate.py . 3>&-\n          python3 -I -B {LOCAL}/test_runner.py . -q 3>&-\n'+marker)
    text=once(text,'ci/a03-decoder-preflight-draft/preflight.py run-disposable',LOCAL+'/runner.py run-disposable')
    need(text.count(LOCAL+'/runner.py run-disposable')==1 and text.count('ci/a03-geometry-receipt-draft/seal.sh phone')==1,'wrong native receipt route')
    return text
def verify(repo,parent,head):
    need(re.fullmatch(r'[0-9a-f]{40}',head) is not None,'exact head required')
    expected=render(repo,parent).encode()
    need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent,'wrong direct parent')
    need(git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'wrong exact trigger')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW,'wrong exact activation scope')
    need(blob(repo,head,NEW)==expected,'wrong activation bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('A03_RTL_FIX_WORKFLOW_SCOPE_ONLY_OK')
    else:sys.stdout.write(render(a.repo,a.parent))
