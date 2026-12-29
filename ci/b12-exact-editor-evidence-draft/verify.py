#!/usr/bin/env python3
"""Read-only exact B12 diagnostic source replay. No Swift/SDK/native execution."""
import hashlib,json,pathlib,sys
here=pathlib.Path(__file__).resolve().parent
r=json.loads((here/"recipe.json").read_bytes())
root=pathlib.Path(sys.argv[1])
def need(v,msg):
    if not v: raise ValueError(msg)
def blob(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def edit(s,es,rev=False):
    for e in reversed(es) if rev else es:
        a,b=(e["before"],e["after"]) if isinstance(e,dict) else e
        if rev: a,b=b,a
        need(a and s.count(a)==1,"anchor "+a[:90])
        s=s.replace(a,b,1)
    return s
stock={}
for p,h in r["context_pins"].items():
    stock[p]=(root/p).read_bytes().decode("utf-8","strict")
    need(blob(stock[p])==h,"pin "+p)
base={}
for p,plan in r["plans"].items():
    a=stock[p]
    for step in plan["ops"]:
        q=json.loads(stock[step["recipe"]])
        for k in step["ptr"]: q=q[k]
        b=edit(a,q)
        need(blob(b)==step["sha"] and edit(b,q,True)==a,"predecessor "+p)
        a=b
    base[plan["target"]]=a
post={}
for f in r["files"]:
    p=f["path"];a=base[p];b=edit(a,f["edits"])
    need(blob(a)==f["input_sha"] and blob(b)==f["output_sha"] and edit(b,f["edits"],True)==a,"new replay "+p)
    post[p]=b
reader="DuoReader/ReadingNote.swift";atlas="DuoReader/VerifiedAtlasNoteEditor.swift"
marker="#if targetEnvironment(simulator)\n// Read the existing UIKit selection"
need(base[reader].split(marker)[0]==post[reader].split(marker)[0],"sample/typed reader editor changed")
# Strip the exact added simulator modifier only; all Atlas editor logic same.
new_hook='                        #if targetEnvironment(simulator)\n                        .modifier(DraftEvidence(page: p.paragraph + 1, editorID: "verified-note-text"))\n                        #endif\n'
need(post[atlas].replace(new_hook,"",1)==base[atlas],"Atlas production editor changed")
sc={"observer":marker+post[reader].split(marker)[1],"reader":post[reader],"atlas":post[atlas],"sample":base["DuoReader/ReaderScreen.swift"],"host":base["DuoReader/PersonalShelf.swift"]}
def violations(x):
    return [(k,t) for k,terms in r["controls"].items() for t in terms if t not in x[k]]+[(k,t) for k,terms in r["forbidden"].items() for t in terms if t in x[k]]
need(not violations(sc),"source controls")
n=0
for k,terms in r["controls"].items():
    for t in terms:
        mu=dict(sc);mu[k]=mu[k].replace(t,"")
        need((k,t) in violations(mu),"removed predicate");n+=1
for k,terms in r["forbidden"].items():
    for t in terms:
        mu=dict(sc);mu[k]+="\n"+t
        need((k,t) in violations(mu),"injected forbidden");n+=1
print(f"{len(stock)} exact source/recipe pins, predecessor/reversible 2 diagnostic postimages, {n} source controls and {n} rejected mutations, two exact production editor equivalences")
print("No Swift compile, UIKit identifier propagation, actual selection/IME, fold, save or UI evidence.")
