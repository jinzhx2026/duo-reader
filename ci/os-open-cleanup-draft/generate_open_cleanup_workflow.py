"""Dormant exact-parent Open-only cleanup workflow. stdout only, no dispatch."""
import argparse,hashlib,subprocess as sp,sys,types
from pathlib import Path
ANCHOR='4f61b74c1a2007704b92fcc0c60e0e29fc97619a'
BASE='ci/share-persistence-workflow-draft/generate_persistence_workflow.py'
BASE_SHA='5de57ce873db9a36f4238097b2a1616b9dde3c2d762345a0527926fccebd925f'
V2='ci/exact-uuid-cleanup-v2-draft'
DRAFT='ci/os-open-cleanup-draft'
REVIEWED={BASE:BASE_SHA,V2+'/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',V2+'/test_cleanup.py':'dfa98e84fa2615e09200f219c7198a19efa68feeffef3c972fb17cc049e9a754',DRAFT+'/open_cleanup.py':'5565c2cbfaf8c02e3a464d493ec1d3dd94ace96e538d3e0915ca1b6a178896f7',DRAFT+'/run_open.sh':'f16aed464b7084173f18bd559586034511d93b9032f1ae270646546fe0d94981',DRAFT+'/test_open_cleanup.py':'532309092899c29008ad3c34afb3e255471eb37573eefdff3b8d3fc18abe7a5d'}
FIXED={BASE:'100644 blob 217cb6c7f0e7d5123c7e9e8f2c954b80e5cdd851',V2:'040000 tree 67b034a3231ea4f2edc1624070e59b7a8237d6b4'}
TITLE='D09 actual TXT OS Open With and second cold persistence with exact UUID cleanup'
WORKFLOW='.github/workflows/duo-os-open-txt-cold-cleanup-d09.yml'
MESSAGE='Verify actual OS Open With TXT and second cold persistence with exact UUID cleanup [duo-os-open-txt-cold-cleanup]'
ARTIFACT='d09-open-txt-cold-cleanup-${{ github.run_id }}'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*args):return sp.check_output(['git','-C',str(repo),*args],timeout=60)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def pinned(repo):
    data=git(repo,'show',ANCHOR+':'+BASE);need(digest(data)==BASE_SHA,'reviewed persistence generator drift')
    p=types.ModuleType('pinned_persistence');exec(compile(data,BASE,'exec'),p.__dict__);return p

def render(repo,parent):
    p=pinned(repo);base,depth=p.validate_parent(repo,parent,'open')
    git(repo,'merge-base','--is-ancestor',ANCHOR,parent)
    need(int(git(repo,'rev-list','--count',ANCHOR+'..'+parent))+2+base.DEPTH_RESERVE<=depth,'cleanup ancestry depth')
    need(not base.entry(repo,parent,WORKFLOW),'one-time Open cleanup already exists')
    for path,meta in FIXED.items():
        need(base.entry(repo,ANCHOR,path)==meta+'\t'+path and base.entry(repo,parent,path)==meta+'\t'+path,'fixed cleanup support drift '+path)
    extra=dict(FIXED)
    for path,sha in REVIEWED.items():
        need(digest(git(repo,'show',parent+':'+path))==sha,'reviewed byte drift '+path)
        if path.startswith(DRAFT+'/'):
            row=base.entry(repo,parent,path);need(row.startswith('100644 blob '),'invalid Open support mode')
            extra[path]=row.split('\t')[0]
    title,path,message=p.ROUTES['open'];t=p.render(repo,parent,'open');replace=base.replace_once
    t=replace(t,'name: '+title,'name: '+TITLE);t=t.replace(path,WORKFLOW);t=replace(t,message,MESSAGE)
    t=replace(t,'name: d09-open-txt-cold-${{ github.run_id }}','name: '+ARTIFACT)
    ancestors=base.ancestors(True)+(p.ANCHOR,)
    t=replace(t,'for ancestor in '+' '.join(ancestors)+'; do','for ancestor in '+' '.join(ancestors+(ANCHOR,))+'; do')
    old_trees=dict(base.tree_pins(True),**p.EXTRA_TREES);all_trees=dict(old_trees,**extra)
    support=base.support_paths(True)+tuple(p.EXTRA_TREES);new_support=support+tuple(extra)
    need(set(all_trees)==set(base.PRODUCT+new_support),'support scope mismatch')
    t=replace(t,'\n'.join('          '+meta+'\t'+name for name,meta in sorted(old_trees.items())), '\n'.join('          '+meta+'\t'+name for name,meta in sorted(all_trees.items())))
    t=replace(t,'git ls-tree HEAD -- '+' '.join(base.PRODUCT+support)+' | LC_ALL=C sort -k4,4 | cmp - ../trees','git ls-tree HEAD -- '+' '.join(base.PRODUCT+new_support)+' | LC_ALL=C sort -k4,4 | cmp - ../trees')
    t=replace(t,'\n'.join('          '+x for x in p.pins(repo,parent,support)),'\n'.join('          '+x for x in p.pins(repo,parent,new_support)))
    t=replace(t,"          printf 'PERSISTENCE_REGRESSIONS OK\\n' >&3",'\n'.join([
        '          test -z "$(find '+V2+' -type l -print)"',
        '          python3 -I -B -m unittest discover -s '+V2+' -q 3>&-',
        '          python3 -I -B -m unittest discover -s '+DRAFT+' -p test_open_cleanup.py -q 3>&-',
        '          python3 -I -B '+DRAFT+'/open_cleanup.py emit-run | bash -n',
        "          printf 'OPEN_CLEANUP_REGRESSIONS OK\\n' >&3"]))
    t=replace(t,'bash ci/share-persistence-draft/run_persistence.sh open','bash '+DRAFT+'/run_open.sh')
    # Retain exact prior original native binder and add private cleanup identity.
    t=replace(t,'          p.need(not any(x.startswith("PERSIST_RECEIPT_BINDING ")', '          sys.path.insert(0,"'+DRAFT+'")\n          import open_cleanup as oc\n          cleanup=oc.bound(logs,p.d09.read_json(proof/"phone.json"))\n          p.need(not any(x.startswith("PERSIST_RECEIPT_BINDING ")')
    t=replace(t,'observer=expected_observer,originals=gate["originals"])','observer=expected_observer,originals=gate["originals"],cleanup=cleanup)')
    need(t.count('actions/upload-artifact@')==1 and t.count('age/age --encrypt')==1 and 'duo-d09-root-273' in t and 'HOST_HELP_ADJUNCT' not in t and 'workflow_dispatch' not in t and 'run_persistence.sh open 3>&-' not in t,'scope invariant')
    return t

def verify(repo,parent,head):
    data=render(repo,parent).encode();base=pinned(repo).base_generator(repo);base.exact(head)
    need(git(repo,'show','-s','--format=%P',head).decode().strip()==parent,'wrong direct parent')
    need(git(repo,'show','-s','--format=%B',head).decode().rstrip('\n')==MESSAGE,'wrong trigger')
    need(git(repo,'diff','--no-renames','--name-status',parent,head,'--').decode().strip()=='A\t'+WORKFLOW,'wrong scope')
    need(base.entry(repo,head,WORKFLOW).startswith('100644 blob '),'wrong workflow mode')
    need(git(repo,'show',head+':'+WORKFLOW)==data,'wrong generated bytes')
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--repo',required=True,type=Path);a.add_argument('--parent',required=True);a.add_argument('--verify-head');args=a.parse_args()
    if args.verify_head:verify(args.repo,args.parent,args.verify_head);print('OPEN_CLEANUP_SCOPE_ONLY_OK')
    else:sys.stdout.write(render(args.repo,args.parent))
