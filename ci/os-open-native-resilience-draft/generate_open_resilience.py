"""Dormant exact-parent Open-only exact cleanup and decoder preflight. No dispatch."""
import argparse,hashlib,subprocess as sp,sys,types
from pathlib import Path
ANCHOR='2328c449e210c8de31a6f86ebb4691db25a0a5af'
ANCHOR_TREE='f7be0e27e41a7dd601119c7005ae53597c662007'
PRIOR='57f582902fd2cf013a4f8a1d56a5b3ccb7a03a2b'
PRIOR_TREE='bd26193efb586cfc35d11da4c88f099e76539ed4'
PRIOR_WORKFLOW='.github/workflows/duo-os-open-txt-cold-cleanup-d09.yml'
PRIOR_SOURCE='ci/os-open-cleanup-draft'
PRIOR_GENERATOR=PRIOR_SOURCE+'/generate_open_cleanup_workflow.py'
PRIOR_SHA='03defdab2117f440da09180f5506cf7e26c5cd334251599c95a5ed31e0871180'
BASE='ci/share-persistence-workflow-draft/generate_persistence_workflow.py'
BASE_SHA='5de57ce873db9a36f4238097b2a1616b9dde3c2d762345a0527926fccebd925f'
V2='ci/exact-uuid-cleanup-v2-draft'
DRAFT='ci/os-open-native-resilience-draft'
DECODER='ci/cancel-decoder-preflight-draft'
DRAFT_FILES=('README.md','generate_open_resilience.py','open_resilience.py','run_open.sh','test_generate_open_resilience.py','test_open_resilience.py')
REVIEWED={BASE:BASE_SHA,V2+'/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',V2+'/test_cleanup.py':'dfa98e84fa2615e09200f219c7198a19efa68feeffef3c972fb17cc049e9a754',DECODER+'/decoder.py':'26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710',DECODER+'/test_decoder.py':'fc134f4d622bc4ef718a01ba04f0b1974571cb3cffc50c1119b301ab3b6d843d',DRAFT+'/open_resilience.py':'88ad36e267ce0987af6c8eb554dd679804b681a3cc65567b3f75281c5cd338ce',DRAFT+'/run_open.sh':'88556e01693aa1abf2992cfd3df2a988c47dbf8d93899fbedc851911499a9365',DRAFT+'/test_open_resilience.py':'3e1e23f7acdc1e4f3bea5d9a0a430e841af85433aa2a87643764e594615e2c91',PRIOR_GENERATOR:PRIOR_SHA}
FIXED={BASE:'100644 blob 217cb6c7f0e7d5123c7e9e8f2c954b80e5cdd851',V2:'040000 tree 67b034a3231ea4f2edc1624070e59b7a8237d6b4',DECODER:'040000 tree a4302cd1996e3a2383f3882c2b88c0d7544a8ac9',PRIOR_SOURCE:'040000 tree b6601910b9da7b377a3e2f8d08351ff18a986c32'}
TITLE='D09 actual TXT OS Open With cold persistence with exact UUID cleanup and decoder preflight'
WORKFLOW='.github/workflows/duo-os-open-txt-cold-cleanup-decoder-d09.yml'
MESSAGE='Verify actual OS Open With TXT cold persistence with exact UUID cleanup and decoder preflight [duo-os-open-txt-cold-cleanup-decoder]'
ARTIFACT='d09-open-txt-cold-cleanup-decoder-${{ github.run_id }}'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*args):return sp.check_output(['git','-C',str(repo),*args],timeout=60)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def pinned(repo):
    data=git(repo,'show',ANCHOR+':'+BASE);need(digest(data)==BASE_SHA,'reviewed persistence generator drift')
    p=types.ModuleType('pinned_persistence');exec(compile(data,BASE,'exec'),p.__dict__);return p

def render(repo,parent):
    p=pinned(repo);base,depth=p.validate_parent(repo,parent,'open')
    for ref,expected in ((ANCHOR,ANCHOR_TREE),(PRIOR,PRIOR_TREE)):
        need(git(repo,'show','-s','--format=%T',ref).decode().strip()==expected,'historic tree drift')
        git(repo,'merge-base','--is-ancestor',ref,parent)
        need(int(git(repo,'rev-list','--count',ref+'..'+parent))+2+base.DEPTH_RESERVE<=depth,'bounded Open ancestry')
    need(digest(git(repo,'show',PRIOR+':'+PRIOR_GENERATOR))==PRIOR_SHA,'historic exact Open cleanup draft drift')
    need(not base.entry(repo,parent,PRIOR_WORKFLOW),'prior Open cleanup workflow already exists; do not duplicate')
    need(not base.entry(repo,parent,WORKFLOW),'one-time Open resilience already exists')
    for path,meta in FIXED.items():
        need(base.entry(repo,ANCHOR,path)==meta+'\t'+path and base.entry(repo,parent,path)==meta+'\t'+path,'fixed cleanup support drift '+path)
    extra=dict(FIXED)
    draft_tree=base.entry(repo,parent,DRAFT)
    need(draft_tree.startswith('040000 tree '),'missing exact Open candidate folder')
    rows=git(repo,'ls-tree',parent+':'+DRAFT).decode().splitlines()
    need(len(rows)==len(DRAFT_FILES) and all(row.startswith('100644 blob ') for row in rows) and sorted(row.split('\t')[1] for row in rows)==list(DRAFT_FILES),'unexpected Open candidate inventory or mode')
    extra[DRAFT]=draft_tree.split('\t')[0]
    for path,sha in REVIEWED.items():
        need(digest(git(repo,'show',parent+':'+path))==sha,'reviewed byte drift '+path)
    title,path,message=p.ROUTES['open'];t=p.render(repo,parent,'open');replace=base.replace_once
    t=replace(t,'name: '+title,'name: '+TITLE);t=t.replace(path,WORKFLOW);t=replace(t,message,MESSAGE)
    t=replace(t,'name: d09-open-txt-cold-${{ github.run_id }}','name: '+ARTIFACT)
    ancestors=base.ancestors(True)+(p.ANCHOR,)
    t=replace(t,'for ancestor in '+' '.join(ancestors)+'; do','for ancestor in '+' '.join(ancestors+(ANCHOR,PRIOR))+'; do')
    t=replace(t,"          cat > ../trees <<'TREE_PINS'",f'          test "$(git rev-parse {ANCHOR}^{{tree}})" = "{ANCHOR_TREE}"\n          test "$(git rev-parse {PRIOR}^{{tree}})" = "{PRIOR_TREE}"\n          cat > ../trees <<\'TREE_PINS\'')
    old_trees=dict(base.tree_pins(True),**p.EXTRA_TREES);all_trees=dict(old_trees,**extra)
    support=base.support_paths(True)+tuple(p.EXTRA_TREES);new_support=support+tuple(extra)
    need(set(all_trees)==set(base.PRODUCT+new_support),'support scope mismatch')
    t=replace(t,'\n'.join('          '+meta+'\t'+name for name,meta in sorted(old_trees.items())), '\n'.join('          '+meta+'\t'+name for name,meta in sorted(all_trees.items())))
    t=replace(t,'git ls-tree HEAD -- '+' '.join(base.PRODUCT+support)+' | LC_ALL=C sort -k4,4 | cmp - ../trees','git ls-tree HEAD -- '+' '.join(base.PRODUCT+new_support)+' | LC_ALL=C sort -k4,4 | cmp - ../trees')
    t=replace(t,'\n'.join('          '+x for x in p.pins(repo,parent,support)),'\n'.join('          '+x for x in p.pins(repo,parent,new_support)))
    t=replace(t,"          printf 'PERSISTENCE_REGRESSIONS OK\\n' >&3",'\n'.join([
        '          test -z "$(find '+V2+' '+DECODER+' '+DRAFT+' -type l -print)"',
        '          python3 -I -B -m unittest discover -s '+V2+' -q 3>&-',
        '          python3 -I -B -m unittest discover -s '+DECODER+' -q 3>&-',
        '          python3 -I -B -m unittest discover -s '+DRAFT+' -p test_open_resilience.py -q 3>&-',
        '          python3 -I -B '+DRAFT+'/open_resilience.py emit-run | bash -n',
        "          printf 'OPEN_RESILIENCE_REGRESSIONS OK\\n' >&3"]))
    # Actual isolated prepared source must match exact decoder before toolchain.
    anchor='            python3 -I -B ci/share-persistence-draft/persistence.py prepare open 3>&-'
    t=replace(t,anchor,anchor+"\n            echo '8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5  ci/phone_decode.swift' | shasum -a 256 -c -")
    t=replace(t,'bash ci/share-persistence-draft/run_persistence.sh open','bash '+DRAFT+'/run_open.sh')
    # Existing native binder and original-ledger checks remain exactly, plus
    # independently replay the new strict cleanup and precompiled decoder facts.
    t=replace(t,'          p.need(not any(x.startswith("PERSIST_RECEIPT_BINDING ")', '          sys.path.insert(0,"'+DRAFT+'")\n          import open_resilience as sr\n          capture=sr.bound(logs,p.d09.read_json(proof/"phone.json"),p.d09.evidence_file(proof/"toolchain.txt",1024))\n          p.need(not any(x.startswith("PERSIST_RECEIPT_BINDING ")')
    t=replace(t,'observer=expected_observer,originals=gate["originals"])','observer=expected_observer,originals=gate["originals"],capture=capture)')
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
    if args.verify_head:verify(args.repo,args.parent,args.verify_head);print('OPEN_RESILIENCE_SCOPE_ONLY_OK')
    else:sys.stdout.write(render(args.repo,args.parent))
