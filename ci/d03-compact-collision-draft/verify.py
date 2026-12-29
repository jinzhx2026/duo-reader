"""Pinned D03 compact-label source verification only; no build or runtime."""
from pathlib import Path
import hashlib,json,sys
HERE=Path(__file__).resolve().parent
R=json.loads((HERE/'recipe.json').read_bytes())
def need(x,msg):
    if not x:raise ValueError(msg)
def blob(raw):
    if isinstance(raw,str):raw=raw.encode('utf-8')
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def apply(s,rows,reverse=False):
    for a,b in ([(b,a) for a,b in reversed(rows)] if reverse else rows):
        need(s.count(a)==1,'exact anchor '+a[:80]);s=s.replace(a,b,1)
    return s
def hunks(patch):
    rows=[];lines=patch.splitlines();i=0
    while i<len(lines):
        if not lines[i].startswith('@@ '):i+=1;continue
        i+=1;a=[];b=[]
        while i<len(lines) and lines[i][:1] in (' ','+','-'):
            l=lines[i];i+=1
            if l[0]!='+':a.append(l[1:])
            if l[0]!='-':b.append(l[1:])
        rows.append(['\n'.join(a),'\n'.join(b)])
    need(len(rows)==3,'exact old motion hunks')
    return rows
def main(root):
    src={}
    for n,h in R['pins'].items():
        p=root/n
        need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1,'regular pinned file '+n)
        raw=p.read_bytes();need(blob(raw)==h,'pinned blob '+n);src[n]=raw.decode('utf-8')
    old=src[R['path']];rows=R['replacements'];new=apply(old,rows)
    need(blob(new)==R['post'] and apply(new,rows,True)==old,'exact D03 change inverse')
    p=src['ci/d03-live-reduction-draft/live-reduction.patch']
    motion=hunks(p);m=apply(old,motion);both=apply(m,rows)
    need(blob(m)==R['motion']['post'] and blob(both)==R['motion']['composed'],'exact motion composition')
    need(apply(new,motion)==both and apply(both,motion,True)==new and apply(both,rows,True)==m and apply(m,motion,True)==old,'both directions of exact motion composition')
    for s in R['checks']:need(old.count(s)>0 and old.count(s)==new.count(s),'unchanged '+s)
    for s in R['positive']:need(s in new,'positive '+s)
    store=src['DuoReader/CollectionStore.swift'];catalog=src['DuoReader/LibraryCatalog.swift'];a,b=R['titles']
    need(a in store and b in store and a[:2]==b[:2] and a[-1]!=b[-1],'actual existing twin-source names')
    need('var code: String { ["A", "B", "C", "D"][rawValue] }' in catalog,'physical codes')
    need('return racks.indices.contains(i) ? racks[i].title : "空位"' in store,'actual current floor title')
    need('direction.code + " 架，" + rack.title' in old,'actual code/title mapping')
    print(json.dumps({'sourceOnly':True,'pre':R['pre'],'post':R['post'],'motion':R['motion'],'unchanged':len(R['checks']),'positive':len(R['positive']),'actualExistingTwinNames':True}))
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
