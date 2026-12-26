"""Dormant one-time OS Open With TXT gross original span workflow, no dispatch."""
import argparse,hashlib,re,subprocess as sp,types
from pathlib import Path
OLD='ci/os-open-native-resilience-draft';OLD_GEN=OLD+'/generate_open_resilience.py';OLD_SHA='c207326ff0a0ce63cad72d1dbacc991d121287e809de8062ea4ad0d023961f43';OLD_FREEZE='7d1fa7d6e941f94b96b3d48afc6b6696b7855932';OLD_TREE='3732012a8f00f36114c891ee0dc4e56ca253dea7';OLD_FOLDER_TREE='440ba4bc83b0e579e25ba1ee6562d18fa568c045'
SPAN='ci/os-open-original-span-draft';FOLDER='ci/os-open-span-workflow-draft';FREEZE='60809a1d722c8ac40fde4351e8fe1af5db111162';TREE='4567d0affdafec0701dbf2c38fd0c3587386112a'
PINS={'README.md':'10cc9168589b0579811fa51a1dda29179c73bed2c967a44b71dada1fbb164a77','run_open_span.sh':'2564708c96e27785dbcb541a422cc3fd868e676305212ef051c05346fe5b2d31','span.py':'0d87445f57c47b62683a7750a4ebfe45d531b8130e358a6dc976a265a227812e','test_span.py':'edff4e96a449b56292796b09cdc33f9c32311a8216f03dce20f69b0c472f8033'}
WORKFLOW='.github/workflows/duo-os-open-txt-cold-original-span-d09.yml';MESSAGE='Verify actual OS Open With TXT cold persistence with strict original UI span [duo-os-open-txt-cold-original-span]';ARTIFACT='d09-open-txt-cold-original-span-${{ github.run_id }}';TITLE='D09 actual TXT OS Open With cold persistence and strict original UI span'
DEPTH=512

def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=60)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def entry(repo,ref,path):return git(repo,'ls-tree',ref,'--',path).decode().strip()
def raw(repo,ref,path):return git(repo,'show',ref+':'+path)
def once(text,a,b):need(text.count(a)==1,'exact old Open workflow anchor drift '+a[:90]);return text.replace(a,b)
def old_module(repo,parent):
    need(sha(raw(repo,parent,OLD_GEN))==OLD_SHA and sha(raw(repo,OLD_FREEZE,OLD_GEN))==OLD_SHA,'exact old Open generator drift');m=types.ModuleType('exact_old_open_span');exec(compile(raw(repo,parent,OLD_GEN),OLD_GEN,'exec'),m.__dict__);prior=m.pinned
    def pinned(rr):
        p=prior(rr);base=p.base_generator
        # Only bounded history extension on new in-memory module instance.
        def extended(r):
            g=base(r);need(g.DEPTHS==(128,256) and g.DEPTH_RESERVE==8,'reviewed ancestor depth drift');g.DEPTHS=(DEPTH,);return g
        p.base_generator=extended;return p
    m.pinned=pinned;return m

def folder(repo,parent,path,pins):
    rows=git(repo,'ls-tree','-r',parent,'--',path).decode().splitlines();need({x.split('\t',1)[1] for x in rows}=={path+'/'+n for n in pins} and all(x.startswith('100644 blob ') for x in rows),'exact candidate inventory/mode '+path)
    for name,want in pins.items():need(sha(raw(repo,parent,path+'/'+name))==want,'exact candidate source drift '+path+'/'+name)
    return rows

def render(repo,parent):
    repo=Path(repo).resolve();need(re.fullmatch('[0-9a-f]{40}',parent) and git(repo,'rev-parse',parent+'^{commit}').decode().strip()==parent and not entry(repo,parent,WORKFLOW),'exact unique ordinary new workflow parent');m=old_module(repo,parent);prior=m.pinned(repo);old_paths=(m.WORKFLOW,m.PRIOR_WORKFLOW,prior.ROUTES['open'][1],prior.base_generator(repo).ROUTES['open'][1]);need(not any(entry(repo,parent,path) for path in old_paths),'historical Open alias already activated');t=m.render(repo,parent)
    need(re.fullmatch('[0-9a-f]{40}',FREEZE),'exact actual span freeze');need(git(repo,'rev-parse',OLD_FREEZE+'^{tree}').decode().strip()==OLD_TREE and git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'actual frozen source trees');need(entry(repo,parent,OLD)==entry(repo,OLD_FREEZE,OLD)=='040000 tree '+OLD_FOLDER_TREE+'\t'+OLD and entry(repo,parent,SPAN)==entry(repo,FREEZE,SPAN),'exact frozen folder inventory')
    own={n:sha(raw(repo,parent,FOLDER+'/'+n)) for n in ('README.md','generate.py','test_wiring.py')};need(raw(repo,parent,FOLDER+'/generate.py')==Path(__file__).read_bytes(),'exact committed generator');folder(repo,parent,SPAN,PINS);folder(repo,parent,FOLDER,own)
    extra=[SPAN,FOLDER];new_trees=[entry(repo,parent,x) for x in extra];need(all(x.startswith('040000 tree ') for x in new_trees),'exact added folders')
    freeze_checks=[]
    for ref,tree in ((OLD_FREEZE,OLD_TREE),(FREEZE,TREE)):
        git(repo,'merge-base','--is-ancestor',ref,parent);n=int(git(repo,'rev-list','--count',ref+'..'+parent));need(n+2+8<=DEPTH,'bounded new source ancestry');freeze_checks.extend([f'git merge-base --is-ancestor {ref} HEAD',f'test "$(git rev-list --count {ref}..HEAD)" = "{n+1}"',f'test "$(git rev-parse {ref}^{{tree}})" = {tree}'])
    need(t.count(m.WORKFLOW)==3,'exact old path anchors');t=t.replace(m.WORKFLOW,WORKFLOW);t=once(t,m.MESSAGE,MESSAGE);t=once(t,'name: '+m.TITLE,'name: '+TITLE);t=once(t,'name: '+m.ARTIFACT,'name: '+ARTIFACT)
    a="          cat > ../trees <<'TREE_PINS'\n";b='          TREE_PINS\n';need(t.count(a)==t.count(b)==1,'exact old tree pins');i=t.index(a);j=t.index(b,i);rows=[x.strip() for x in t[i+len(a):j].splitlines()]+new_trees;need(len(rows)==len({x.split('\t',1)[1] for x in rows}),'duplicate tree pin');t=t[:i]+''.join('          '+x+'\n' for x in freeze_checks)+a+''.join('          '+x+'\n' for x in sorted(rows,key=lambda x:x.split('\t',1)[1]))+t[j:]
    old_line=next(x for x in t.splitlines() if 'git ls-tree HEAD -- ' in x and '| LC_ALL=C sort -k4,4 | cmp - ../trees' in x);t=once(t,old_line,old_line.replace(' | LC_ALL',' '+' '.join(extra)+' | LC_ALL'))
    a="          cat > ../inputs <<'INPUTS'\n";b='          INPUTS\n';need(t.count(a)==t.count(b)==1,'exact old input pins');i=t.index(a);j=t.index(b,i);lines=[x.strip() for x in t[i+len(a):j].splitlines()];lines.extend(f'{h}  {path}/{n}' for path,pins in ((SPAN,PINS),(FOLDER,own)) for n,h in pins.items());need(len(lines)==len({x.split('  ',1)[1] for x in lines}),'duplicate input pin');t=t[:i]+a+''.join('          '+x+'\n' for x in sorted(lines,key=lambda x:x.split('  ',1)[1]))+t[j:]
    old="          printf 'OPEN_RESILIENCE_REGRESSIONS OK\\n' >&3";t=once(t,old,old+'\n'+f'          test -z "$(find {SPAN} {FOLDER} -type l -print)"\n          python3 -I -B {SPAN}/test_span.py -q 3>&-\n          bash -n {SPAN}/run_open_span.sh\n'+"          printf 'OPEN_SPAN_REGRESSIONS OK\\n' >&3")
    t=once(t,'bash '+OLD+'/run_open.sh 3>&- || result=fail','bash '+SPAN+'/run_open_span.sh 3>&- || result=fail');a='          p.need(not any(x.startswith("PERSIST_RECEIPT_BINDING ")';t=once(t,a,f'          sys.path.insert(0,"{SPAN}")\n          import span as so\n          gross=so.bound(proof)\n'+a);t=once(t,'originals=gate["originals"],capture=capture)','originals=gate["originals"],capture=capture,grossSpan=gross)')
    need(t.count('actions/upload-artifact@')==1 and t.count('age/age --encrypt')==1 and 'workflow_dispatch' not in t and 'HOST_HELP_ADJUNCT' not in t and '--depth=512' in t and 'ci/d09_original_gate.py --case' not in t,'one strict actual Open/cipher route');return t

def verify(repo,parent,head):
    repo=Path(repo).resolve();data=render(repo,parent).encode();need(re.fullmatch('[0-9a-f]{40}',head) and git(repo,'show','-s','--format=%P',head).decode().strip()==parent and git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'exact child identity');need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+WORKFLOW and entry(repo,head,WORKFLOW).startswith('100644 blob ') and raw(repo,head,WORKFLOW)==data,'exact one path/mode/bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True);p.add_argument('--parent',required=True);p.add_argument('--verify-head');a=p.parse_args()
    if a.verify_head:verify(a.repo,a.parent,a.verify_head);print('OPEN ORIGINAL SPAN WORKFLOW SCOPE ONLY OK')
    else:print(render(a.repo,a.parent),end='')
