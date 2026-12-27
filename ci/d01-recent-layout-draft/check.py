"""Exact latest36 overlay and Foundation-only extraction; no native or product edit."""
import argparse,hashlib,importlib.util,json,os,re,subprocess as sp,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
DIR='ci/d01-recent-layout-draft'
PRIOR='ci/combined36-purge-filelist-draft/run.py'
PATCH='d01-visible-fallback-after36.patch'
MANIFEST_SHA='c76ff77c5faae974acc669eccc954f73c4d0c025381076fb552790a37b945b24'
TEMPLATE_SHA='b76460ce8b07333abba4a25512b7217209134305d1649e48c5ce22ca1639f66d'
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def mapsha(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':')).encode())
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120)
def reviewed(root,ref,path,h):
    p=root/path;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1,'regular reviewed input '+path)
    b=p.read_bytes();need(sha(b)==sha(git(root,'show',ref+':'+path))==h,'reviewed source drift '+path);return b
def manifest(root,ref):
    data=reviewed(root,ref,DIR+'/manifest.json',MANIFEST_SHA)
    obj=json.loads(data)
    need(obj['version']=='D01-VISIBLE-FALLBACK-36-1' and len(obj['previousMap'])==len(obj['newMap'])==36 and set(obj['previousMap'])==set(obj['newMap']),'exact same36 source scope')
    need(mapsha(obj['previousMap'])==obj['previousMapSHA'] and mapsha(obj['newMap'])==obj['newMapSHA'] and {n for n in obj['previousMap'] if obj['previousMap'][n]!=obj['newMap'][n]}=={obj['product']},'exact one-path overlap only')
    return obj
def extract(library,store,m):
    def region(text,a,b):
        need(text.count(a)==1 and text.count(b)==1,'exact actual source extraction boundary');return text[text.index(a):text.index(b)]
    layout_start=library.index('        let multiRecent =')
    need(library.count('        let multiRecent =')==1,'one actual width branch')
    snippets=dict(history=region(store,'    func recentBooks(_ history: [String]) -> [Book] {','    var display: [Book] {'),visible=region(library,'    private var recentBooks: [Book] {','    private func zoneButton('),layout=library[layout_start:library.index('        return HStack(spacing: 0) {',layout_start)])
    need({k:sha(v.encode()) for k,v in snippets.items()}==m['snippets'],'actual source snippet drift')
    return snippets
def _load(root,ref):
    root=Path(root).resolve();need(re.fullmatch('[0-9a-f]{40}',ref) is not None,'exact source ref')
    m=manifest(root,ref);git(root,'merge-base','--is-ancestor',m['anchor'],ref)
    need(git(root,'rev-parse',m['anchor']+'^{tree}').decode().strip()==m['tree'],'exact D01 anchor tree')
    reviewed(root,ref,PRIOR,m['priorRunnerSHA'])
    spec=importlib.util.spec_from_file_location('d01_exact_prior36',root/PRIOR);prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    runner,c,third,oldPrior,old,follow,manifest0,map36,g,first,filelist=prior.load(root,ref)
    initial,final=follow.reconstruct(root,ref,fixture_bytes=False)
    need(map36==m['previousMap'] and {n:sha(b) for n,b in final.items()}==map36,'exact prior36 reconstruction')
    n=m['product'];pre=final[n]
    patch=reviewed(root,ref,DIR+'/'+PATCH,m['patchSHA'])
    with tempfile.TemporaryDirectory(prefix='d01-ordered-layout-') as td:
        t=Path(td);s=t/n;s.parent.mkdir();s.write_bytes(pre);s.chmod(0o644)
        q=t/'patch';q.write_bytes(patch)
        scope={x.split(b'\t',2)[2].decode() for x in git(t,'apply','--numstat','-z',str(q)).split(b'\0') if x}
        need(scope=={n},'only LibraryView patch')
        git(t,'apply','--check','--whitespace=error',str(q));git(t,'apply','--whitespace=error',str(q));post=s.read_bytes()
        need(post==pre.replace(b'collection.racks.count > 4 && recentBooks.count >= 3',b'collection.racks.count > 4 && visibleBooks.count >= 3',1) and pre.count(b'collection.racks.count > 4 && recentBooks.count >= 3')==1,'one exact render predicate only')
        git(t,'apply','--reverse','--check',str(q));git(t,'apply','--reverse',str(q));need(s.read_bytes()==pre,'exact prior36 reverse')
    final[n]=post
    need({n:sha(b) for n,b in final.items()}==m['newMap'],'exact new map; 35 other postimages unchanged')
    store=final['DuoReader/CollectionStore.swift'];need(sha(store)==m['storeSHA'],'actual history source preserved')
    snippets=extract(post.decode(),store.decode(),m)
    template=reviewed(root,ref,DIR+'/Fixture.swift.in',TEMPLATE_SHA).decode()
    for key,value in snippets.items():
        marker='@@'+key.upper()+'@@';need(template.count(marker)==1,'exact extraction marker');template=template.replace(marker,value.rstrip('\n'))
    need('@'+'@' not in template,'unused extraction marker')
    return m,initial,final,template.encode()
def load(root,ref):
    root=Path(root).resolve();old=Path.cwd()
    try:
        os.chdir(root)
        return _load(root,ref)
    finally:os.chdir(old)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=Path.cwd());p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);a=p.parse_args()
    m,initial,final,source=load(a.repo,a.ref)
    if a.out:
        out=a.out.resolve();root=a.repo.resolve();need(root!=out and root not in out.parents,'fixture outside checkout')
        with out.open('xb') as f:f.write(source)
    print('D01_VISIBLE_FALLBACK_SOURCE_ONLY_OK',m['newMapSHA'],sha(source),flush=True)
if __name__=='__main__':main()
