#!/usr/bin/env python3
"""Exact F05 blocked restore reload source-only replay; no output app or execution."""
import hashlib,json,re,sys
from pathlib import Path
R=json.loads(Path(__file__).with_name("recipe.json").read_bytes())
def need(v,m):
    if not v: raise ValueError(m)
def blob(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def change(s,edits,reverse=False):
    for a,b in reversed(edits) if reverse else edits:
        if reverse: a,b=b,a
        need(a and s.count(a)==1,"exact anchor")
        s=s.replace(a,b,1)
    return s
def pairs(es):
    return [(e["before"],e["after"]) if isinstance(e,dict) else tuple(e) for e in es]
def review(root):
    raw={}
    for p,h in R["pins"].items():
        f=root/p
        need(f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(root),"unsafe pin "+p)
        raw[p]=f.read_bytes().decode("utf-8","strict")
        need(blob(raw[p])==h,"pin "+p)
    path=R["path"]; s=raw[path]; history=[]
    def stage(es,post):
        nonlocal s
        es=pairs(es)
        out=change(s,es)
        need(blob(out)==post and change(out,es,True)==s,"stage/inverse "+post)
        history.extend(es);s=out
    m=json.loads(raw[R["manifest"]])
    for op in m["plans"][path]["ops"]:
        es=json.loads(raw[op["recipe"]])
        for k in op["ptr"]:es=es[k]
        if "slice" in op:es=es[slice(*op["slice"])]
        stage(es,op["sha"])
    for p in R["follow"]:
        f=next(f for f in json.loads(raw[p])["files"] if f["path"]==path)
        need(blob(s)==f["input_sha"],"follow input")
        stage(f["edits"],f["output_sha"])
    scope=json.loads(raw[R["scopeManifest"]])
    need(blob(s)==scope["before_scope"][path],"scope input")
    side=raw[R["scope"]].split("diff --git a/"+path+" b/"+path)
    need(len(side)==2,"scope boundary")
    es=[]
    for h in re.split(r"^@@[^\n]*\n",side[1],flags=re.M)[1:]:
        es.append(("".join(l[1:]+"\n" for l in h.split("\n") if l[:1] in (" ","-")),
                   "".join(l[1:]+"\n" for l in h.split("\n") if l[:1] in (" ","+"))))
    need(len(es)==scope["scope_hunks"][path],"scope hunk count")
    stage(es,scope["after_scope"][path])
    need(blob(s)==R["input"],"current source")
    for needle,count in R["controls"]:
        need(count>0 and s.count(needle)==count,"control "+needle)
    original=s
    stage([(R["before"],R["after"])],R["output"])
    need(change(s,[(R["before"],R["after"])],True)==original,"only one delta")
    need(change(s,history,True)==raw[path],"complete inverse")
    # Abstract control flow only: refresh defaults 0, an explicit prior is restored
    # exactly (or sets -1). Never infer real UI, snapshot or source verification.
    def model(ever,selection,prior,found):
        keep=ever and selection==-1
        if ever and prior:
            return 4 if found else -1
        return -1 if keep else 0
    cases=[((False,0,False,False),0),((True,0,False,False),0),
           ((True,2,True,True),4),((True,2,True,False),-1),
           ((True,-1,False,False),-1),((True,-1,False,True),-1),
           ((True,3,True,True),4),((False,-1,False,False),0)]
    need(all(model(*args)==want for args,want in cases),"abstract control flow")
    print(f"{len(raw)} exact public pins, {len(history)} edits forward/whole inverse; 8 abstract control cases; no Swift/native/activation")
if __name__=="__main__":review(Path(sys.argv[1]).resolve())
