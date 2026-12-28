#!/usr/bin/env python3
"""Read-only exact unscoped-note subject review. No source writes or UI."""
import ast
import hashlib
import json
import pathlib
import re
import sys

FILES={
 "DuoReader/StarAtlas.swift":"80bc6bc0434229547419dde5eba4ec48cd277a3d",
 "DuoReader/ReaderScreen.swift":"407216f2160bffe7c68f966f095d2d1c977b1992",
 "DuoReader/ReadingNote.swift":"fda1448452e203b3c16af12a23a6a03a5f157586",
 "DuoReader/KnowledgeMap.swift":"5b6ac368dc28c10bb3920a035b4a8bccd64c520d",
 "DuoReader/ReadingRecord.swift":"fd912b6e91bb853492c786a1d42407eb2593cd69",
 "DuoReader/LibraryTexts.swift":"a23da62f5e8fdc6b1e89899b8347fa7d6cf6dcd4",
 "ci/atlas-pair-star-composition-draft/verify.py":"73def2a93a430e06cacb5487e2db1fbbe50361b1",
 "ci/atlas-paired-source-identity-draft/verify.py":"2fcdff819919ea74be9c8ac3b2ddea14eea42256",
 "ci/e01-atlas-star-only-note-draft/recipe.json":"3cb07be473b3f390deafee194c4d9aa9b77521bf",
}
def blob(raw): return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def check(ok,name):
    if not ok: raise ValueError(name)
    print("PASS",name)
def once(src,a,b):
    if src.count(a)!=1: raise ValueError("nonunique anchor")
    return src.replace(a,b,1)

def main(root):
    root=pathlib.Path(root)
    raw={p:(root/p).read_bytes() for p in FILES}
    for p in FILES: check(blob(raw[p])==FILES[p],"fixed "+p)
    s={p:v.decode() for p,v in raw.items()}
    stock=s["DuoReader/StarAtlas.swift"]
    old='                                    subject: hit.annotation?.subject ?? term)'
    new='                                    subject: (!hit.note.isEmpty || hit.important) ? hit.annotation?.subject : (hit.annotation?.subject ?? term))'
    combo='                                    subject: hasNote ? hit.annotation?.subject : (hit.annotation?.subject ?? term))'
    post=once(stock,old,new)
    check(blob(post.encode())=="aed731375ccb6bb2d5774c25016782ef0adaeda2","exact standalone post")
    check(once(post,new,old)==stock,"exact standalone reverse")
    # The prior verifier is our exact frozen pure source. Only four helpers;
    # no donor top-level imports, main, file/command action, or user data.
    names={'need','once','apply','literals_from_bound_transform'}
    nodes=[n for n in ast.parse(s["ci/atlas-pair-star-composition-draft/verify.py"]).body
           if isinstance(n,ast.FunctionDef) and n.name in names]
    if {n.name for n in nodes}!=names: raise ValueError("helper set")
    ns={'ast':ast}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),"frozen-composition-helpers","exec"),ns)
    pair=ns["apply"](stock,ns["literals_from_bound_transform"](s["ci/atlas-paired-source-identity-draft/verify.py"]))
    check(blob(pair.encode())=="7affdad0c9a0b5767533db595c3808106d99810e","exact paired post")
    edits=[
      ('        let noteVerb = hit.note.isEmpty ? "写笔记" : "编辑笔记"',
       '        let hasNote = !hit.note.isEmpty || hit.important\n        let noteVerb = hasNote ? "编辑笔记" : "写笔记"'),
      ('                    editing = Draft(hit: hit, sentence: hit.note.isEmpty ? quote : hit.original,',
       '                    editing = Draft(hit: hit, sentence: hasNote ? hit.original : quote,'),
      ('                    Label(hit.note.isEmpty ? "写笔记" : "编辑笔记", systemImage: "square.and.pencil")',
       '                    Label(noteVerb, systemImage: "square.and.pencil")')]
    combined=ns["apply"](pair,edits)
    check(blob(combined.encode())=="80c3d8cfdb6c1ef0fad09cbe97969169c22a25a8","exact prior combined")
    nextpost=once(combined,old,combo)
    check(blob(nextpost.encode())=="405f5d7ab8a575afda1546f152066757012d762d","exact combined extension")
    check(once(nextpost,combo,old)==combined,"exact extension reverse")
    check(nextpost.count('Label(noteVerb, systemImage: "square.and.pencil")')==1 and
          'sentence: hasNote ? hit.original : quote' in nextpost and
          nextpost.count('ReadingDestination(address: hit.address, quote: quote)')==1,
          "prior visual/AX/common original routing unaffected")

    lib=s["DuoReader/LibraryTexts.swift"]
    m=re.search(r'static let river = LibraryText\(\s*subjects: (\[[^\n]+\]),\s*pages: \[\s*("(?:[^"\\]|\\.)*")',lib)
    terms,page=map(json.loads,m.groups())
    quote="外公说，先别忙着改线，去问问河。"
    local_body="\n".join(page.split("\n\n")[1:])
    check(quote in local_body and not any(t in quote for t in terms),"actual quote has no vocabulary term")
    check(all(t in local_body for t in ("河道","河湾","地图")),"actual same page eligible across other topics")
    reader=s["DuoReader/ReaderScreen.swift"]
    note=s["DuoReader/ReadingNote.swift"]
    record=s["DuoReader/ReadingRecord.swift"]
    map_source=s["DuoReader/KnowledgeMap.swift"]
    check("?? passage?.subjects.first { quote.contains($0) }" in reader and "lines: passage?.lines ?? []" in reader,
          "ordinary editor can create legitimate nil subject")
    check("ForEach(lines.indices, id:" in note and "passage = lines[index]" in note and
          "onSave(text, starred, passage)" in note,"real sentence selection/no-edit save")
    check("values[page] = value.text.isEmpty && !value.important ? nil : value" in record and
          "if let annotation, annotation.subject == term { return priority }" in map_source and
          "ReadingAnnotation(text: text, important: star, quote: quote, subject: draft.subject)" in stock,
          "valid note persistence and subject changes rank")
    def old_subject(sub,term):
        return term if sub is None else sub
    def proposed(text,star,sub,term):
        return sub if text or star else old_subject(sub,term)
    def priority(text,star,sub,topic):
        return (3 if star else (2 if text else 0)) if sub==topic else 0
    for n,text,star,sub,term,expected in [
        ("text nil retains nil","笔记",False,None,"河湾",None),
        ("empty important nil retains nil","",True,None,"河湾",None),
        ("existing scoped unchanged","笔记",False,"地图","河湾","地图"),
        ("new nil uses topic","",False,None,"河湾","河湾"),
        ("empty nonstar legacy fallback unchanged","",False,"地图","河湾","地图"),
    ]: check(proposed(text,star,sub,term)==expected,n)
    check(old_subject(None,"河湾")=="河湾" and priority("笔记",False,old_subject(None,"河湾"),"河湾")==2
          and priority("笔记",False,proposed("笔记",False,None,"河湾"),"河湾")==0,"text-only false rank boost excluded")
    check(priority("",True,old_subject(None,"河湾"),"河湾")==3
          and priority("",True,proposed("",True,None,"河湾"),"河湾")==0,"star-only false rank boost excluded")
    print("PASS 28 source/model checks only; no Swift/UI")

if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("usage: verify.py REPO_ROOT")
    main(sys.argv[1])
