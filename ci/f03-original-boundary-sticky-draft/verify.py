#!/usr/bin/env python3
"""Exact source-only F03 boundary/sticky-mode replay. Reads public files only."""
import hashlib,json,sys
from pathlib import Path
root=Path(sys.argv[1])
R=json.loads(Path(__file__).with_name("recipe.json").read_bytes())
def need(x,m):
    if not x: raise ValueError(m)
def sha(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
raw={}
for p,h in R["context_pins"].items():
    s=(root/p).read_bytes().decode("utf-8","strict")
    need(sha(s)==h,"pin "+p);raw[p]=s
def edit(s,es,rev=False):
    for item in reversed(es) if rev else es:
        a,b=(item["before"],item["after"]) if isinstance(item,dict) else item
        if rev:a,b=b,a
        need(bool(a) and s.count(a)==1,"anchor "+a[:100])
        s=s.replace(a,b,1)
    return s
def patch(p,path):
    lines=raw[p].split("\n");active=False;es=[];i=0
    while i<len(lines):
        l=lines[i]
        if l.startswith("diff --git "):active=l.endswith(" b/"+path)
        elif l.startswith("--- a/") and not raw[p].startswith("diff --git "):active=l=="--- a/"+path
        if active and l.startswith("@@ "):
            a,b=[],[];i+=1
            while i<len(lines) and lines[i][:1] in (" ","+","-") and not lines[i].startswith("--- a/"):
                x=lines[i]
                if x[0]!="+":a.append(x[1:])
                if x[0]!="-":b.append(x[1:])
                i+=1
            es.append({"before":"\n".join(a)+"\n" if a else "", "after":"\n".join(b)+"\n" if b else ""});continue
        i+=1
    return es
def baseline(op):
    es=json.loads(raw[op["recipe"]])
    for key in op["ptr"]:es=es[key]
    if "slice" in op:es=es[slice(*op["slice"])]
    if op.get("rebindText"):
        line="        pdfOpenings.removeValue(forKey: key)\n"
        extra="        textOpenings.removeValue(forKey: key)\n"
        pair={}
        for side in ("before","after"):
            need(es[0][side].count(line)==1,"shared rebind")
            pair[side]=es[0][side].replace(line,line+extra,1)
        es=[pair,es[1]]
    return es
def replay(start,steps,hashes=None):
    s=start;all_steps=[]
    for i,es in enumerate(steps):
        prior=s;s=edit(s,es)
        if hashes is not None:need(sha(s)==hashes[i],"stage pin "+str(i))
        need(edit(s,es,True)==prior,"step inverse")
        all_steps.extend(es)
    need(edit(s,all_steps,True)==start,"full inverse")
    return s
m=json.loads(raw[R["baseline_manifest"]])
delta=json.loads(raw[R["audio_delta_manifest"]])
repair=json.loads(raw[delta["recipes"]["repair"]])
w="DuoReader/CollectionPassages.swift";i="DuoReader/PassageIndex.swift"
st="DuoReader/CollectionStore.swift";v="DuoReader/PassageSearchView.swift"
P=R["prerequisite_patch_order"];Q=R["query_order"]
pre={};out={};selected=0
for p in (w,i):
    steps=[es for q in P if (es:=patch(q,p))]
    pre[p]=replay(raw[p],steps,R["prior_stage_hashes"][p])
ops=m["plans"][st]["ops"]
steps=[baseline(op) for op in ops];selected+=len(steps)
adm=patch(P[-1],st)
pre[st]=replay(raw[st],steps+[adm],R["prior_stage_hashes"][st])
need(replay(raw[st],[adm]+steps)==pre[st],"Store opposite order")
qs=[json.loads(raw[q])["replacements"] for q in Q];qa=patch(P[-1],v)
pre[v]=replay(raw[v],qs+[qa],R["prior_stage_hashes"][v])
need(replay(raw[v],[qa]+qs)==pre[v],"View opposite order")
for p,h in R["prior_preimage_hashes"].items():need(sha(pre[p])==h,"F03 pre "+p)
for p in R["caller_paths"]:
    ops=m["plans"].get(p,{}).get("ops",[]);selected+=len(ops)
    s=replay(raw[p],[baseline(op) for op in ops],[op["sha"] for op in ops])
    f=next((f for f in repair["files"] if f["path"]==p),None)
    if f:
        need(sha(s)==f["input_sha"],"audio caller input "+p)
        s=replay(s,[f["edits"]],[f["output_sha"]])
        need(sha(s)==delta["postHashes"][p],"audio caller post "+p)
    out[p]=s
prior=json.loads(raw[R["explicit_scan_recipe"]])
for f in prior["files"]:
    p=f["path"];need(sha(pre[p])==f["input_sha"],"scan input "+p)
    out[p]=replay(pre[p],[f["edits"]],[f["output_sha"]])
need(sha(pre[i])==prior["unchanged_index_sha"],"Index")
out[i]=pre[i]
for p,h in R["prior_final_hashes"].items():need(sha(out[p])==h,"prior composed "+p)
old={p:out[p] for p in (w,i,st,v)}
for f in R["files"]:
    p=f["path"];need(sha(out[p])==f["input_sha"],"new input "+p)
    out[p]=replay(out[p],[f["edits"]],[f["output_sha"]])
for p,h in R["finalF03"].items():need(sha(out[p])==h,"final F03 "+p)
need(out[i]==old[i] and out[st]==old[st],"Index and Store unchanged")
def section(s,a,b):
    return s.split(a,1)[1].split(b,1)[0]
scopes={
 "workerHelper":section(out[w],"    private static func admittedSelection","    // Explicit source-only check."),
 "workerScan":section(out[w],"    func searchOriginals(","    // A process-local observation"),
 "workerOriginal":out[w].split("    func original(_ match:",1)[1],
 "ui":out[v].split("private func highlighted",1)[0]}
for k,t in R["controls"]:
    need(t in scopes[k],"missing "+k+" "+t)
    need(t not in scopes[k].replace(t,""),"removal mutant "+t)
for k,t in R["forbidden"]:
    need(t not in scopes[k],"forbidden "+k+" "+t)
    need(t in scopes[k]+t,"injection mutant "+t)
def fast(s):
    return section(s,"    func search(_ phrase:","    // Explicit source-only check.").split("    // Use the same exact selection contract",1)[0]
need(fast(out[w])==fast(old[w]),"normal FTS path changed")
helper=scopes["workerHelper"]
order=[helper.index(x) for x in ("if found.location == NSNotFound","found.length <= utf16.length - found.location","if admittedSelection(found","let first = utf16.character")]
need(order==sorted(set(order)),"range order")
ui=scopes["ui"]
need(ui.index("guard !request.complete || completeBasis == request else") <
     ui.index("if request.complete {\n                    result"),"mode before dispatch")
for p,t in [
 ("DuoReader/PersonalShelf.swift","NavigationLink { PassageSearchView(read: readPassage) }"),
 ("DuoReader/LibraryView.swift","PersonalShelfView(readPassage: { link in"),
 ("DuoReader/LibraryView.swift","guard let book = collection.edition(for: link.address.book) else { return }"),
 ("DuoReader/LibraryView.swift","onPick(copy, target)"),
 ("DuoReader/ShelfView.swift","citedParagraph: destination?.address.book == book.storageKey ? destination?.address.page : nil"),
 ("DuoReader/PersonalShelf.swift","let binding = try await store.bindTextReading(lease, source: loaded)"),
 ("DuoReader/PersonalShelf.swift","let target = citedParagraph ?? bound.paragraph"),
 ("DuoReader/PassageSearchView.swift","let checked = try await store.originalPassage(match)"),
 ("DuoReader/CollectionStore.swift","let lines = try await passageWorker.original(match, source: source)")]:
    need(t in out[p],"actual navigation gate "+p)
need(set(R["finalF03"]) <= set(m["compilerSourceInventory"]["app"]),"existing app target paths")
print(f'{len(raw)} exact input pins; {selected} selected prior E01 stages; exact four F03 inputs/outputs, full inverse opposite Store/View orders, prior three and new two reversible F03 posts.')
print(f'{len(R["controls"])} source positives, {len(R["forbidden"])} forbidden terms and {len(R["controls"])+len(R["forbidden"])} removal/injection checks; normal FTS/Store/Index unchanged, ordered gates and actual caller checks.')
print("Source only; no Swift, Unicode runtime, actual source scan, DB mutation, UI/native or durability claim.")
