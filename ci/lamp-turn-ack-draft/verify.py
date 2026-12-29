#!/usr/bin/env python3
"""Exact read-only replay, no app source emission, Swift compiler or native invocation."""
import hashlib,json,pathlib,sys
r=json.loads(pathlib.Path(__file__).with_name("recipe.json").read_text())
stock=pathlib.Path(sys.argv[1])
pre=pathlib.Path(sys.argv[2])
def need(x,m):
    if not x: raise ValueError(m)
def blob(s):
    b=s.encode("utf-8")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
for p,h in r["context_pins"].items():
    need(blob((stock/p).read_bytes().decode("utf-8"))==h,p)
post={}
for f in r["files"]:
    p=f["path"]; raw=(pre/p).read_bytes().decode("utf-8")
    need(blob(raw)==f["input_sha"],p+" composed preimage")
    s=raw
    for e in f["edits"]:
        need(e["before"] and s.count(e["before"])==1,p+" exact anchor")
        s=s.replace(e["before"],e["after"],1)
    need(blob(s)==f["output_sha"],p+" post hash")
    post[p]=s
    for e in reversed(f["edits"]):
        need(e["after"] and s.count(e["after"])==1,p+" inverse anchor")
        s=s.replace(e["after"],e["before"],1)
    need(s==raw,p+" inverse")
def controls(m):return all(m[p].count(x)==1 for p,x in r["controls"])
need(controls(post),"source controls")
for p,x in r["controls"]:
    mut=dict(post); mut[p]=mut[p].replace(x,"",1)
    need(not controls(mut),"removal refusal "+x)
def part(s,a,b):
    start=s.index(a);return s[start:s.index(b,start+1)]
def ordered(s,*terms):
    i=-1
    for t in terms:
        j=s.index(t,i+1)
        if j<=i:return False
        i=j
    return True
a=post["DuoReader/ReadingLamp.swift"]
s=post["DuoReader/ReaderScreen.swift"]
p=post["DuoReader/PersonalShelf.swift"]
turn=part(a,"private func changePage","private var heading")
obs=part(a,".onChange(of: page)",".sheet(isPresented: $parallel)")
sample=part(s,"turn: { source, target, next in","}) {")
owned=part(p,"turn: { source, target, next in","}) {")
need(ordered(turn,"guard turn","transfer?.accepted = true","voice.stop()","voice.move(to: 0)"),"stop/reset only after ack")
refusal=part(turn,"guard turn","guard transfer?.id")
need("voice.move" not in refusal and "voice.stop(" not in refusal,"refusal preserves position and completed marker")
need(ordered(obs,"transfer = nil","guard let pending","pending.matches","voice.toggle"),"match before any replay")
need(ordered(sample,"return false","record.page = target","return true"),"sample order")
need(ordered(owned,"keep(target","requestedParagraph = target","return true"),"owned commit order")
print(f'{len(r["context_pins"])} exact context pins, {len(r["files"])} exact forward/inverse replays, {len(r["controls"])} source controls and {len(r["controls"])} removed mutations, 5 source-order controls.')
print("SOURCE ONLY, no Swift compile, app or native proof.")
