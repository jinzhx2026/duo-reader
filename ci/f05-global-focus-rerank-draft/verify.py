#!/usr/bin/env python3
"""Read-only exact source and actual bundled-page rank model. No Swift/UI."""
import collections
import json
import hashlib
import pathlib
import re
import sys

spec=json.loads((pathlib.Path(__file__).resolve().parent/"recipe.json").read_bytes())
def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def check(ok,label):
    if not ok: raise ValueError(label)
    print("PASS",label)
def apply(raw,edits):
    for a,b in edits:
        a,b=a.encode(),b.encode()
        if raw.count(a)!=1: raise ValueError("nonunique anchor")
        raw=raw.replace(a,b,1)
    return raw
if len(sys.argv)!=2: raise SystemExit("usage: verify.py REPO_ROOT")
root=pathlib.Path(sys.argv[1]); files={}
for p,v in spec["sources"].items():
    data=(root/p).read_bytes()
    check(blob(data)==v["stock"],"stock "+p)
    post=apply(data,v["edits"])
    check(blob(post)==v["post"],"post "+p)
    check(apply(post,[(b,a) for a,b in reversed(v["edits"])])==data,"reverse "+p)
    files[p]=data.decode()
for p,h in spec["fixtures"].items():
    data=(root/p).read_bytes()
    check(blob(data)==h,"fixture "+p)
    files[p]=data.decode()
map_source=files["DuoReader/KnowledgeMap.swift"]
atlas=files["DuoReader/StarAtlas.swift"]
library=files["DuoReader/LibraryView.swift"]
check("topics = Array(index.prefix(7))" in map_source and "for _ in 0..<16" in map_source and
      "[1.0, 1.25, 1.8, 2.6][page.priority(for: a)]" in map_source,"global cap and ranking source")
check("citationStore: collection" in library and "atlasSources = sampleBooks.map" in library and
      "record.seen.contains(page)" in map_source,"library actual sampled-source route")
check("if name == nil, let global = trail.first" in atlas and "restore(global)" in atlas and
      'Text("此处暂无可核对的原文")' in atlas and "selection = -1" in atlas,"global trail and unavailable path")
check("refresh(all: whole, term: topic, address: hit.address)" in atlas and
      "annotation.subject == term" in map_source,"note save triggers actual rerank")

app=files["DuoReader/DuoReaderApp.swift"]
lib=files["DuoReader/LibraryTexts.swift"]
keys={name:key for key,name in re.findall(r'Book\(storageKey: "([^"]+)".*?text: \.(\w+)\)',app)}
docs=[]; bodies={}
for name,term_raw,pages_raw in re.findall(r'static let (\w+) = LibraryText\(\s*subjects: (\[[^\n]+\]),\s*pages: (\[[\s\S]*?\])\)',lib):
    terms,pages=json.loads(term_raw),json.loads(pages_raw)
    for i,page in enumerate(pages):
        body="\n".join(page.split("\n\n")[1:])
        key=keys[name]
        docs.append((key,i,[t for t in terms if t in body]))
        bodies[(key,i)]=body
check(len(docs)==48 and len(keys)==4,"actual bundled pages and storage keys")
old_address=("reader.sample.river",0)
new_address=("reader.sample.night",0)
check("地图把河道画在村外，我站在河湾里，脚下却是三十年的梨园。" in bodies[old_address] and
      "起初我只能看见三颗星，后来，微弱的星光一点点浮出来。" in bodies[new_address],"actual two source quotes")

def rank(mark=None):
    # Source-model: all actual bundled pages visited, no bookmarks, one star-only annotation.
    names=sorted({a for _,_,terms in docs for a in terms})
    prior={a:0.0 for a in names}; matrix={a:collections.defaultdict(float) for a in names}
    membership={a:[] for a in names}
    for key,i,terms in docs:
        for a in terms:
            membership[a].append((key,i))
            w=2.6 if mark==(key,i,a) else 1.0
            prior[a]+=w
            for b in terms:
                if a!=b: matrix[a][b]+=w
    total=sum(prior.values())
    seed={a:prior[a]/total for a in names}; scores=seed.copy()
    for _ in range(16):
        nxt={a:0.15*seed[a] for a in names}; unlinked=0.0
        for a in names:
            mass=0.85*scores[a]; degree=sum(matrix[a].values())
            if degree:
                for b,w in matrix[a].items(): nxt[b]+=mass*w/degree
            else: unlinked+=mass
        for a in names: nxt[a]+=unlinked*seed[a]
        scores=nxt
    ranked=sorted(names,key=lambda a:(-scores[a],a))
    crosses=lambda a:len({key for key,i in membership[a]})>1
    candidates=[a for a in ranked if crosses(a)]+[a for a in ranked if not crosses(a)]
    ranked=sorted(candidates,key=lambda a:-(3 if mark and mark[2]==a else 0))
    return [(a,tuple(membership[a])) for a in ranked]

before=rank()
after=rank((*new_address,"星光"))
names=lambda rows:[a for a,_ in rows]
check(names(before[:7])==["地图","灯塔","河道","地平线","航线","栈桥","河湾"],"original actual-source top seven")
check(names(after[:7])==["星光","地图","灯塔","河道","地平线","航线","栈桥"],"star-only actual-source rerank")
check(after[7][0]=="河湾" and old_address in dict(after)["河湾"],"prior exact source still in full index")
def restore_global(index,name,address):
    visible=index[:7]
    if name not in names(visible):
        retained=next((x for x in index if x[0]==name and address in x[1]),None)
        if retained is not None: visible=index[:6]+[retained]
    chosen=next((a for a,hits in visible if a==name and address in hits),None)
    return visible,chosen
def edge_set(index):
    # Edges connect actual shared page addresses, same as co-occurrence.
    return {(a,b) for i,(a,aa) in enumerate(index) for b,bb in index[i+1:] if set(aa)&set(bb)}
full=tuple(after)
visible,chosen=restore_global(after,"河湾",old_address)
check(names(visible)==names(after[:6])+["河湾"] and chosen=="河湾" and len(visible)==7,
      "retain exact prior outside prefix, keep ranked six")
check(tuple(after)==full and all(a in names(visible) and b in names(visible) for a,b in edge_set(visible)),"rank unchanged and edges constrained")
check(restore_global(after,"not present",old_address)==(after[:7],None),"missing topic no pin")
check(restore_global(after,"河湾",new_address)==(after[:7],None),"same name wrong address no pin")
check(restore_global(after,"星光",new_address)==(after[:7],"星光"),"already visible unchanged")
check(restore_global(after,"星光",old_address)==(after[:7],None),"visible wrong address fails closed")
check(restore_global(after,"河湾",old_address)==(visible,chosen),"repeat stable")
check(restore_global(after[:3],"河湾",old_address)==(after[:3],None),"small map not inflated")
check(restore_global(after[:7]+[("河湾",())],"河湾",old_address)==(after[:7],None),"source removed after rerank no false retention")
check("graph.focus(on: focus.root)" in atlas and "topicFilter = focus.root" in atlas,"non-global restore retained in candidate anchor")
print("PASS source and model only; no native UI")
