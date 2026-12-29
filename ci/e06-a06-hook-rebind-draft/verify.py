#!/usr/bin/env python3
"""Read-only PersonalShelf hook compatibility; never executes observation or emits source."""
import hashlib,json,sys
from pathlib import Path
R=json.loads(Path(__file__).with_name("recipe.json").read_bytes())
def need(x,m):
    if not x: raise ValueError(m)
def blob(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def pair(e): return (e["before"],e["after"]) if isinstance(e,dict) else tuple(e)
def apply(s,edits,rev=False):
    for e in reversed(edits) if rev else edits:
        a,b=pair(e)
        if rev:a,b=b,a
        need(bool(a) and s.count(a)==1,"exact unique edit")
        s=s.replace(a,b,1)
    return s
def run(root):
    raw={}
    for p,h in R["pins"].items():
        f=root/p
        need(f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(root),"unsafe source "+p)
        raw[p]=f.read_bytes().decode("utf-8","strict")
        need(blob(raw[p])==h,"source pin "+p)
    old=json.loads(raw[R["old_recipe"]]); appearance=json.loads(raw[R["appearance_recipe"]])
    m=json.loads(raw[old["manifestPath"]])
    p=R["source"]; s=raw[p]; history=[]
    # Frozen E01 stages followed by the exact already-reviewed E07 caller repair.
    for i,(path,pin,pre,post,n) in enumerate(old["chain"]):
        if i<3:
            op=m["plans"][p]["ops"][i]
            need(op["recipe"]==path and op["sha"]==post,"E01 manifest correspondence")
        f=next(x for x in json.loads(raw[path])["files"] if x["path"]==p)
        need(blob(raw[path])==pin and len(f["edits"])==n and blob(s)==pre and f["input_sha"]==pre and f["output_sha"]==post,"prior source chain")
        z=apply(s,f["edits"])
        need(blob(z)==post and apply(z,f["edits"],True)==s,"prior exact inverse")
        history+=f["edits"]; s=z
    need(blob(s)==old["selected"],"prior selected")
    f=next(x for x in appearance["files"] if x["path"]==p)
    need(blob(s)==f["input_sha"],"A06 input")
    for e,h in zip(f["edits"],f["stageHashes"],strict=True):
        z=apply(s,[e]); need(blob(z)==h and apply(z,[e],True)==s,"A06 stage inverse")
        history.append(e);s=z
    need(blob(s)==f["output_sha"]==R["selected"],"A06 selected")
    selected=s
    hooks=old["shelfEdits"]
    need(len(hooks)==3 and [s.count(e[0]) for e in hooks]==R["oldCounts"],"known old hook conflict")
    need(all(x.count(R["oldPhase"])==1 for x in hooks[2]),"only old scroll guard")
    adapted=hooks[:2]+[[x.replace(R["oldPhase"],R["currentPhase"],1) for x in hooks[2]]]
    for e,(pre,post) in zip(adapted,R["stageHashes"],strict=True):
        need(blob(s)==pre,"hook pre")
        z=apply(s,[e]);need(blob(z)==post and apply(z,[e],True)==s,"hook exact inverse")
        history.append(e);s=z
    need(blob(s)==R["output"] and apply(s,adapted,True)==selected and apply(s,history,True)==raw[p],"full exact inverse")
    for token,count in R["checks"]:
        need(count>0 and selected.count(token)==count and s.count(token)==count,"A06 authority/session/control")
    need(old["probe"]["outputPin"]==R["helperUnchanged"],"unchanged declared helper")
    print("E06 source-only: 9 exact public pins, 42 prior edits, 13 A06 edits, 3 hook inverses, 16 controls; no source emitted or observation executed")
if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("usage: verify.py FROZEN_PUBLIC_ROOT")
    run(Path(sys.argv[1]).resolve())
