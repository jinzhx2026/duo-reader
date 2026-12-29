#!/usr/bin/env python3
"""Read-only source gate for future shelf display admission, does not reconstruct new implementation."""
import hashlib,json,sys,pathlib
r=json.loads(pathlib.Path(__file__).with_name("manifest.json").read_bytes())
root=pathlib.Path(sys.argv[1])
def blob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def check(ok,msg):
    if not ok: raise ValueError(msg)
s={}
for p,h in r["pins"].items():
    b=(root/p).read_bytes();check(blob(b)==h,p);s[p]=b.decode("utf-8","strict")
p="DuoReader/LibraryView.swift"; library=s[p]
for stage in r["library_stages"]:
    recipe=json.loads(s[stage["recipe"]])
    edits=next(f for f in recipe["files"] if f["path"]==p)["edits"]
    before=library
    for e in edits:
        check(library.count(e["before"])==1,"forward anchor")
        library=library.replace(e["before"],e["after"],1)
    check(blob(library.encode())==stage["post"],"stage hash")
    reverse=library
    for e in reversed(edits):
        check(reverse.count(e["after"])==1,"reverse anchor")
        reverse=reverse.replace(e["after"],e["before"],1)
    check(reverse==before,"inverse")
sources={"library":library,"reader":s["DuoReader/ReadingRecord.swift"],"personal":s["DuoReader/PersonalShelf.swift"],"store":s["DuoReader/CollectionStore.swift"],"scene":s["DuoReader/Shelf3DView.swift"],"volume":s["DuoReader/ShelfVolume.swift"]}
for scope,term in r["controls"]:
    check(term in sources[scope],scope+": "+term)
owned=sources["personal"].split("    private func ownedRow(",1)[1].split("    private func save(_ saved:",1)[0]
check("records[" not in owned,"owned personal row unexpectedly dependent")
print(len(r["pins"]),"exact pins, two forward/inverse stages,",len(r["controls"])+1,"source observations; no app change/compile/UI")
