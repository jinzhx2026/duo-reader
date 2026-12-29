#!/usr/bin/env python3
"""Exact source-only A08 save admission host input prep; no compiler."""
import hashlib,json,sys
from pathlib import Path
PINS={
    "DuoReader/ReaderScreen.swift": "407216f2160bffe7c68f966f095d2d1c977b1992",
    "DuoReader/ReadingRecord.swift": "fd912b6e91bb853492c786a1d42407eb2593cd69",
    "DuoReader/LibraryTexts.swift": "a23da62f5e8fdc6b1e89899b8347fa7d6cf6dcd4",
    "DuoReader/ReadingWindow.swift": "df8464470469fd4fa812c326450d657ce5c6f25c",
    "DuoReader/ReaderLayout.swift": "4672ad29ff316274d0978520928bb2db875239a4",
    "ci/e01-final-available-dependency-draft/manifest.json": "105db0468f8abc57fbdf2b27a6072df788eeec96",
    "ci/e07-audio-typed-delta-draft/manifest.json": "179d8a2f2d4cc80d60ce7a66d3747f5b6707b65b",
    "ci/a06-auto-flow-points-draft/recipe.json": "302ba027d223c9798f286d6ac51a3f249c8f0324",
    "ci/owned-reader-note-typed-draft/recipe.json": "ec698d56f6ab064eff8a4d0a4081955183247297",
    "ci/lamp-turn-ack-draft/recipe.json": "7ec316b37982135f1afb3131fc3ec71203f09221",
    "ci/a08-stale-quote-draft/StaleCuratedNoteTests.swift": "b60bd0b15d4a1b5cbae3ce659684afb8afb43c13"
}
A08_RECIPE="51d141c4fa5d0893e06cbe5ec38760ba520cd373"
HELPER="d23e59f9dcab63f3061ad03221403685be59cfbb"
FIXTURE="1797a79b034ef2c6de13308a6334b15da96afbad"
READER_POST="16d44ce2fbc9e0a6efd45020678424eba004e7b5"
RECORD_POST="de6001158fc53a3df21c48c02a679da86b7518d9"
def need(x,m):
    if not x: raise ValueError(m)
def blob(b): return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def sha(s):return blob(s.encode("utf-8","strict"))
def read(path,digest):
    b=path.read_bytes()
    need(blob(b)==digest,"pin "+str(path))
    return b.decode("utf-8","strict")
def edit(s,es,rev=False):
    for e in reversed(es) if rev else es:
        a,b=(e["before"],e["after"]) if isinstance(e,dict) else e
        if rev:a,b=b,a
        need(bool(a) and s.count(a)==1,"anchor "+a[:100])
        s=s.replace(a,b,1)
    return s
def apply(s,es,expected):
    out=edit(s,es)
    need(sha(out)==expected and edit(out,es,True)==s,"stage/inverse "+expected)
    return out
def prepare(root,package,fixture_folder):
    raw={p:read(root/p,h) for p,h in PINS.items()}
    R=json.loads(read(package/"recipe.json",A08_RECIPE))
    M=json.loads(raw["ci/e01-final-available-dependency-draft/manifest.json"])
    D=json.loads(raw["ci/e07-audio-typed-delta-draft/manifest.json"])
    fixture=read(fixture_folder/"CuratedNoteSaveAdmissionChecks.swift",FIXTURE)
    r="DuoReader/ReaderScreen.swift";rec="DuoReader/ReadingRecord.swift"
    composed={}
    for p in (r,rec):
        s=raw[p];history=[]
        for op in M["plans"][p]["ops"]:
            es=json.loads(raw[op["recipe"]])
            for key in op["ptr"]:es=es[key]
            need("slice" not in op and not op.get("rebindText"),"unexpected source scope")
            s=apply(s,es,op["sha"]);history+=es
        if p==r:
            repair=json.loads(raw[D["recipes"]["repair"]])
            for recipe in (repair,R):
                f=next(f for f in recipe["files"] if f["path"]==p)
                need(sha(s)==f["input_sha"],"reader input "+p)
                s=apply(s,f["edits"],f["output_sha"]);history+=f["edits"]
        need(edit(s,history,True)==raw[p],"full inverse "+p)
        composed[p]=s
    need(sha(composed[r])==READER_POST and sha(composed[rec])==RECORD_POST,"final sources")
    reader=composed[r]
    begin="struct CuratedNoteQuote {"
    end="\n\nstruct ReaderScreen: View"
    need(reader.count(begin)==1 and reader.count(end)==1,"unique helper boundary")
    start=reader.index(begin);stop=reader.index(end,start)
    extracted="import Foundation\n\n"+reader[start:stop]+"\n"
    need(sha(extracted)==HELPER,"full exact helper extraction")
    for needle in ("static func canSave(", "static func sameNote(", "func annotation("):
        need(extracted.count(needle)==1,"method "+needle)
    compiled={"CuratedNoteQuote.swift":extracted,"ReadingRecord.swift":composed[rec],
              **{Path(p).name:raw[p] for p in ("DuoReader/LibraryTexts.swift","DuoReader/ReadingWindow.swift","DuoReader/ReaderLayout.swift")},
              "CuratedNoteSaveAdmissionChecks.swift":fixture}
    expected={"CuratedNoteQuote.swift":HELPER,"ReadingRecord.swift":RECORD_POST,
              **{Path(p).name:PINS[p] for p in ("DuoReader/LibraryTexts.swift","DuoReader/ReadingWindow.swift","DuoReader/ReaderLayout.swift")},
              "CuratedNoteSaveAdmissionChecks.swift":FIXTURE}
    need(set(compiled)==set(expected) and all(sha(s)==expected[p] for p,s in compiled.items()),"six inputs")
    for p,s in compiled.items():
        need(not any(x in s for x in ("import SwiftUI","import UIKit","import CoreText","import Metal")),"Apple-only input "+p)
        need(s.count("@main")== (1 if p.endswith("Checks.swift") else 0),"entrypoint "+p)
    need("TurnPickup" in compiled["ReadingWindow.swift"] and "struct TurnPickup" in compiled["ReaderLayout.swift"],"actual transitive dependency")
    need("旧标签" in fixture and "equivalentQuote == captured" in fixture and "equivalentText == captured" in fixture and
         "CuratedNoteQuote.canSave(otherBytes, in: page, prior: captured)" in fixture and
         "retained.capturedRevision == \"synthetic-old\"" in fixture and "changed.capturedRevision == nil" in fixture,
         "new fixture coverage")
    return compiled,expected
def stage(root,package,fixture_dir,destination,inputs,expected):
    destination=destination.resolve()
    for forbidden in (root.resolve(),package.resolve(),fixture_dir.resolve()):
        need(destination!=forbidden and forbidden not in destination.parents,"fresh external stage")
    need(set(inputs)==set(expected) and all(sha(s)==expected[p] for p,s in inputs.items()),"stage input pins")
    destination.mkdir(mode=0o700,parents=False,exist_ok=False)
    for name,s in inputs.items():
        file=destination/name
        with file.open("xb") as f:f.write(s.encode("utf-8","strict"))
        need(blob(file.read_bytes())==expected[name],"read-back "+name)
    need({p.name for p in destination.iterdir()}==set(expected),"stage inventory")
    print("A08_SOURCE_ONLY_STAGED_EXACT=6",destination)
if __name__=="__main__":
    if len(sys.argv) not in (3,5) or (len(sys.argv)==5 and sys.argv[3]!="--stage"):
        raise SystemExit("usage: prepare_inputs.py ROOT A08_PACKAGE [--stage FRESH_EXTERNAL_DIR]")
    root,package=Path(sys.argv[1]),Path(sys.argv[2]);fixture_dir=Path(__file__).resolve().parent
    inputs,expected=prepare(root,package,fixture_dir)
    for p,s in inputs.items():print(sha(s),p)
    print("A08_SOURCE_ONLY_PREPARED_IN_MEMORY=6; NO SWIFT EXECUTION")
    if len(sys.argv)==5:stage(root,package,fixture_dir,Path(sys.argv[4]),inputs,expected)
