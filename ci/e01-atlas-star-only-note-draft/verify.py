#!/usr/bin/env python3
"""Exact source-only star-only note identity review; no native/UI claims."""
import hashlib
import json
import pathlib
import re
import sys

HERE=pathlib.Path(__file__).resolve().parent
spec=json.loads((HERE/"recipe.json").read_bytes())
def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()
def require(ok, label):
    if not ok: raise AssertionError(label)
    print("PASS",label)
if len(sys.argv)!=2:
    raise SystemExit("usage: verify.py REPO_ROOT")
root=pathlib.Path(sys.argv[1])
source=(root/"DuoReader/StarAtlas.swift").read_bytes()
require(blob(source)==spec["stock"],"exact stock")
fixtures={}
for path,expected in spec["fixtures"].items():
    raw=(root/path).read_bytes()
    require(blob(raw)==expected,"exact "+path)
    fixtures[path]=raw.decode("utf-8")
old,new=(s.encode("utf-8") for s in spec["replacement"])
require(source.count(old)==1,"unique original anchor")
post=source.replace(old,new,1)
require(blob(post)==spec["post"],"exact post")
require(post.count(new)==1 and post.replace(new,old,1)==source,"exact reverse")
require(b"open(ReadingDestination(address: hit.address, quote: quote))" in post and
        post.split(new)[0]==source.split(old)[0] and post.split(new)[1]==source.split(old)[1],
        "only note-editor block changed; original link untouched")

lib=fixtures["DuoReader/LibraryTexts.swift"]
m=re.search(r'static let harbor = LibraryText\(\s*subjects: \[[^\n]+\],\s*pages: \[\s*("(?:[^"\\]|\\.)*")',lib)
require(m is not None,"first real bundled harbor page literal")
page=json.loads(m.group(1))
heading,*parts=page.split("\n\n")
body="\n\n".join(parts)
lines=[]
start=0
for i,ch in enumerate(body):
    if ch in "。！？!?\n":
        item=body[start:i+1].strip()
        if item: lines.append(item)
        start=i+1
if body[start:].strip(): lines.append(body[start:].strip())
def quote(term):
    matches=[s for s in lines if term in s]
    return next((s for s in matches if len(s)>=12), matches[0] if matches else heading)
a,b=quote("灯塔"),quote("信封")
require(a=="雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。","first exact lighthouse quote")
require(b=="信封上是她自己的字。" and a!=b and "灯塔" not in b,"different exact envelope quote")
mapping=fixtures["DuoReader/KnowledgeMap.swift"]
note=fixtures["DuoReader/ReadingNote.swift"]
record=fixtures["DuoReader/ReadingRecord.swift"]
require("passages.filter { !$0.note.isEmpty || $0.important }" in mapping and
        "if let annotation, lines.contains(annotation.quote)" in mapping,
        "existing map note definition and literal original")
require("existing = !initial.isEmpty || starred" in note and
        "_passage = State(initialValue: passage)" in note and
        "onSave(text, starred, passage)" in note and
        ".disabled(!starred && text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)" in note,
        "editor marks existing star and saves unchanged passage")
require("values[page] = value.text.isEmpty && !value.important ? nil : value" in record,
        "important-only persists")
# Conditional source semantics model, not Swift or actual navigation.
def draft(text,important,existing_quote,existing_subject,topic,topic_quote,fixed):
    has_note=bool(text) or (fixed and important)
    return ("编辑笔记" if has_note else "写笔记",
            existing_quote if has_note else topic_quote,
            existing_subject or topic)
require(draft("",True,a,"灯塔","信封",b,False)==("写笔记",b,"灯塔"),"stock star-only wrongly rebinds when unedited save")
require(draft("",True,a,"灯塔","信封",b,True)==("编辑笔记",a,"灯塔"),"candidate retains exact quote and subject")
require(draft("笔记",False,a,"灯塔","信封",b,True)==draft("笔记",False,a,"灯塔","信封",b,False),
        "text-only unchanged")
require(draft("笔记",True,a,"灯塔","信封",b,True)==draft("笔记",True,a,"灯塔","信封",b,False),
        "text and star unchanged")
require(draft("",False,None,None,"信封",b,True)==draft("",False,None,None,"信封",b,False)==("写笔记",b,"信封"),
        "new note still uses current topic quote")
print("20 offline exact-source and model checks passed")
