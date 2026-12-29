#!/usr/bin/env python3
"""Pinned exact sample-source-only E02 rebind. No app emission/build/runtime."""
import hashlib,json,re,sys
from pathlib import Path
here=Path(__file__).resolve().parent;root=Path(sys.argv[1])
R=json.loads((here/"recipe.json").read_bytes())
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
def checked(s,f):
    need(sha(s)==f["input_sha"],"input "+f["path"])
    post=edit(s,f["edits"])
    need(sha(post)==f["output_sha"] and edit(post,f["edits"],True)==s,"post/inverse "+f["path"])
    return post
M=json.loads(raw[R["baseline_manifest"]]);D=json.loads(raw[R["audio_delta_manifest"]])
def prior(path):
    s=raw[path];steps=[]
    for op in M["plans"][path]["ops"]:
        es=json.loads(raw[op["recipe"]])
        for key in op["ptr"]:es=es[key]
        if "slice" in op:es=es[slice(*op["slice"])]
        need(not op.get("rebindText"),"unexpected Store rebind")
        post=edit(s,es)
        need(sha(post)==op["sha"] and edit(post,es,True)==s,"prior "+path)
        steps.extend(es);s=post
    need(edit(s,steps,True)==raw[path],"full inverse "+path)
    return s
def file(recipe,path):return next(f for f in recipe["files"] if f["path"]==path)
k="DuoReader/KnowledgeMap.swift";s="DuoReader/StarAtlas.swift";rec="DuoReader/ReadingRecord.swift"
knowledge=prior(k);star=prior(s);record=prior(rec)
e07=json.loads(raw[D["recipes"]["e07"]]);star=checked(star,file(e07,s))
layout=json.loads(raw[R["e02_layout_recipe"]]);star=checked(star,file(layout,s))
# Old raw patch cannot simply overlay the current explicit Passage init and
# legacyDocuments/verified rows; retain it as a historical, untouched input.
old_hunks=[]
for part in re.split(r"^@@ [^\n]+\n",raw[R["old_quote_patch"]],flags=re.M)[1:]:
    old_hunks.append("".join(l[1:]+"\n" for l in part.split("\n") if l[:1] in (" ","-")))
need(len(old_hunks)==3 and any(knowledge.count(h)!=1 for h in old_hunks),"historical patch compatibility unexpectedly changed")
out={k:checked(knowledge,file(R,k)),s:checked(star,file(R,s))}
post=out[k];notes=out[s]
scopes={
 "passage":post.split("    struct Passage: Identifiable",1)[1].split("    struct Topic: Identifiable",1)[0],
 "helper":post.split("    private static let bundledSamples",1)[1].split("    private init(documents:",1)[0],
 "legacy":post.split("    private static func legacyDocuments",1)[1].split("    // Match the actual four immutable",1)[0],
 "notes":notes.split("    private var notes: some View",1)[1].split("    private var ",1)[0],
 "personal":notes.split("    private func personal(",1)[1].split("    private var notes:",1)[0],
 "actions":notes.split("    private func actions(",1)[1].split("    private func personal(",1)[0],
 "sheet":notes.split("        .sheet(item: $editing)",1)[1].split("    private func refresh(",1)[0],
 "draft":notes.split("    private struct Draft: Identifiable",1)[1].split("    @State private var editing:",1)[0]}
for key,t in R["controls"]:
    need(t in scopes[key],"missing "+key+" "+t)
    need(t not in scopes[key].replace(t,""),"removal mutant "+t)
for key,t in R["forbidden"]:
    need(t not in scopes[key],"forbidden "+key+" "+t)
    need(t in scopes[key]+t,"injection mutant "+t)
def exact_block(text,a,b):
    i=text.index(a);return text[i:text.index(b,i+len(a))]
for a,b in [
 ("    static func verifiedPassage(","    private static func legacyDocuments"),
 ("    init(samples:","    // The gate can reconstruct"),
 ("        func quote(for term:","    struct Topic:")]:
    need(exact_block(knowledge,a,b)==exact_block(post,a,b),"unrelated graph changed "+a)
need(knowledge.split("    private init(documents:",1)[1]==post.split("    private init(documents:",1)[1],"ranking/graph unchanged")
need(star.split("                if !privateNotes.isEmpty {",1)[1]==notes.split("                if !privateNotes.isEmpty {",1)[1],"private list unchanged")
need(exact_block(star,"            let openAction = Button { followSource(hit, quote: quote, kind: kind, subject: subject) } label: {","    private func personal(")==
     exact_block(notes,"            let openAction = Button { followSource(hit, quote: quote, kind: kind, subject: subject) } label: {","    private func personal("),"ordinary real topic navigation unchanged")
need(scopes["actions"].index("guard KnowledgeMap.sampleNoteEditAllowed") < scopes["actions"].index("editing = Draft("),"current admission before draft")
need(scopes["sheet"].index('guard !hit.address.book.hasPrefix("owned."), sampleDraftCurrent(draft)') <
     scopes["sheet"].index("sources[i].record.annotate"),"stale sample source gate before mutation")

invalid=scopes["notes"].split("if hit.sampleNoteSourceUnavailable {",1)[1].split("} else {",1)[0]
need(not any(t in invalid for t in ("checkedTopic","sourceTitle","actions(","followSource","annotation")),"unavailable source action")
need(".lineLimit(nil).fixedSize(horizontal: false, vertical: true)" in scopes["notes"].split("} else {\n                            checkedTopic",1)[1],"current E02 valid quote layout")
need(post.count("passage.sampleNoteSource =")==1,"one sample note source assignment")
catalog=raw["DuoReader/DuoReaderApp.swift"]
for key,title,edition in (("reader.sample.mist","雾港来信","harbor"),("reader.sample.river","长河落日","river"),("reader.sample.night","夜行手记","night"),("reader.sample.hills","纸上山河","maps")):
    row=next(l for l in catalog.splitlines() if f'Book(storageKey: "{key}", title: "{title}"' in l)
    need("text: ."+edition in row,"canonical edition "+key)
need("信封上是她自己的字。收信的地址却是一座早已停用的灯塔。" in raw["DuoReader/LibraryTexts.swift"],"actual multi-sentence row")
need(sha(record)==M["plans"][rec]["ops"][-1]["sha"],"current record unchanged")
need(set(out)<=set(M["compilerSourceInventory"]["app"]),"existing target paths")
fixture=(here/"SampleOriginalAdmissionChecks.swift").read_bytes().decode("utf-8","strict")
need(sha(fixture)==R["fixture_sha"],"future pure source fixture")
print(f'{len(raw)} exact pins; selected strict E01/E07/E02 dependencies; two narrow forward/inverse source stages, historical raw patch not compatible.')
print(f'{len(R["controls"])} positives + {len(R["forbidden"])} forbidden, {len(R["controls"])+len(R["forbidden"])} removal/injections; six unrelated graph/private/topic equivalences and callback ordering; invalid note has no source action; actual catalog mapped.')
print("Source only; pure Swift fixture supplied but not executed, no Swift, actual geometry/save, UI or native claim.")
