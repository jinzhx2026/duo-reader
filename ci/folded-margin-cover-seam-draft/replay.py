"""Exact formal-only source transform and scalar replay; never writes App files."""
import difflib, hashlib, math, pathlib, struct, subprocess, sys
F='1cede001a6f0767e31b81f4980e47b206ff31c60'
PINS={
 'DuoReader/SpineProfile.swift':'7e884e0f757725c166f999285db7b83f1d188fc6bf06a9e077d8938c64fd9316',
 'DuoReader/BookPaper.swift':'924f5b12d1e985653d3e1a74f812a1d8187fb8cd00680eb129ca2146efa026e9',
 'DuoReader/ShelfView.swift':'1c8fb9ea5d63ea7a702bafbbd38866579618d8de9e4b6c0d3a384ff5717b9cb8',
 'DuoReader/ReadingRibbon.swift':'b39080f8b6ced2463b77260f9bb75b179b054a47a20da308628ec36512f76a1d',
 'DuoReader/ReaderLayout.swift':'bbbb19ece7feccdeda32f6e30ef46f73dc7691626114ea06693daf724d857e54',
 'DuoReader/SpreadReader.swift':'2397cc563f33b8fa48a1d7d77085fb752cdfe7237cd9bcc389f4ad6370f48ed0',
 'DuoReader/CurlMesh.swift':'d62b1c67427183b51fe4bc1083c6e673f3a52bf428d02960904a53e194e001f1',
}
OPS={
 'DuoReader/SpineProfile.swift':[
  (b'    let radius, stack, bow, remaining: CGFloat\n',
   b'    let radius, stack, bow, remaining: CGFloat\n    let paperStack: CGFloat\n'),
  (b'        stack = budget * (0.035 + 0.34 * thickness)\n',
   b'        stack = budget * (0.035 + 0.34 * thickness)\n        paperStack = budget * 0.34 * thickness\n')],
 'DuoReader/BookPaper.swift':[
  (b'                let alpha = Double(min(1, max(0, (section.stack - x) / 0.86)))\n',
   b'                let alpha = Double(min(1, max(0, (section.paperStack - x) / 0.86)))\n')],
}
def sha(b):return hashlib.sha256(b).hexdigest()
def once(raw,old,new):
    assert raw.count(old)==1
    return raw.replace(old,new,1)
def pinned(repo):
    raws={p:subprocess.check_output(['git','--no-replace-objects','-C',str(repo),'show',F+':'+p],timeout=60) for p in PINS}
    assert {p:sha(b) for p,b in raws.items()}==PINS
    return raws
def candidate(src):
    out=dict(src)
    for p,ops in OPS.items():
        for before,after in ops:out[p]=once(out[p],before,after)
        reverse=out[p]
        for before,after in reversed(ops):reverse=once(reverse,after,before)
        assert reverse==src[p]
    assert {p for p in src if out[p]!=src[p]}==set(OPS)
    assert b'stacked = spread &&' in src['DuoReader/ReaderLayout.swift']
    assert b'if layout.spread {\n                edge(width: 1.5 + depth * stock)\n            } else {\n                FoldedMargin(' in src['DuoReader/BookPaper.swift']
    assert b'ctx.stroke(rib(section.stack), with: .color(umber.opacity(0.29)), lineWidth: 0.55)' in out['DuoReader/BookPaper.swift']
    return out
def clamp(x):return min(1,max(0,x))
def scalar(w,d,f):
    d,f=clamp(d),clamp(f)
    budget=min(22,max(0,w)*.049)
    t=d*f
    radius=budget*(.06+f*.025+t*.78)
    stack=budget*(.035+.34*t)
    bow=radius*(.075+.095*t)
    remaining=budget*(.055+.40*(1-d))
    old=tuple(clamp((stack-(.45+i*.87))/.86) for i in range(10))
    new=tuple(clamp((budget*.34*t-(.45+i*.87))/.86) for i in range(10))
    return (radius,stack,bow,remaining),old,new
def numeric():
    eps=math.nextafter(0.0,1.0); top=math.nextafter(1.0,0.0)
    widths=(-10,0,eps,198,320,375,393,402,430,466,951,2000)
    folds=(-1,0,eps,1e-12,.01,.2,.5,.9,top,1,2)
    depths=(-2,-eps,-0.,0.,eps,1e-12,.001,.01,.025,.05,.1,.2,.5,.8,.99,top,1,2)
    checked=0
    for w in widths:
        for d in depths:
            prior=None
            for f in folds:
                dims,old,new=scalar(w,d,f)
                assert dims==scalar(max(0,w),clamp(d),clamp(f))[0]
                assert all(0<=x<=y<=1 for x,y in zip(new,old))
                if d<=0 or f<=0:assert not any(new)
                if prior:assert all(u<=v for u,v in zip(prior,new))
                prior=new
                checked+=1
        for f in folds:
            rs=[scalar(w,d,f)[2] for d in depths]
            assert all(all(x<=y for x,y in zip(a,b)) for a,b in zip(rs,rs[1:]))
    for w in (320,375,393,402,430,466,951):
        dims,old,new=scalar(w,0,1)
        assert dims[0]>0 and dims[1]>0 and old[0]>0 and not any(new)
    # The seam threshold is clamped: verify exact next-representable neighbors, with roundoff-safe ordering.
    for w in (320,393,466,951):
        for f in (.2,.5,1):
            budget=min(22,w*.049)
            q=.45/(budget*.34*f)
            depths2=(math.nextafter(q,0),q,math.nextafter(q,math.inf))
            vals=[scalar(w,d,f)[2][0] for d in depths2]
            assert vals==sorted(vals) and vals[0]<=4*math.ulp(.45)/.86
    for w in widths:
        for f in folds:
            for d in depths:
                rb,st,bow,rem=scalar(w,d,f)[0]
                if rb>0: assert st<=rb
    return checked
def main(repo,out):
    src=pinned(repo); new=candidate(src)
    diff=b''.join(line for p in OPS for line in difflib.diff_bytes(difflib.unified_diff,
              src[p].splitlines(keepends=True),new[p].splitlines(keepends=True),
              fromfile=('a/'+p).encode(),tofile=('b/'+p).encode(),lineterm=b'\n'))
    if out is not None:
        with out.open('xb') as file:file.write(diff)
    print('exact formal pins/reversible two-file expression transform; SHA',sha(diff))
    for p in OPS:print(p,sha(new[p]))
    print(numeric(),'fold × depth × width cases; partial, signed and ULP clamps PASS; no layout render')
if __name__=='__main__':
    main(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]) if len(sys.argv)==3 else None)
