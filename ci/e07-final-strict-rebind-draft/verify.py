#!/usr/bin/env python3
"""Exact source-only E07 rebind. No application emission, build, runtime or model."""
import hashlib,json,sys
from pathlib import Path
R=json.loads((Path(__file__).resolve().parent/"recipe.json").read_bytes())
root=Path(sys.argv[1])
def need(x,m):
    if not x: raise ValueError(m)
def sha(s):
    b=s.encode("utf-8")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
src={}
for p,h in R["context_pins"].items():
    s=(root/p).read_bytes().decode("utf-8","strict")
    need(sha(s)==h,"pin "+p);src[p]=s
def apply(s,es,rev=False):
    for e in reversed(es) if rev else es:
        a,b=(e["before"],e["after"]) if isinstance(e,dict) else e
        if rev:a,b=b,a
        if not a:
            need(not s,"new source not empty")
            s=b
        else:
            need(s.count(a)==1,"anchor "+a[:80])
            s=s.replace(a,b,1)
    return s
def patch_edits(patch,path):
    lines=patch.split("\n"); active=False; edits=[]; i=0
    while i<len(lines):
        line=lines[i]
        if line.startswith("diff --git "): active=line.endswith(" b/"+path)
        elif line.startswith("--- a/") and not patch.startswith("diff --git "): active=line=="--- a/"+path
        if active and line.startswith("@@ "):
            a,b=[],[];i+=1
            while i<len(lines) and lines[i][:1] in (" ","+","-") and not lines[i].startswith("--- a/"):
                x=lines[i]
                if x[0]!="+":a.append(x[1:])
                if x[0]!="-":b.append(x[1:])
                i+=1
            edits.append(dict(before="\n".join(a)+"\n" if a else "", after="\n".join(b)+"\n" if b else ""));continue
        i+=1
    return edits
m=json.loads(src[R["star_manifest"]])
def recompose(path):
    s=src[path]
    for op in m["plans"][path]["ops"]:
        ed=json.loads(src[op["recipe"]])
        for key in op["ptr"]:ed=ed[key]
        if "slice" in op:ed=ed[slice(*op["slice"])]
        need(not op.get("rebindText"),"unexpected shared Store rebind")
        nxt=apply(s,ed)
        need(sha(nxt)==op["sha"] and apply(nxt,ed,True)==s,"manifest stage "+path)
        s=nxt
    return s
out={"DuoReader/AtlasBookDirectory.swift":recompose("DuoReader/AtlasBookDirectory.swift")}
for f in R["files"]:
    p=f["path"]
    if p=="DuoReader/StarAtlas.swift":s=recompose(p)
    else:
        s=src.get(p,"")
        if p not in src:need(not (root/p).exists(),"unexpected active "+p)
    need(sha(s)==f["input_sha"],"input "+p)
    if p!="DuoReader/StarAtlas.swift":
        original=s; all_es=[]
        for name in R["prior_patches"]:
            es=patch_edits(src[name],p);nxt=apply(s,es)
            need(apply(nxt,es,True)==s,"prior inverse "+name);s=nxt;all_es.extend(es)
        need(sha(s)==R["prior_posts"][p] and apply(s,all_es,True)==original,"prior final "+p)
    nxt=apply(s,f["edits"])
    need(sha(nxt)==f["output_sha"] and apply(nxt,f["edits"],True)==s,"post "+p)
    out[p]=nxt
checks=mut=0
for p,values in R["controls"].items():
    for t in values:
        need(t in out[p],"missing "+t)
        need(t not in out[p].replace(t,""),"mutant did not remove "+t)
        checks+=1;mut+=1
for p,values in R["forbidden"].items():
    for t in values:
        need(t not in out[p],"forbidden "+t)
        need(t in out[p]+t,"mutant injection");checks+=1;mut+=1
print(f"{len(src)} raw context pins; four exact source posts and inverse, prior patch and strict manifest stages; {checks} source controls plus {mut} mutant refusals")
print("SOURCE ONLY; no model, network, Swift compile, native or UI proof.")
