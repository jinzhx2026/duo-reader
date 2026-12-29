#!/usr/bin/env python3
"""Exact dormant current A08 curated note source rebind; source-only."""
import hashlib,json,re,sys
from pathlib import Path
here=Path(__file__).resolve().parent
root=Path(sys.argv[1])
R=json.loads((here/"recipe.json").read_bytes())
def need(v,m):
    if not v: raise ValueError(m)
def sha(s):
    b=s.encode("utf-8","strict")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
raw={}
for p,h in R["context_pins"].items():
    s=(root/p).read_bytes().decode("utf-8","strict")
    need(sha(s)==h,"pin "+p);raw[p]=s
def edit(s,es,rev=False):
    for e in reversed(es) if rev else es:
        a,b=(e["before"],e["after"]) if isinstance(e,dict) else e
        if rev:a,b=b,a
        need(bool(a) and s.count(a)==1,"anchor "+a[:100])
        s=s.replace(a,b,1)
    return s
def checked(s,f):
    need(sha(s)==f["input_sha"],"input "+f["path"])
    out=edit(s,f["edits"])
    need(sha(out)==f["output_sha"] and edit(out,f["edits"],True)==s,"post/inverse "+f["path"])
    return out
def file(recipe,path): return next(f for f in recipe["files"] if f["path"]==path)
M=json.loads(raw[R["baseline_manifest"]]);D=json.loads(raw[R["audio_delta_manifest"]])
def prior(path):
    s=raw[path];history=[]
    for op in M["plans"][path]["ops"]:
        es=json.loads(raw[op["recipe"]])
        for key in op["ptr"]:es=es[key]
        need("slice" not in op and not op.get("rebindText"),"unexpected source scope")
        post=edit(s,es)
        need(sha(post)==op["sha"] and edit(post,es,True)==s,"prior "+path)
        history+=es;s=post
    need(edit(s,history,True)==raw[path],"full inverse "+path)
    return s
r="DuoReader/ReaderScreen.swift";n="DuoReader/ReadingNote.swift";record="DuoReader/ReadingRecord.swift"
reader=prior(r);note=prior(n);rec=prior(record)
reader=checked(reader,file(json.loads(raw[D["recipes"]["repair"]]),r))
note=checked(note,file(json.loads(raw[R["b12_recipe"]]),n))
layout=json.loads(raw[R["layout_recipe"]])
# The layout recipe independently proves its B12-composed postimage; its
# standalone input SHA is the earlier typed note, not B12 output.
lf=file(layout,n);old=note;note=edit(note,lf["edits"])
need(edit(note,lf["edits"],True)==old and sha(note)==file(R,n)["input_sha"],"B12+layout combined")
out={r:checked(reader,file(R,r)),n:checked(note,file(R,n))}
reader2=out[r];note2=out[n]
scopes={"helper":reader2.split("// Curated reader note source selection",1)[1].split("struct ReaderScreen: View",1)[0],
        "editor":reader2.split("    private func editor(_ anchor:",1)[1].split("    private func returnToShelf()",1)[0],
        "note":note2.split("/// Dormant imported",1)[0]}
count=forbidden=0
for k,ts in R["controls"].items():
    for t in ts:
        need(t in scopes[k] and t not in scopes[k].replace(t,""),"source/removal "+k+" "+t);count+=1
for k,ts in R["forbidden"].items():
    for t in ts:
        need(t not in scopes[k] and t in scopes[k]+t,"forbidden/injection "+k+" "+t);forbidden+=1
need(reader.split("struct ReaderScreen: View",1)[1].split("    private func editor(",1)[0]==
     reader2.split("struct ReaderScreen: View",1)[1].split("    private func editor(",1)[0],"actual reader body/audio/preview unchanged")
need(reader.split("    private func returnToShelf()",1)[1]==reader2.split("    private func returnToShelf()",1)[1],"actual actions/navigation unchanged")
need(note.split("/// Dormant imported",1)[1]==note2.split("/// Dormant imported",1)[1],"owned typed and B12 suffix byte identical")
need(scopes["editor"].index("CuratedNoteQuote.canSave")<scopes["editor"].index("record.annotate(index"),"save admission before write")
need("passage?.annotation?.quote" in reader.split("    private func editor(",1)[1].split("    private func returnToShelf()",1)[0],"concrete old bypass absent")
need("if sourceUnavailable {" in scopes["note"] and scopes["note"].index('note-source-unavailable')<scopes["note"].index('Text(passage).font'),"unavailable source is alternate display")
need("record.annotate" not in scopes["helper"] and sha(rec)==M["plans"][record]["ops"][-1]["sha"],"no storage changes")
# Existing A07 raw hunk contexts on both exact selected ReaderScreen sources.
patch=raw["ci/a07-progress-preview-draft/progress-preview-after-third-batch.patch"].split("diff --git a/DuoReader/ReaderScreen.swift",1)[1]
hunks=["".join(l[1:]+"\n" for l in h.split("\n") if l[:1] in (" ","-")) for h in re.split(r"^@@[^\n]*\n",patch,flags=re.M)[1:]]
need(len(hunks)==5 and [reader.count(h) for h in hunks]==[0,1,1,1,1] and
     [reader2.count(h) for h in hunks]==[0,1,1,1,1],"A07 existing exact-context overlap")
# Actual bundled pages, not fabricated source. UTF-8 exact existence only;
# JS model independently checks grapheme boundaries, not Swift execution.
s=raw["DuoReader/LibraryTexts.swift"].split("    static let harbor = LibraryText(",1)[1].split("    static let river",1)[0].split("pages: [",1)[1]
pages=[json.loads(x.strip()) for x in re.findall(r'^            "(?:[^"\\]|\\.)+"',s,re.M)]
P=R["actual_projection"]
need(len(pages)==P["pages"] and P["foreign"].encode() in pages[1].encode() and
     P["foreign"].encode() not in pages[0].encode() and
     P["first"].encode() in pages[0].encode() and P["full"].encode() in pages[0].encode(),"actual Harbor foreign/current quote")
need(R["unchanged_old_fixture_sha"]==sha(raw["ci/a08-stale-quote-draft/StaleCuratedNoteTests.swift"]),"old fixture same")
sample=json.loads(raw[R["sample_recipe"]])
need(any(x["path"]=="DuoReader/KnowledgeMap.swift" and x["output_sha"]=="f469228bc3c89c33713e5640d4fc068603c65de2" for x in sample["files"]),"prior sample graph")
print(f'{len(raw)} pins, selected old stages and two exact forward/inverse source posts, {count} positive + {forbidden} forbidden source mutations, actual old bypass and valid Harbor row, no A07/owned/B12 changes.')
print("Source only. No Swift/native or test activation.")
