"""Dormant A02 exact original complete-hint native workflow depth1024 successor."""
import argparse,hashlib,re,subprocess as sp,types
from pathlib import Path
AUDIT='81cf3d26cd708898fbe521bc5e60dcec58544446';AUDIT_TREE='fa0e83355be8474b7c004e1770884b43c349e972'
OLD='ci/a02-native-workflow-draft';OLD_GEN=OLD+'/generate.py';OLD_SHA='76f6cbfb0e1b6824329e88c57fd566e615da39d12a4801f2fee5fd92eb584d09';OLD_TREE='e66fb84f4e3de349d1f0071e069e89c5a7952993'
OWN='ci/a02-depth1024-workflow-draft';FILES=('README.md','generate.py','test_generate.py')
NEW='.github/workflows/duo-a02-first-hint-phone-native.yml';MESSAGE='Verify actual A02 ordinary phone first paper hint lifecycle [duo-a02-first-hint-phone-native]';DEPTH=1024

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def git(*a):return sp.check_output(['git','--no-replace-objects',*a],timeout=60)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def entry(ref,path):return git('ls-tree',ref,'--',path).decode().strip()
def raw(ref,path):return git('show',ref+':'+path)
def once(s,a,b):need(s.count(a)==1,'exact old A02 workflow anchor '+a[:85]);return s.replace(a,b)
def old_module(parent):
    need(git('rev-parse','--is-shallow-repository').strip()==b'false','complete generator ancestry')
    need(git('rev-parse',AUDIT+'^{tree}').decode().strip()==AUDIT_TREE,'exact audit tree');git('merge-base','--is-ancestor',AUDIT,parent)
    need(entry(parent,OLD)==entry(AUDIT,OLD)=='040000 tree '+OLD_TREE+'\t'+OLD,'exact original A02 generator folder')
    code=raw(parent,OLD_GEN);need(sha(code)==OLD_SHA==sha(raw(AUDIT,OLD_GEN)) and Path(OLD_GEN).read_bytes()==code,'exact original committed generator')
    need(code.count(b'for n in (128,256)')==1,'exact bounded depth anchor')
    m=types.ModuleType('exact_a02_depth1024');m.__file__=str(Path(OLD_GEN).resolve());exec(compile(code.replace(b'for n in (128,256)',b'for n in (1024,)'),OLD_GEN,'exec'),m.__dict__)
    need(m.NEW==NEW and m.MESSAGE==MESSAGE and m.EXPECTED_PIN_COUNT==35,'original trigger and pin scope')
    return m

def render(parent):
    need(re.fullmatch('[0-9a-f]{40}',parent) and git('rev-parse',parent+'^{commit}').decode().strip()==parent,'exact parent')
    need(not entry(parent,NEW) and not git('log','--full-history','--format=%H',parent,'--',NEW),'one-time path never previously consumed, including deletion')
    m=old_module(parent);original,pins,values=m.render(parent);t=original
    rows=git('ls-tree','-r',parent,'--',OWN).decode().splitlines();need({x.split('\t',1)[1] for x in rows}=={OWN+'/'+n for n in FILES} and all(x.startswith('100644 blob ') for x in rows),'exact new support inventory/mode')
    own={OWN+'/'+n:sha(raw(parent,OWN+'/'+n)) for n in FILES};need(raw(parent,OWN+'/generate.py')==Path(__file__).read_bytes(),'exact committed successor');need(not set(pins)&set(own),'new pins distinct');pins={**pins,**own};need(len(pins)==38,'exact new transitive input count')
    tree=entry(parent,OWN);need(tree.startswith('040000 tree '),'exact new folder tree')
    n=int(git('rev-list','--count',AUDIT+'..'+parent));need(max([n,*values.values()])+2+8<=DEPTH,'bounded audit history');ci=git('rev-parse',parent+':ci').decode().strip()
    anchor='          # BEGIN PINNED BASELINE ANCESTRY\n';checks=[f'git merge-base --is-ancestor {AUDIT} HEAD',f'test "$(git rev-list --count {AUDIT}..HEAD)" = "{n+1}"',f'test "$(git rev-parse {AUDIT}^{{tree}})" = {AUDIT_TREE}',f'test "$(git rev-parse HEAD:ci)" = "{ci}"',f'test -z "$(git log --full-history --format=%H "$base" -- {NEW})"',f'test "$(git show -s --format=%B HEAD)" = \'{MESSAGE}\''];t=once(t,anchor,anchor+''.join('          '+x+'\n' for x in checks))
    a="          cat > ../inputs <<'INPUTS'\n";b='          INPUTS\n';need(t.count(a)==t.count(b)==1,'exact old byte pin block');i=t.index(a);j=t.index(b,i);lines=[x.strip() for x in t[i+len(a):j].splitlines()];need({x.split('  ',1)[1] for x in lines}==set(pins)-set(own),'old pin inventory');lines.extend(f'{h}  {p}' for p,h in own.items());t=t[:i]+a+''.join('          '+x+'\n' for x in sorted(lines,key=lambda x:x.split('  ',1)[1]))+t[j:]
    a="          cat > ../a02-trees <<'A02_TREES'\n";b='          A02_TREES\n';need(t.count(a)==t.count(b)==1,'exact old tree pin block');i=t.index(a);j=t.index(b,i);trees=[x.strip() for x in t[i+len(a):j].splitlines()]+[tree];need(len(trees)==len({x.split('\t',1)[1] for x in trees}),'duplicate tree pin');t=t[:i]+a+''.join('          '+x+'\n' for x in sorted(trees,key=lambda x:x.split('\t',1)[1]))+t[j:]
    line=next(x for x in t.splitlines() if 'git ls-tree HEAD -- ' in x and '| cmp - ../a02-trees' in x);t=once(t,line,line.replace(' | cmp',' '+OWN+' | cmp'))
    oldline=next(x for x in t.splitlines() if 'test -z "$(find ' in x and ' -type l -print)"' in x);t=once(t,oldline,oldline.replace(' -type l -print)',' '+' '.join(sorted(own))+' -type l -print)'))
    marker='\n          export DEVELOPER_DIR=';need(t.count(marker)==original.count(marker)==1 and t.split(marker,1)[1]==original.split(marker,1)[1],'exact toolchain/native/receipt tail unchanged')
    need(t.count('--depth=1024')==1 and '--depth=256' not in t and 'workflow_dispatch' not in t and t.count('actions/upload-artifact@')==1,'single original native scope')
    return t,pins,{**values,AUDIT:n}

def verify(parent,head):
    t,_,_=render(parent);need(re.fullmatch('[0-9a-f]{40}',head) and git('show','-s','--format=%P',head).decode().strip()==parent,'direct child');need(git('show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE and git('diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+NEW,'one exact trigger/path');need(entry(head,NEW).startswith('100644 blob ') and raw(head,NEW)==t.encode(),'exact workflow bytes/mode')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--parent',required=True);p.add_argument('--out',type=Path);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:
        need(a.out is None,'one mode');verify(a.parent,a.verify_head);print('A02_DEPTH1024_WORKFLOW_SCOPE_ONLY_OK')
    else:
        need(a.out is not None,'outside output');t,pins,values=render(a.parent);out=a.out.resolve();repo=Path(git('rev-parse','--show-toplevel').decode().strip()).resolve();need(out!=repo and repo not in out.parents,'outside checkout');dest=out/NEW;dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('x') as f:f.write(t)
        print('A02 DEPTH1024',len(pins),max(values.values())+1,sha(t.encode()),MESSAGE)
