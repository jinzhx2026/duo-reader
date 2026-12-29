#!/usr/bin/env python3
"""Exact source-only replay; no writes, App, compiler or native."""
import hashlib,json,sys,pathlib,re
R=json.loads(pathlib.Path(__file__).with_name("recipe.json").read_text())
def need(ok,why):
    if not ok: raise ValueError(why)
def blob(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def apply(s,edits,reverse=False):
    for item in reversed(edits) if reverse else edits:
        a,b=(item["before"],item["after"]) if isinstance(item,dict) else item
        if reverse: a,b=b,a
        need(a and s.count(a)==1,"unique anchor "+a[:80])
        s=s.replace(a,b,1)
    return s
def hunks(p,patch):
    marker="diff --git a/"+p+" b/"+p+"\n"
    need(patch.count(marker)==1,"patch path "+p)
    t=patch.split(marker)[1].split("\ndiff --git ")[0]
    hs=list(re.finditer(r"^@@ .*? @@[^\n]*\n",t,re.M));need(hs,"hunks "+p)
    es=[]
    for i,h in enumerate(hs):
        b=t[h.end():hs[i+1].start() if i+1<len(hs) else len(t)].splitlines(True)
        es.append(["".join(x[1:] for x in b if x[0:1] in (" ","-")),"".join(x[1:] for x in b if x[0:1] in (" ","+"))])
    return es
root=pathlib.Path(sys.argv[1]);src={}
for p,h in R["context_pins"].items():
    src[p]=(root/p).read_bytes().decode("utf-8","strict")
    need(blob(src[p])==h,"pin "+p)
patch=src["ci/share-route-draft/route.patch"];prior={}
for p,h in R["prior_share_posts"].items():
    e=hunks(p,patch);post=apply(src[p],e)
    need(blob(post)==h and apply(post,e,True)==src[p],"prior "+p)
    prior[p]=post
p="DuoReader/PersonalShelf.swift"
plans=json.loads(src["ci/e01-final-available-dependency-draft/manifest.json"])["plans"][p]["ops"]
typed,alternate=src[p],prior[p]
for step in plans:
    e=json.loads(src[step["recipe"]])
    for k in step["ptr"]:e=e[k]
    typed=apply(typed,e);alternate=apply(alternate,e)
    need(blob(typed)==step["sha"],"typed prior "+step["recipe"])
e=next(x["edits"] for x in json.loads(src["ci/lamp-turn-ack-draft/recipe.json"])["files"] if x["path"]==p)
typed=apply(typed,e);alternate=apply(alternate,e);combined=apply(typed,hunks(p,patch))
need(blob(typed)==R["typed_personal_shelf_sha"] and combined==alternate and blob(combined)==R["typed_with_share_sha"] and apply(combined,hunks(p,patch),True)==typed,"typed picker exact compose")
for f in R["files"]:
    s=prior[f["path"]];need(blob(s)==f["input_sha"],"new preimage")
    post=apply(s,f["edits"])
    need(blob(post)==f["output_sha"] and apply(post,f["edits"],True)==s,"new post/inverse")
    for term in R["controls"]:need(term in post,"missing "+term)
    for term in R["forbidden"]:need(term not in post,"forbidden "+term)
    need(post.index("else { show(false); return }")<post.index("provider.loadFileRepresentation"),"reject before load")
print("10 context pins; four strict source replays, typed picker both-order, one new inverse; 10 positive, 3 forbidden, reject-before-load; SOURCE ONLY.")
