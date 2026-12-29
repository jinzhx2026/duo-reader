#!/usr/bin/env python3
"""Read-only source composition: consume an explicit original scan once."""
import hashlib,json,re,sys
from pathlib import Path
R=json.loads(Path(__file__).with_name("recipe.json").read_bytes())
def need(v,m):
    if not v:raise ValueError(m)
def blob(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def pairs(es):
    return [(e["before"],e["after"]) if isinstance(e,dict) else tuple(e) for e in es]
def edit(s,es,reverse=False):
    for a,b in reversed(es) if reverse else es:
        if reverse:a,b=b,a
        need(bool(a) and s.count(a)==1,"unique anchor "+a[:90])
        s=s.replace(a,b,1)
    return s
def verify(root):
    raw={}
    for p,h in R["pins"].items():
        f=root/p
        need(f.is_file() and not f.is_symlink() and f.resolve().is_relative_to(root),"unsafe "+p)
        raw[p]=f.read_bytes().decode("utf-8","strict")
        need(blob(raw[p])==h,"pin "+p)
    path=R["path"];original=raw[path];s=original;history=[]
    def stage(es,want):
        nonlocal s
        es=pairs(es);out=edit(s,es)
        need(blob(out)==want and edit(out,es,True)==s,"stage/inverse")
        history.extend(es);s=out
    p=R["prior"];h=R["priorStages"]
    for recipe,want in zip(p[:2],h[:2],strict=True):
        stage(json.loads(raw[recipe])["replacements"],want)
    marker="diff --git a/"+path+" b/"+path
    need(raw[p[2]].count(marker)==1,"existing admission hunk boundary")
    side=raw[p[2]].split(marker,1)[1].split("\ndiff --git ",1)[0]
    es=[("".join(l[1:]+"\n" for l in h.split("\n") if l[:1] in (" ","-")),
         "".join(l[1:]+"\n" for l in h.split("\n") if l[:1] in (" ","+")))
        for h in re.split(r"^@@[^\n]*\n",side,flags=re.M)[1:]]
    stage(es,h[2])
    for recipe,want in zip(p[3:],h[3:],strict=True):
        f=next(x for x in json.loads(raw[recipe])["files"] if x["path"]==path)
        need(blob(s)==f["input_sha"],"existing candidate preimage")
        stage(f["edits"],want)
    need(blob(s)==R["input"],"current source")
    current=s
    for e in R["edits"]:
        need(blob(s)==e["input"],"delta preimage")
        stage([e],e["output"])
    need(blob(s)==R["output"] and edit(s,pairs(R["edits"]),True)==current and edit(s,history,True)==original,"whole inverse")
    context="private struct PassageContext: View"
    need(s[s.index(context):]==current[current.index(context):],"existing context exact")
    normal="result = try await store.searchPassages(term)"
    need(s.count(normal)==current.count(normal)==1,"existing normal worker call")
    need(s.index("startedOriginal == request")<s.index("let term = String(decoding: request.phraseUTF8"),"same-id guard before resets/debounce")
    need(s.count("!request.complete || completed != request")==3,"original retirement publication gates")
    need(s.index("startedOriginal = request")<s.index("waiting = true"),"consume before worker")
    need("completed == request, !waiting, warning == nil" in s,"no waiting completion")
    # Abstract lifecycle classification only, not SwiftUI execution.
    def remount(complete,basis,started,done):
        if complete and basis and started:return "preserve" if done else "interrupt"
        return "run" if not complete or basis else "invalidated"
    cases=[((True,True,False,False),"run"),((True,True,True,True),"preserve"),((True,True,True,False),"interrupt"),
           ((True,False,False,False),"invalidated"),((True,False,True,False),"invalidated"),
           ((False,False,True,True),"run")]
    need(all(remount(*arg)==want for arg,want in cases),"abstract classifications")
    print(f"{len(raw)} pinned public inputs; 5 prior stages, {len(R['edits'])} exact new inverse stages; 6 abstract classifications; no Swift/native")
if __name__=="__main__":verify(Path(sys.argv[1]).resolve())
