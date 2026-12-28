#!/usr/bin/env python3
"""Read-only exact combined Atlas source review; no import of donor verifier."""
import ast
import hashlib
import itertools
import json
import pathlib
import re
import sys
import unicodedata

FILES={
 "DuoReader/StarAtlas.swift":"80bc6bc0434229547419dde5eba4ec48cd277a3d",
 "ci/atlas-paired-source-identity-draft/verify.py":"2fcdff819919ea74be9c8ac3b2ddea14eea42256",
 "ci/e01-atlas-star-only-note-draft/recipe.json":"3cb07be473b3f390deafee194c4d9aa9b77521bf",
 "DuoReader/DuoReaderApp.swift":"016e75ab3f5888f3d121016eb8859f39d3468cd2",
 "DuoReader/LibraryTexts.swift":"a23da62f5e8fdc6b1e89899b8347fa7d6cf6dcd4",
}
def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
def need(ok, label):
    if not ok: raise ValueError(label)
def check(ok,label):
    need(ok,label)
    print("PASS",label)
def once(src,a,b):
    need(src.count(a)==1,"nonunique anchor")
    return src.replace(a,b,1)
def apply(src, edits):
    for a,b in edits: src=once(src,a,b)
    return src
def reverse(edits):
    return [(b,a) for a,b in reversed(edits)]

def literals_from_bound_transform(src):
    """Extract only the literal pairs; never run the donor program."""
    fn,=[n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name=="transform"]
    need(len(fn.body)==9 and isinstance(fn.body[-1],ast.Return)
         and isinstance(fn.body[-1].value,ast.Name) and fn.body[-1].value.id=="out","transform structure")
    def const(n):
        need(isinstance(n,ast.Constant) and type(n.value) is str,"nonliteral argument")
        return n.value
    computed=None; edits=[]
    for i,st in enumerate(fn.body[:-1]):
        need(isinstance(st,ast.Assign) and len(st.targets)==1 and isinstance(st.targets[0],ast.Name),"assignment shape")
        if st.targets[0].id=="computed":
            need(i==2 and computed is None,"computed position")
            computed=const(st.value)
            continue
        need(st.targets[0].id=="out","assignment target")
        v=st.value
        need(isinstance(v,ast.Call) and isinstance(v.func,ast.Name) and v.func.id=="once"
             and len(v.args)==3 and not v.keywords,"once shape")
        a,b,c=v.args
        need(isinstance(a,ast.Name) and a.id==("src" if not edits else "out"),"once source")
        old=const(b)
        if isinstance(c,ast.Constant):
            new=const(c)
        else:
            need(i==3 and isinstance(c,ast.Call) and isinstance(c.func,ast.Attribute)
                 and isinstance(c.func.value,ast.Name) and c.func.value.id=="computed" and c.func.attr=="lstrip"
                 and len(c.args)==1 and const(c.args[0])=="\n" and not c.keywords and computed is not None,"computed lstrip shape")
            new=computed.lstrip("\n")
        edits.append((old,new))
    need(len(edits)==7,"pair count")
    return edits

def main(root):
    root=pathlib.Path(root)
    raw={p:(root/p).read_bytes() for p in FILES}
    for p,h in FILES.items(): check(blob(raw[p])==h,"fixed "+p)
    stock=raw["DuoReader/StarAtlas.swift"].decode("utf-8")
    pair_edits=literals_from_bound_transform(raw["ci/atlas-paired-source-identity-draft/verify.py"].decode("utf-8"))
    star_edits=[tuple(json.loads(raw["ci/e01-atlas-star-only-note-draft/recipe.json"])["replacement"])]
    pair=apply(stock,pair_edits)
    star=apply(stock,star_edits)
    check(blob(pair.encode())=="7affdad0c9a0b5767533db595c3808106d99810e","individual pair post")
    check(blob(star.encode())=="420e40d0178c83482c1d0196e6fd02b6d0e2945a","individual star post")
    delta=[
        ('        let noteVerb = hit.note.isEmpty ? "写笔记" : "编辑笔记"',
         '        let hasNote = !hit.note.isEmpty || hit.important\n        let noteVerb = hasNote ? "编辑笔记" : "写笔记"'),
        ('                    editing = Draft(hit: hit, sentence: hit.note.isEmpty ? quote : hit.original,',
         '                    editing = Draft(hit: hit, sentence: hasNote ? hit.original : quote,'),
        ('                    Label(hit.note.isEmpty ? "写笔记" : "编辑笔记", systemImage: "square.and.pencil")',
         '                    Label(noteVerb, systemImage: "square.and.pencil")'),
    ]
    combined=apply(pair,delta)
    check(blob(combined.encode())=="80c3d8cfdb6c1ef0fad09cbe97969169c22a25a8","combined exact post")
    check(apply(combined,reverse(delta))==pair and apply(pair,reverse(pair_edits))==stock,"pair-first exact reverse")
    start="    private func actions("
    stop="    private func personal"
    def section(src,begin):
        need(src.count(begin)==1 and src.count(stop)==1,"section boundary")
        i=src.index(begin)
        return src[i:src.index(stop,i)]
    star_combo=pair_edits[:2]+[(section(star,start),section(combined,"    @ViewBuilder private func pairedActionLabel"))]
    check(apply(star,star_combo)==combined,"star-first exact post")
    check(apply(combined,reverse(star_combo))==star and apply(star,reverse(star_edits))==stock,"star-first exact reverse")
    check(combined.count('let hasNote = !hit.note.isEmpty || hit.important')==1 and
          combined.count('Label(noteVerb, systemImage: "square.and.pencil")')==1 and
          combined.count('pairedActionLabel(noteAction, enabled: scoped, passage: hit, verb: noteVerb)')==1,
          "one visual and spoken note verb")
    check(combined.count('ReadingDestination(address: hit.address, quote: quote)')==1 and
          'subject: hit.annotation?.subject ?? term)' in combined,"current-topic open and existing subject retained")
    check(combined.count("paired: true")==1 and combined.count("actions(hit, quote, subject: topic.name)")==1 and
          'paired && evidence == nil' in combined and r'"source-\(hit.address.page + 1)"' in combined and
          r'"write-\(hit.address.page + 1)"' in combined and r'citation-\($0.entries[hit.address.page].location.offset)' in combined,
          "single/paired/citation selector scope")

    app=raw["DuoReader/DuoReaderApp.swift"].decode()
    lib=raw["DuoReader/LibraryTexts.swift"].decode()
    records=[]
    for name,topic,saved in [
        ("harbor","信封","信封上是她自己的字。"),
        ("night","暗适应","眼睛适应黑暗需要时间。"),
    ]:
        key,title=re.search(r'Book\(storageKey: "([^"]+)", title: "([^"]+)".*text: \.'+name+r'\)', app).groups()
        page=json.loads(re.search(r'static let '+name+r' = LibraryText\(.*?pages: \[\s*("(?:[^"\\]|\\.)*")',lib,re.S)[1])
        body="\n".join(page.split("\n\n")[1:])
        lines=[l.strip() for l in re.findall(r'[^。！？!?\n]+[。！？!?]?',body) if l.strip()]
        matches=[l for l in lines if "灯塔" in l]
        quote=next((l for l in matches if len(l)>=12),matches[0])
        need(saved in lines,"saved quote fixture")
        records.append((key,title,0,quote,saved,topic))
    check([r[0] for r in records]==["reader.sample.mist","reader.sample.night"],"actual independent storage identities")
    check(records[0][3]=="雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。" and
          records[1][3]=="灯塔背后的山坡挡住了镇上的灯。","actual different topic quotes")
    def model(records,text,important):
        out={}
        has_note=bool(text) or important
        verb="编辑笔记" if has_note else "写笔记"
        for key,title,page,quote,saved,topic in records:
            token=hashlib.sha256(("atlas-pair-edition-v1\0"+unicodedata.normalize("NFC",key)).encode()).hexdigest()
            for role,label,target in [
                ("open","回到原文",(key,page,quote,"灯塔")),
                ("write",verb,(key,page,saved if has_note else quote,topic if has_note else "灯塔")),
            ]:
                ident=f"atlas-pair-{role}-v1-{token}-p{page+1}"
                need(ident not in out and key not in ident,"selector identity")
                out[ident]=(label,f"{label}，《{title}》，第 {page+1} 页",target)
        return out
    for text,important in itertools.product(["","有文字"],[False,True]):
        result=model(records,text,important)
        has_note=bool(text) or important
        suffix=("text" if text else "empty")+("-star" if important else "-plain")
        check(len(result)==4 and len({v[1] for v in result.values()})==4,suffix+" independent selectors and labels")
        check(model(list(reversed(records)),text,important)==result,suffix+" reorder stable")
        check({v[2] for k,v in result.items() if k.startswith("atlas-pair-open-")}==
              {(key,page,quote,"灯塔") for key,_,page,quote,_,_ in records},suffix+" exact two current-topic destinations")
        check({v[2] for k,v in result.items() if k.startswith("atlas-pair-write-")}==
              {(key,page,saved if has_note else quote,topic if has_note else "灯塔") for key,_,page,quote,saved,topic in records},
              suffix+" exact draft targets")
        check(all(v[1].startswith(v[0]+"，") and v[0]==("编辑笔记" if has_note else "写笔记")
                  for k,v in result.items() if k.startswith("atlas-pair-write-")),suffix+" visual/AX verb agreement")
    print("PASS 36 offline source/model checks; no Swift or UI")

if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("usage: verify.py REPO_ROOT")
    main(sys.argv[1])
