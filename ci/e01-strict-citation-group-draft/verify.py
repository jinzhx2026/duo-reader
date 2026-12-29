#!/usr/bin/env python3
"""Read-only exact source replay; no app target/build or source writes."""
import hashlib, json, pathlib, sys
here = pathlib.Path(__file__).resolve().parent
r = json.loads((here / "recipe.json").read_bytes())
root = pathlib.Path(sys.argv[1])
def need(v, why):
    if not v: raise ValueError(why)
def blob(s):
    b = s.encode("utf-8", "strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def edits(s, es, reverse=False):
    for e in reversed(es) if reverse else es:
        a,b = (e["after"],e["before"]) if reverse else (e["before"],e["after"])
        need(a and s.count(a)==1,"anchor: "+a[:100])
        s=s.replace(a,b,1)
    return s
stock={}
for p,h in r["context_pins"].items():
    stock[p]=(root/p).read_bytes().decode("utf-8","strict")
    need(blob(stock[p])==h,"pin "+p)
post={}
for f in r["files"]:
    p=f["path"]; base=stock[p]
    need(blob(base)==f["input_sha"],"input "+p)
    post[p]=edits(base,f["edits"])
    need(blob(post[p])==f["output_sha"] and edits(post[p],f["edits"],True)==base,"replay "+p)
def file(r,p): return next(f for f in r["files"] if f["path"]==p)
p="DuoReader/AtlasBookDirectory.swift"; atlas=stock[p]
for recipe in r["atlas_predecessors"]:
    f=file(json.loads(stock[recipe]),p)
    atlas=edits(atlas,f["edits"])
need(blob(atlas)==r["atlas_sha"],"composed Atlas")
p="DuoReader/StarAtlas.swift"; star=stock[p]
prior,strict,direct=[json.loads(stock[k]) for k in r["star_predecessors"]]
star=edits(edits(star,prior["prior_star"]["edits"]), file(prior,p)["edits"])
a,b=file(strict,p)["edits"],file(direct,p)["edits"]
combined=edits(edits(star,a),b)
need(combined==edits(edits(star,b),a) and edits(edits(combined,b,True),a,True)==star and edits(edits(combined,a,True),b,True)==star and blob(combined)==r["star_sha"],"composed Star")
review=post["DuoReader/CitationReview.swift"]
need(review[:review.index("    // The paired path")]==stock["DuoReader/CitationReview.swift"].split("    // Reopen both sides")[0],"sample proposals/eligible unchanged")
scopes={"review":review.split("    // The paired path")[1],"browser":post["DuoReader/CitationBrowser.swift"],"atlas":atlas.split("    // Canonical bundle")[0],"star":combined,"decision":stock["DuoReader/CitationDecision.swift"]}
def violations(sc):
    return [(k,t) for k,terms in r["controls"].items() for t in terms if t not in sc[k]] + [(k,t) for k,terms in r["forbidden"].items() for t in terms if t in sc[k]]
need(not violations(scopes),"source controls"); n=0
for k,terms in r["controls"].items():
    for t in terms:
        m=dict(scopes);m[k]=m[k].replace(t,"")
        need((k,t) in violations(m),"removed source control");n+=1
for k,terms in r["forbidden"].items():
    for t in terms:
        m=dict(scopes);m[k]+="\n"+t
        need((k,t) in violations(m),"injected forbidden control");n+=1
print(f"{len(stock)} exact pins; two new forward/inverse files; strict/direct Star both-order; {n} source controls and {n} mutations refused")
print("SOURCE ONLY, no Swift build/UI/runtime")
