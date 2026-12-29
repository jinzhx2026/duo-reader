"""Exact typed R1 passive source preparation. No build, activation or runtime."""
import argparse,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
R=json.loads((HERE/'recipe.json').read_bytes())
def need(x,msg):
    if not x:raise ValueError(msg)
def blob(raw):
    if isinstance(raw,str):raw=raw.encode('utf-8')
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def pinned(root,n,h):
    p=root/n
    need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1,'regular pinned file '+n)
    raw=p.read_bytes();need(blob(raw)==h,'exact source blob '+n);return raw.decode('utf-8')
def apply(s,rows,rev=False):
    for a,b in ([(b,a) for a,b in reversed(rows)] if rev else rows):
        need(a and s.count(a)==1,'exact anchor '+a[:90]);s=s.replace(a,b,1)
    return s
def source(root):
    m=json.loads(pinned(root,R['manifestPath'],R['manifest']))
    e=json.loads(pinned(root,R['e07Path'],R['e07']))
    lib=R['source'];old=pinned(root,lib,R['stock']);s=old
    ops=m['plans'][lib]['ops'];need(len(ops)==3 and len(R['chain'])==4,'exact typed chain')
    for op,row in zip(ops,R['chain']):
        n,h,before,after,count=row
        need(op['recipe']==n and m['pins'][n]==h and blob(s)==before and op['sha']==after,'exact selected recipe')
        d=json.loads(pinned(root,n,h))
        for k in op['ptr']:d=d[k]
        rows=[[x['before'],x['after']] for x in d];need(len(rows)==count,'exact edit count')
        new=apply(s,rows);need(blob(new)==after and apply(new,rows,True)==s,'exact selected inverse');s=new
    n,h,before,after,count=R['chain'][-1]
    need(e['recipes']['repair']==n and e['pins'][n]==h and e['baselinePostHashes'][lib]==before and e['postHashes'][lib]==after and blob(s)==before,'exact E07 typed repair')
    f=next(x for x in json.loads(pinned(root,n,h))['files'] if x['path']==lib)
    rows=[[x['before'],x['after']] for x in f['edits']];need(len(rows)==count,'exact typed repair edit count')
    selected=apply(s,rows)
    need(blob(selected)==R['selected']==after and apply(selected,rows,True)==s,'exact typed repair inverse')
    a=selected.index('struct VolumeText: View {');b=selected.index('private struct JacketThumbnail',a)
    body=selected[a:b];new=apply(body,R['shelfEdits'])
    shelf=selected[:a]+new+selected[b:]
    need(blob(shelf)==R['shelfPost'] and apply(new,R['shelfEdits'],True)==body,'exact live typed view inverse; outside unchanged')
    oldprep=pinned(root,R['oldPrepare']['path'],R['oldPrepare']['pin'])
    need(all(x in oldprep and x not in body for x in ('paperToolRegion','showReadingSettings','settingsAnchor','appearance.dim','annotation != nil')),'old R1 hook incompatible with actual typed scope')
    pr=R['probe'];oldprobe=pinned(root,pr['input'],pr['inputPin'])
    rebound=apply(oldprobe,pr['edits'])
    a0,b0=pr['rename'];probe=rebound.replace(a0,b0)
    need(probe.replace(b0,a0)==rebound and apply(rebound,pr['edits'],True)==oldprobe,'exact old probe inverse')
    need(blob(probe)==pr['outputPin'] and probe==pinned(HERE,pr['output'],pr['outputPin']),'exact selected probe file')
    vr=R['validator'];oldvalidator=pinned(root,vr['input'],vr['inputPin'])
    validator=apply(oldvalidator,vr['edits'])
    need(blob(validator)==vr['outputPin'] and validator==pinned(HERE,vr['output'],vr['outputPin']) and apply(validator,vr['edits'],True)==oldvalidator,'exact shape-only validator')
    pinned(HERE,R['fixture']['path'],R['fixture']['pin'])
    for x in R['checks']['invariants']:
        need(body.count(x)>0 and new.count(x)==body.count(x)-(1 if x=='Text(paragraphs[i])' else 0),'unchanged typed anchor '+x)
    for x in R['checks']['pos']:need(x in new,'positive typed anchor '+x)
    for x in R['checks']['ppos']:need(x in probe,'positive observer anchor '+x)
    for x in R['checks']['bad']:need(x not in new and x not in probe,'forbidden scope '+x)
    need(not (root/pr['newSource']).exists() and not (root/pr['newSource']).is_symlink(),'probe absent from formal source')
    return {lib:shelf,pr['newSource']:probe}
def main(root,out):
    rows=source(root)
    if out:
        need(not out.exists() and not out.is_relative_to(root) and not root.is_relative_to(out) and out.parent.is_dir(),'fresh disjoint output')
        out.mkdir(mode=0o700)
        for n,s in rows.items():
            p=out/n;p.parent.mkdir(exist_ok=True);p.write_bytes(s.encode('utf-8'))
    print(json.dumps({'sourceOnly':True,'typedSelected':R['selected'],'paths':{n:blob(s) for n,s in rows.items()},'sourceRangeProof':False,'actualNative':False}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--out',type=Path);a=p.parse_args()
    main(a.root.resolve(),a.out.resolve() if a.out else None)
