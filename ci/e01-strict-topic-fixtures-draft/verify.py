#!/usr/bin/env python3
"""Read-only source and fixture recipe audit. No target, compiler, workflow or source mutations."""
import hashlib,json,pathlib,sys
here=pathlib.Path(__file__).resolve().parent
r=json.loads((here/"recipe.json").read_bytes())
root=pathlib.Path(sys.argv[1])
def need(v,msg):
    if not v: raise ValueError(msg)
def blob(text):
    raw=text.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def edit(text,changes,reverse=False):
    for c in reversed(changes) if reverse else changes:
        a,b=(c["after"],c["before"]) if reverse else (c["before"],c["after"])
        need(a and text.count(a)==1,"anchor "+a[:100])
        text=text.replace(a,b,1)
    return text
stock={}
for p,h in r["context_pins"].items():
    stock[p]=(root/p).read_bytes().decode("utf-8","strict")
    need(blob(stock[p])==h,"pin "+p)
def file(recipe,p): return next(f for f in recipe["files"] if f["path"]==p)
def get(p): return json.loads(stock[p])
topic="DuoReader/AtlasTopicCheck.swift"
star="DuoReader/StarAtlas.swift"
tp=file(get(r["predecessors"]["topic"]),topic)
t=edit(stock[topic],tp["edits"])
need(blob(t)==tp["output_sha"],"prior topic")
a,b,c=map(get,r["predecessors"]["star"])
prior=edit(edit(stock[star],a["prior_star"]["edits"]),file(a,star)["edits"])
x,y=file(b,star)["edits"],file(c,star)["edits"]
st=edit(edit(prior,x),y)
need(st==edit(edit(prior,y),x) and edit(edit(st,y,True),x,True)==prior and edit(edit(st,x,True),y,True)==prior,"strict/direct stage composition")
base={**stock,topic:t,star:st}
post={}
for f in r["files"]:
    p=f["path"]; inp=base[p]
    need(blob(inp)==f["input_sha"],"input "+p)
    post[p]=edit(inp,f["edits"])
    need(blob(post[p])==f["output_sha"] and edit(post[p],f["edits"],True)==inp,"forward/inverse "+p)
group="DuoReader/CitationReview.swift"
gr=file(get(r["predecessors"]["group"]),group)
g=edit(stock[group],gr["edits"])
need(blob(g)==gr["output_sha"],"group pin")
pure=stock[group].split("    // Reopen both sides")[0]
need(g.startswith(pure),"pure eligible/proposals byte change")
rules=stock["ci/CitationReview.swift"].split("    let file: URL")[0].split("struct CitationReview {")[1]
need(rules in g,"actual fixture glossary drift assertion")
sc={"topic":post[topic],"star":post[star],"fixture":post["ci/CitationFaultControls.swift"],"decision":post["ci/DecisionProbe.swift"],"index":stock["ci/index_check.sh"],"store":stock["ci/store_index.sh"],"project":stock["project.yml"],"reader":stock["ci/test_reader.sh"],"record":stock["DuoReader/ReadingRecord.swift"]}
def violations(values):
    return [(k,t) for k,terms in r["controls"].items() for t in terms if t not in values[k]]+[(k,t) for k,terms in r["forbidden"].items() for t in terms if t in values[k]]
need(not violations(sc),"source controls");n=0
for k,terms in r["controls"].items():
    for t in terms:
        mutant=dict(sc);mutant[k]=mutant[k].replace(t,"")
        need((k,t) in violations(mutant),"removed source condition");n+=1
for k,terms in r["forbidden"].items():
    for t in terms:
        mutant=dict(sc);mutant[k]+="\n"+t
        need((k,t) in violations(mutant),"inserted forbidden condition");n+=1
print(f"{len(stock)} exact pins; four forward/inverse replays; {n} source controls and {n} mutants rejected; pure baseline/glossary equal")
print("SOURCE only; no fixture execution, Swift compile, UI, device or native proof.")
