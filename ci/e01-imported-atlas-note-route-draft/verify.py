#!/usr/bin/env python3
"""Temporary imported Atlas note navigation guard: exact source and synthetic model."""
import hashlib
import json
import pathlib
import re
import sys

spec=json.loads((pathlib.Path(__file__).resolve().parent/"recipe.json").read_bytes())
def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def check(ok,name):
    if not ok: raise ValueError(name)
    print("PASS",name)
if len(sys.argv)!=2: raise SystemExit("usage: verify.py REPO_ROOT")
root=pathlib.Path(sys.argv[1]); source=(root/"DuoReader/StarAtlas.swift").read_bytes()
check(blob(source)==spec["stock"],"exact stock")
files={}
for p,h in spec["fixtures"].items():
    raw=(root/p).read_bytes()
    check(blob(raw)==h,"fixed "+p)
    files[p]=raw.decode()
old,new=(s.encode() for s in spec["replacement"])
check(source.count(old)==1,"unique stock anchor")
post=source.replace(old,new,1)
check(blob(post)==spec["post"],"exact post")
check(post.count(new)==1 and post.replace(new,old,1)==source,"exact reverse")
check(post.split(new)[0]==source.split(old)[0] and post.split(new)[1]==source.split(old)[1],"only actions anchor differs")
check(b"if owned {\n                        open(ReadingDestination(address: hit.address, quote: quote))\n                        return\n                    }" in post,
      "owned route exits before stock draft")
km=files["DuoReader/KnowledgeMap.swift"]
rec=files["DuoReader/ReadingRecord.swift"]
gate=files["DuoReader/AtlasTopicCheck.swift"]
lib=files["DuoReader/LibraryView.swift"]
personal=files["DuoReader/PersonalShelf.swift"]
shelf=files["DuoReader/ShelfView.swift"]
store=files["DuoReader/CollectionStore.swift"]
check("contents[extract.index] = extract.text" in km and "contents[id] = note.quote" in km,
      "stock note overwrites verified excerpt view")
check("value.capturedRevision = verifiedRevision ?? old.flatMap" in rec and
      "note.capturedRevision == row.revision" in gate and "note.quote.utf8.elementsEqual(row.sentence.utf8)" in gate,
      "full verified source identity required")
check("lines.contains(annotation.quote)" in km and 'for i in text.indices where "。！？!?\\n".contains(text[i])' in km,
      "stock multi-sentence note original fallback")
check("destination = link" in lib and "showAtlas = false" in lib and
      "collection.edition(for: destination.address.book)" in lib and "directory.byBook[key]" in store and
      'destination?.address.book == book.storageKey ? destination?.address.page : nil' in shelf,
      "existing reader route exact book and paragraph")
check('guard digest == source.digest else' in personal and
      'citedParagraph ?? UserDefaults.standard.integer(forKey: key)' in personal and
      'snapshot?.capture(i, key: volume.storageKey, quote: quote, terms: terms, annotation: note, into: &reading)' in personal,
      "existing reader verifies source and explicit note capture")

# Form an ordinary short full imported paragraph with two attested sample terms.
full="灯塔照着远处。河道绕过村庄。"
lines=re.findall(r"[^。]+。",full)
short=lines[0]
revision="synthetic-same-source-revision"
def verified(quote,rev):
    return quote.encode()==full.encode() and rev==revision
def restored_view(extract,note):
    return note if note else extract
def next_revision(old_quote,old_rev,new_quote):
    return old_rev if old_quote is not None and old_quote.encode()==new_quote.encode() else None
check(len(full)<240 and "灯塔" in short and "河道" in full and "河道" not in short,
      "short two-topic fixture")
check(verified(full,revision) and not verified(short,next_revision(None,None,short)) and "河道" not in restored_view(full,short),
      "stock new Atlas note loses proof and unrelated excerpt term")
fallback=full if full in lines else lines[0]
check(fallback==short and next_revision(full,revision,fallback) is None,
      "stock no-edit existing full note shrinks and clears revision")
def action(owned,text,important,evidence,topic_quote):
    if evidence: return ("none",None,None)
    if owned:
        return ("reader","去阅读页编辑笔记" if text or important else "去阅读页写笔记",topic_quote)
    return ("draft","编辑笔记" if text else "写笔记",topic_quote)
for name,owned,text,star,evidence,expected in [
    ("owned new",True,"",False,False,("reader","去阅读页写笔记",short)),
    ("owned star",True,"",True,False,("reader","去阅读页编辑笔记",short)),
    ("owned text",True,"记录",False,False,("reader","去阅读页编辑笔记",short)),
    ("sample new",False,"",False,False,("draft","写笔记",short)),
    ("sample star stock",False,"",True,False,("draft","写笔记",short)),
    ("sample text",False,"记录",False,False,("draft","编辑笔记",short)),
    ("evidence case",True,"记录",True,True,("none",None,None)),
]:
    check(action(owned,text,star,evidence,short)==expected,name)
check(verified(full,revision) and restored_view(full,full)==full,
      "reader-route model no automatic mutation to prior quote/revision")
print("PASS exact source and model only; no Swift, real navigation or repair")
