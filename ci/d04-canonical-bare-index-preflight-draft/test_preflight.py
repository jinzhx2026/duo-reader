"""Read exact stock source and held relation; use synthetic values only."""
import sys,hashlib,importlib.util,json
from pathlib import Path
from dataclasses import replace
if len(sys.argv)!=3:raise SystemExit("pass exact CollectionStore.swift and preflight.py")
def gitblob(raw):return hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()
stock=Path(sys.argv[1]).read_bytes();code=Path(sys.argv[2]).read_bytes()
assert gitblob(stock)=="523db497f38d35e92b6376ee8553f51204928efb"
assert gitblob(code)=="14908803dcd581e4c9195894ac6f21c4dc0ddd12"
src=stock.decode()
for anchor in (
 "struct CollectionIndex: Codable {\n    var groups = StackGroup.defaults\n    var volumes: [OwnedVolume] = []\n    var automatic = true",
 "    var removed: [RemovedVolume]?\n    var bin: [RemovedVolume] { removed ?? [] }",
 "struct RemovedVolume: Identifiable, Codable {\n    let book: OwnedVolume\n    let position: Int\n    let batch: UUID",
 "struct OwnedVolume: Identifiable, Codable, Hashable {\n    let id: String\n    var title: String\n    let author: String\n    let file: String\n    let source: BookSource?\n    var hints: String\n    var group: String\n    var manual: Bool",
 "struct StackGroup: Identifiable, Codable, Hashable {\n    var id: String\n    var name: String\n    var words: [String]",
 "struct BookSource: Identifiable, Codable, Hashable {\n    let title: String\n    let author: String\n    let site: String\n    let page: URL\n    let download: URL\n    let rights: String",
 'private var manifest: URL { root.appendingPathComponent("index.json") }',
 "try JSONEncoder().encode(next).write(to: manifest, options: .atomic)"
): assert anchor in src,anchor
spec=importlib.util.spec_from_loader("held_bare_catalog",loader=None)
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m
exec(compile(code,"held_bare_catalog.py","exec"),m.__dict__)
n=0
def check(ok):
 global n
 assert ok;n+=1
def deny(fn):
 global n
 try:fn()
 except m.Refused:n+=1;return
 raise AssertionError("unexpected admission")
A="a"*64;B="b"*64
group={"id":"inbox","name":"待整理","words":[]}
vol={"id":A,"title":"A","author":"作者未标注","file":A+".txt","hints":"","group":"inbox","manual":False}
other=dict(vol,id=B,file=B+".pdf",title="B")
entry={"book":other,"position":0,"batch":"11111111-1111-1111-1111-111111111111"}
doc={"groups":[group],"volumes":[vol],"automatic":True}
def enc(v):return json.dumps(v,ensure_ascii=False,separators=(",",":")).encode()
raw=enc(doc)
check(m.bare(raw)=={A})
check(m.bare(enc(dict(doc,removed=None)))=={A})
check(m.bare(enc(dict(doc,removed=[entry])))=={A,B})
source={"title":"A","author":"Auth","site":"source","page":"https://example.invalid","download":"https://example.invalid/book","rights":"fixture"}
check(m.bare(enc(dict(doc,volumes=[dict(vol,source=source)])))=={A})
bad=[enc({"generation":1,"index":doc}),enc(dict(doc,unknown="x")),enc({"groups":[group],"volumes":[vol]}),
 raw.replace(b'"automatic":true',b'"automatic":true,"automatic":true'),
 raw.replace(b'"id":"inbox"',b'"id":"inbox","\\u0069d":"inbox"'),
 enc(dict(doc,volumes=[vol,vol])),
 enc(dict(doc,removed=[dict(entry,book=vol)])),
 enc(dict(doc,volumes=[dict(vol,file=A+".md")])),
 enc(dict(doc,removed=[dict(entry,position=True)])),
 enc(dict(doc,volumes=[dict(vol,source=dict(source,unknown="x"))])),
 b'\xc3\x28',
 raw.replace(b'"title":"A"',b'"title":"\\ud800"'),
 enc(dict(doc,groups=[group,group])),
 enc(dict(doc,volumes=[dict(vol,group="unknown")]))]
for x in bad:deny(lambda:m.bare(x))
e=m.Observed("owner-A",7,(10,20),(10,21,100,101),raw)
state=m.OwnerState("owner-A",True,True,True,True)
check(m.preflight(e,e,state)=="current-context-only")
for changed in (replace(e,root=(10,99)),replace(e,member=(10,22,100,101)),replace(e,member=(10,21,100,102)),replace(e,raw=raw+b"\n"),replace(e,epoch="owner-B"),replace(e,generation=8)):
 deny(lambda:m.preflight(e,changed,state))
for field in ("owner_current","drain_idle","purge_idle","no_other_final_writer"):
 deny(lambda:m.preflight(e,e,replace(state,**{field:False})))
z=m.Observed("owner-A",0,(10,20),None,None)
g=m.GenesisGrant("owner-A",(10,20),True,True,True,True)
check(m.preflight(z,z,state,g)=="genesis-context-only")
deny(lambda:m.preflight(z,z,state))
deny(lambda:m.preflight(z,replace(e,generation=0),state,g))
deny(lambda:m.preflight(e,e,state,g))
deny(lambda:m.preflight(z,z,state,replace(g,root=(10,99))))
for field in ("installation_fresh","catalogue_never_published","verified_inventory_empty","no_unresolved_stage"):
 deny(lambda:m.preflight(z,z,state,replace(g,**{field:False})))
deny(lambda:m.preflight(replace(z,generation=1),replace(z,generation=1),state,g))
print("D04_BARE_CATALOG_IMAGE_SOURCE_ONLY_OK controls=%d io=NOT_RUN ownership=NOT_TESTED swift=NOT_RUN"%n)
