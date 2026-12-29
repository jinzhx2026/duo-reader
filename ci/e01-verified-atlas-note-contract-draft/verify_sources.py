#!/usr/bin/env python3
"""Bind the future contract to exact public source facts; no product writes."""
import hashlib
import json
import pathlib
import sys
def check(ok,name):
    if not ok: raise ValueError(name)
    print("PASS",name)
spec=json.loads((pathlib.Path(__file__).resolve().parent/"source-pins.json").read_bytes())
if len(sys.argv)!=2: raise SystemExit("usage: verify_sources.py REPO_ROOT")
root=pathlib.Path(sys.argv[1]);files={}
for p,h in spec["files"].items():
    raw=(root/p).read_bytes()
    check(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==h,"fixed "+p)
    files[p]=raw.decode()
a=files["DuoReader/AtlasBookDirectory.swift"]
c=files["DuoReader/CitationReview.swift"]
g=files["DuoReader/AtlasTopicCheck.swift"]
r=files["DuoReader/ReadingRecord.swift"]
k=files["DuoReader/KnowledgeMap.swift"]
p=files["DuoReader/PersonalShelf.swift"]
l=files["DuoReader/LibraryView.swift"]
s=files["DuoReader/CollectionStore.swift"]
check("guard !record.seen.isEmpty else { return [] }" in a and
      "excerpt.dwellRevision == source.revision" in a and
      "UserDefaults.standard.data(forKey: source.key) == data" in a,"existing exact row/visit/Data recheck")
check('current.revision == "import-1:" + String(storedKey.dropFirst(6))' in c and
      "current.paragraphs[i].utf8.elementsEqual(quote.utf8)" in c and
      "note.capturedRevision == current.revision" in c,"existing mask exact proof")
check("row.sentence.utf8.elementsEqual(source.text.pages[slot].utf8)" in g and
      "note.capturedRevision == row.revision" in g,"existing topic source gate")
check("contents[id] = note.quote" in k and "contents[extract.index] = extract.text" in k,"old graph note overwrites excerpt")
check("verifiedRevision ?? old.flatMap" in r and "value.quote.utf8" in r and "try? JSONEncoder().encode(self)" in r,"note revision and weak save receipt")
check("source.capture(i, key: volume.storageKey, quote: excerpt" in p and
      "snapshot?.capture(i, key: volume.storageKey, quote: quote" in p,"reader capture is distinct from note-only writer")
check("record.annotate(id.page, annotation)" in l and "record.save(key: id.book, store: .standard)" in l,"old void callback")
check("private var locked = false" in s and "@Published private(set) var revision = 0" in s,"owner actor store admission state")
print("PASS exact public source dependencies; design only")
