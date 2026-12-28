"""Dormant exact one-time OS Open span depth1024 successor; no dispatch."""
import argparse,hashlib,re,subprocess as sp,types
from pathlib import Path
AUDIT='e820d9648e14fcdc6cd0799c03b3daca6e1c0723';AUDIT_TREE='fba21739ba9c7da4d7961076cc00dd7c02429398'
OLD='ci/os-open-span-workflow-draft';OLD_GEN=OLD+'/generate.py';OLD_SHA='5a65b562b609e5bf948a0c4434ff611346c733a4ac2826a77a0b9f7c9d244a3d';OLD_TREE='1330f6c245be270b01a1177fabb7f579f7562c64'
FOLDER='ci/os-open-span-depth1024-draft';FILES=('README.md','generate.py','test_wiring.py')
WORKFLOW='.github/workflows/duo-os-open-txt-cold-original-span-d09.yml';MESSAGE='Verify actual OS Open With TXT cold persistence with strict original UI span [duo-os-open-txt-cold-original-span]';ARTIFACT='d09-open-txt-cold-original-span-${{ github.run_id }}';DEPTH=1024

def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def entry(repo,ref,path):return git(repo,'ls-tree',ref,'--',path).decode().strip()
def raw(repo,ref,path):return git(repo,'show',ref+':'+path)
def once(s,a,b):need(s.count(a)==1,'exact old workflow anchor '+a[:85]);return s.replace(a,b)
def old_module(repo,parent):
    need(git(repo,'rev-parse',AUDIT+'^{tree}').decode().strip()==AUDIT_TREE,'exact audit tree');git(repo,'merge-base','--is-ancestor',AUDIT,parent)
    need(entry(repo,parent,OLD)==entry(repo,AUDIT,OLD)=='040000 tree '+OLD_TREE+'\t'+OLD,'exact original span generator folder')
    code=raw(repo,parent,OLD_GEN);need(sha(code)==OLD_SHA==sha(raw(repo,AUDIT,OLD_GEN)) and (repo/OLD_GEN).read_bytes()==code,'exact original committed depth512 generator')
    need(code.count(b'DEPTH=512')==code.count(b"'--depth=512' in t")==1,'exact two bounded-depth anchors')
    code=code.replace(b'DEPTH=512',b'DEPTH=1024').replace(b"'--depth=512' in t",b"'--depth=1024' in t")
    m=types.ModuleType('reviewed_open_span_depth1024');m.__file__=str(repo/OLD_GEN);exec(compile(code,OLD_GEN,'exec'),m.__dict__)
    need(m.DEPTH==DEPTH and m.WORKFLOW==WORKFLOW and m.MESSAGE==MESSAGE and m.ARTIFACT==ARTIFACT,'one original trigger/receipt identity')
    return m

def render(repo,parent):
    repo=Path(repo).resolve();need(re.fullmatch('[0-9a-f]{40}',parent) and git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and not entry(repo,parent,WORKFLOW),'exact unique existing dormant path')
    need(git(repo,'rev-parse','--is-shallow-repository').strip()==b'false','complete source ancestry required')
    m=old_module(repo,parent);old=m.old_module(repo,parent);base=old.pinned(repo)
    aliases=(WORKFLOW,old.WORKFLOW,old.PRIOR_WORKFLOW,base.ROUTES['open'][1],base.base_generator(repo).ROUTES['open'][1])
    need(len(set(aliases))==5,'exact five one-time route identities')
    for path in aliases:need(not entry(repo,parent,path) and not git(repo,'log','--format=%H',parent,'--',path),'prior route path consumed or present')
    t=m.render(repo,parent);original=t
    rows=git(repo,'ls-tree','-r',parent,'--',FOLDER).decode().splitlines();need({x.split('\t',1)[1] for x in rows}=={FOLDER+'/'+n for n in FILES} and all(x.startswith('100644 blob ') for x in rows),'exact new support inventory/mode')
    own={n:sha(raw(repo,parent,FOLDER+'/'+n)) for n in FILES};need(raw(repo,parent,FOLDER+'/generate.py')==Path(__file__).read_bytes(),'exact committed new generator')
    tree=entry(repo,parent,FOLDER);need(tree.startswith('040000 tree '),'exact new folder tree')
    n=int(git(repo,'rev-list','--count',AUDIT+'..'+parent));need(n+2+8<=DEPTH,'bounded audit ancestry')
    formal=m.old_module(repo,parent).pinned(repo).base_generator(repo).FORMAL
    dist=int(git(repo,'rev-list','--count',formal+'..'+parent));need(dist+2+8<=DEPTH,'bounded formal ancestry')
    ci=git(repo,'rev-parse',parent+':ci').decode().strip()
    checks=[f'git merge-base --is-ancestor {AUDIT} HEAD',f'test "$(git rev-list --count {AUDIT}..HEAD)" = "{n+1}"',f'test "$(git rev-parse {AUDIT}^{{tree}})" = {AUDIT_TREE}',f'test "$(git rev-list --count {formal}..HEAD)" = "{dist+1}"',f'test "$(git rev-parse HEAD:ci)" = "{ci}"']
    a="          cat > ../trees <<'TREE_PINS'\n";b='          TREE_PINS\n';need(t.count(a)==t.count(b)==1,'one exact old tree pin block');i=t.index(a);j=t.index(b,i);trees=[x.strip() for x in t[i+len(a):j].splitlines()]+[tree];need(len(trees)==len({x.split('\t',1)[1] for x in trees}),'duplicate tree pin');t=t[:i]+''.join('          '+x+'\n' for x in checks)+a+''.join('          '+x+'\n' for x in sorted(trees,key=lambda x:x.split('\t',1)[1]))+t[j:]
    old_line=next(x for x in t.splitlines() if 'git ls-tree HEAD -- ' in x and '| LC_ALL=C sort -k4,4 | cmp - ../trees' in x);t=once(t,old_line,old_line.replace(' | LC_ALL',' '+FOLDER+' | LC_ALL'))
    a="          cat > ../inputs <<'INPUTS'\n";b='          INPUTS\n';need(t.count(a)==t.count(b)==1,'one exact old byte pin block');i=t.index(a);j=t.index(b,i);lines=[x.strip() for x in t[i+len(a):j].splitlines()];lines.extend(f'{own[n]}  {FOLDER}/{n}' for n in FILES);need(len(lines)==len({x.split('  ',1)[1] for x in lines}),'duplicate byte pin');t=t[:i]+a+''.join('          '+x+'\n' for x in sorted(lines,key=lambda x:x.split('  ',1)[1]))+t[j:]
    anchor="          printf 'OPEN_SPAN_REGRESSIONS OK\\n' >&3";t=once(t,anchor,anchor+'\n'+f'          test -z "$(find {FOLDER} -type l -print)"')
    marker='\n          export DEVELOPER_DIR=';need(t.count(marker)==original.count(marker)==1 and t.split(marker,1)[1]==original.split(marker,1)[1],'exact native/toolchain/receipt tail unchanged')
    need(t.count('--depth=1024')==1 and '--depth=512' not in t and 'workflow_dispatch' not in t and t.count('actions/upload-artifact@')==1 and t.count('age/age --encrypt')==1,'one original exact native/cipher scope')
    return t

def verify(repo,parent,head):
    repo=Path(repo).resolve();data=render(repo,parent).encode();need(re.fullmatch('[0-9a-f]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact direct child');need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+WORKFLOW and entry(repo,head,WORKFLOW).startswith('100644 blob ') and raw(repo,head,WORKFLOW)==data,'exact one path/mode/bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('OPEN ORIGINAL SPAN DEPTH1024 WORKFLOW SCOPE ONLY OK')
    else:print(render(a.repo,a.parent),end='')
