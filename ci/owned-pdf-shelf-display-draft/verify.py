#!/usr/bin/env python3
"""Read-only exact replay on precomposed source and stock context."""
import hashlib,json,sys
from pathlib import Path
R=json.loads((Path(__file__).resolve().parent/'recipe.json').read_bytes())
def need(ok,msg):
    if not ok: raise ValueError(msg)
def sha(s):
    b=s.encode('utf-8')
    return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def apply(s,es,rev=False):
    for e in reversed(es) if rev else es:
        a,b=e['before'],e['after']
        if rev:a,b=b,a
        need(bool(a) and s.count(a)==1,'anchor '+a[:70])
        s=s.replace(a,b,1)
    return s
def main(stock, composed):
    for path,h in R['context_pins'].items():
        s=(stock/path).read_bytes().decode('utf-8','strict')
        need(sha(s)==h,'stock pin '+path)
    outputs={}
    for f in R['files']:
        s=(composed/f['path']).read_bytes().decode('utf-8','strict')
        need(sha(s)==f['input_sha'],'input '+f['path'])
        t=apply(s,f['edits'])
        need(sha(t)==f['output_sha'] and apply(t,f['edits'],True)==s,'output/inverse '+f['path'])
        outputs[f['path']]=t
    scopes={}
    for k,(p,a,b) in R['scopes'].items():
        s=outputs[p];start=s.index(a);end=s.index(b,start+len(a))
        scopes[k]=s[start:end]
    for k,v in R['controls']:need(v in scopes[k],'control '+v)
    for k,v in R['forbidden']:need(v not in scopes[k],'forbidden '+v)
    print(f"{len(R['context_pins'])} context pins; 3 exact forward/inverse replays; 40 positive and 16 forbidden source controls; SOURCE ONLY")
if __name__=='__main__':
    need(len(sys.argv)==3,'verify.py FROZEN_STOCK EXACT_COMPOSED_PREIMAGES')
    main(Path(sys.argv[1]),Path(sys.argv[2]))
