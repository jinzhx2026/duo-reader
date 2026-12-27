"""Dormant E02 exact cited quote candidate on previously compiled actual36."""
import argparse,hashlib,importlib.util,json,os,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
DIR='ci/e02-original-quote-draft'
PRIOR='ci/combined36-purge-filelist-draft/run.py'
MANIFEST_SHA='f697455309095826e0abdbf5f3d5c5870df6eca86dc9d2a913fdc35e7d38baba'
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120)
def exact(root,ref,n,h):
    p=root/n
    row=git(root,'ls-tree','-z',ref,'--',n)
    need(re.fullmatch(rb'100644 blob [a-f0-9]{40}\t'+re.escape(n.encode())+rb'\0',row) is not None,'exact regular tracked source '+n)
    need(p.resolve()==p and p.is_file() and stat.S_ISREG(p.lstat().st_mode) and p.stat().st_nlink==1,'regular worktree source '+n)
    b=p.read_bytes();need(sha(b)==sha(git(root,'show',ref+':'+n))==h,'reviewed source drift '+n);return b
def load(root,ref):
    root=Path(root).resolve();previous=Path.cwd()
    try:
        os.chdir(root)
        return _load(root,ref)
    finally:os.chdir(previous)
def _load(root,ref):
    need(re.fullmatch('[0-9a-f]{40}',ref) is not None and git(root,'rev-parse',ref).decode().strip()==ref,'exact ref')
    m=json.loads(exact(root,ref,DIR+'/manifest.json',MANIFEST_SHA));need(m['version']=='E02-CURATED-EXACT-ORIGINAL-QUOTE-1','exact case')
    git(root,'merge-base','--is-ancestor',m['anchor'],ref)
    need(git(root,'rev-parse',m['anchor']+'^{tree}').decode().strip()==m['anchorTree'],'actual prior36 anchor')
    n=m['product'];need(n=='DuoReader/KnowledgeMap.swift','exact candidate path')
    need(len(m['oldMap'])==36 and len(m['newMap'])==37 and n not in m['oldMap'] and m['newMap']=={**m['oldMap'],n:m['post']},'exact independent37')
    need(mapsha(m['oldMap'])==m['oldMapSHA'] and mapsha(m['newMap'])==m['newMapSHA'],'exact candidate maps')
    exact(root,ref,PRIOR,m['priorRunnerSHA'])
    spec=importlib.util.spec_from_file_location('prior_actual36_e02',root/PRIOR);prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    _,_,_,_,_,follow,_,prior_map,g,_,_=prior.load(root,ref)
    initial,final=follow.reconstruct(root,ref,fixture_bytes=False)
    need(prior_map==m['oldMap'] and len(initial)==len(final)==36 and {p:sha(v) for p,v in final.items()}==prior_map,'exact reconstructed actual36')
    before=g.blob(root,ref,n)
    need(sha(before)==m['pre'] and sha(g.regular(root/n)) in (m['pre'],m['post']),'exact actual new path preimage')
    patch=exact(root,ref,DIR+'/exact-quote.patch',m['patchSHA'])
    with tempfile.TemporaryDirectory(prefix='e02-exact-quote-') as folder:
        tree=Path(folder).resolve();path=tree/n;path.parent.mkdir();path.write_bytes(before);path.chmod(0o644)
        pf=tree/'patch.diff';pf.write_bytes(patch)
        names={a.split(b'\t',2)[2].decode() for a in git(tree,'apply','--numstat','-z',str(pf)).split(b'\0') if a}
        need(names=={n},'one product path')
        git(tree,'apply','--check','--whitespace=error',str(pf));git(tree,'apply','--whitespace=error',str(pf));after=g.regular(path)
        need(sha(after)==m['post'] and stat.S_IMODE(path.lstat().st_mode) in (0o600,0o644),'exact postimage')
        git(tree,'apply','--reverse','--check',str(pf));git(tree,'apply','--reverse',str(pf));need(g.regular(path)==before,'exact reversal')
        need({str(f.relative_to(tree)) for f in tree.rglob('*') if f.is_file() or f.is_symlink()}=={n,'patch.diff'},'exact patch scope')
    initial[n]=m['pre'];final[n]=after
    need(len(initial)==len(final)==37 and {p:sha(v) for p,v in final.items()}==m['newMap'],'all former36 unchanged')
    fixture=exact(root,ref,DIR+'/OriginalQuoteTests.swift',m['fixtureSHA'])
    for p,h in m['hostInputs'].items():
        actual=final[p] if p in final else exact(root,ref,p,h)
        need(sha(actual)==h,'exact actual pure host input '+p)
    return m,initial,final,fixture
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,default=Path.cwd());p.add_argument('--ref',required=True);a=p.parse_args()
    m,_,_,f=load(a.repo,a.ref)
    print('E02_CURATED_EXACT_ORIGINAL_QUOTE_SOURCE_ONLY_OK',m['newMapSHA'],sha(f),flush=True)
