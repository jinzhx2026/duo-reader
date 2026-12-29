#!/usr/bin/env python3
"""Replay frozen dormant shelf display source in memory; no writes/build/UI."""
import hashlib,json,pathlib,sys
R=json.loads(pathlib.Path(__file__).with_name("recipe.json").read_bytes())
root=pathlib.Path(sys.argv[1])
def require(ok,why):
    if not ok: raise ValueError(why)
def blob(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def apply(s,edits,reverse=False):
    for e in (reversed(edits) if reverse else edits):
        a,b=(e["after"],e["before"]) if reverse else (e["before"],e["after"])
        require(a and s.count(a)==1,"nonunique anchor "+a[:80])
        s=s.replace(a,b,1)
    return s
def replay(s,f):
    require(blob(s)==f["input_sha"],"input "+f["path"])
    p=apply(s,f["edits"])
    require(blob(p)==f["output_sha"],"output "+f["path"])
    require(apply(p,f["edits"],True)==s,"inverse "+f["path"])
    return p
stock={}
for p,h in R["context_pins"].items():
    s=(root/p).read_bytes().decode("utf-8","strict")
    require(blob(s)==h,p)
    stock[p]=s
lib="DuoReader/LibraryView.swift";vol="DuoReader/ShelfVolume.swift"
prior=stock[lib]
for stage in R["predecessors"]:
    recipe=json.loads(stock[stage["path"]])
    f=next(f for f in recipe["files"] if f["path"]==lib)
    prior=replay(prior,f)
    require(blob(prior)==stage["output_sha"],"predecessor")
before=dict(stock);before[lib]=prior
posts={}
for f in R["files"]:
    posts[f["path"]]=replay(before[f["path"]],f)
def scope(k):
    p,a,b=R["scopes"][k]; s=posts[p]
    i=s.index(a);j=s.index(b,i+len(a))
    return s[i:j]
def errors(k,s):
    return [(a,n) for a,n,c in R["controls"] if a==k and s.count(n)!=c]+[(a,n) for a,n in R["forbidden"] if a==k and n in s]
for k in R["scopes"]: require(not errors(k,scope(k)),"source "+k)
mutants=0
for k,n,c in R["controls"]:
    require((k,n) in errors(k,scope(k).replace(n,"/* safeguard removed */",1)),"mutant "+n);mutants+=1
for k,n in R["forbidden"]:
    require((k,n) in errors(k,scope(k)+"\n"+n),"mutant forbidden "+n);mutants+=1
def region(s,a,b):
    i=s.index(a);return s[i:s.index(b,i+len(a))]
old=region(prior,"    private func shelfLabel(_ book: Book) -> some View {","    private func locateBook")
new=region(posts[lib],"    private func sampleShelfLabel(_ book: Book) -> some View {","    private func locateBook")
require(old.replace("func shelfLabel","func sampleShelfLabel")==new,"sample label body")
old=region(stock[vol],"    static func updateRibbons(","    static func reshelve(").rstrip()
new=region(posts[vol],"    static func updateRibbons(","    static func updateShelfDisplay(").rstrip()
require(old==new,"ribbon raw-count contract unchanged")
print(len(stock),"exact context pins; 6 exact forward/inverse stages")
print(len(R["controls"])+len(R["forbidden"]),"source controls;",mutants,"mutants refused; 2 exact equivalences")
print("No Swift, source mutation, native or UI proof.")
