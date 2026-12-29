#!/usr/bin/env python3
"""Verify six whole-file Foundation inputs; optional fresh external staging; no Swift."""
import hashlib,json,sys
from pathlib import Path

PINS={
    "DuoReader/KnowledgeMap.swift": "5b6ac368dc28c10bb3920a035b4a8bccd64c520d",
    "DuoReader/ReadingRecord.swift": "fd912b6e91bb853492c786a1d42407eb2593cd69",
    "DuoReader/LibraryTexts.swift": "a23da62f5e8fdc6b1e89899b8347fa7d6cf6dcd4",
    "DuoReader/ReadingWindow.swift": "df8464470469fd4fa812c326450d657ce5c6f25c",
    "DuoReader/ReaderLayout.swift": "4672ad29ff316274d0978520928bb2db875239a4",
    "ci/e01-final-available-dependency-draft/manifest.json": "105db0468f8abc57fbdf2b27a6072df788eeec96",
    "ci/e01-verified-atlas-graph-adapter-draft/recipe.json": "bcdb27de1e6e9223fd7aebd621ec125584251b53",
    "ci/f05-global-focus-rerank-draft/recipe.json": "d7311789030dfda898dc854c6a1b87e984e4fbe0",
    "ci/owned-reader-note-typed-draft/recipe.json": "ec698d56f6ab064eff8a4d0a4081955183247297",
    "ci/test_reader.sh": "ed341a965c9cc110186039cee2589e7fc08dd74f"
}
OUTPUT={
    "DuoReader/KnowledgeMap.swift": "f469228bc3c89c33713e5640d4fc068603c65de2",
    "DuoReader/ReadingRecord.swift": "de6001158fc53a3df21c48c02a679da86b7518d9",
    "DuoReader/LibraryTexts.swift": "a23da62f5e8fdc6b1e89899b8347fa7d6cf6dcd4",
    "DuoReader/ReadingWindow.swift": "df8464470469fd4fa812c326450d657ce5c6f25c",
    "DuoReader/ReaderLayout.swift": "4672ad29ff316274d0978520928bb2db875239a4"
}
RECIPE="4a16b100adde37f6928153a74192bd8cd798512b"
FIXTURE="8a0f02b927a561bc8f5814fa8868fd76915e9d24"
def need(condition, detail):
    if not condition: raise ValueError(detail)
def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def read(path, expected):
    b=path.read_bytes()
    need(blob(b)==expected, "blob "+str(path))
    return b.decode("utf-8","strict")
def apply(s, edits, inverse=False):
    for e in reversed(edits) if inverse else edits:
        a,b=(e["before"],e["after"]) if isinstance(e,dict) else e
        if inverse:a,b=b,a
        need(bool(a) and s.count(a)==1, "anchor "+a[:100])
        s=s.replace(a,b,1)
    return s

def prepare(root, package):
    raw={p:read(root/p,h) for p,h in PINS.items()}
    manifest=json.loads(raw["ci/e01-final-available-dependency-draft/manifest.json"])
    fixture=read(package/"SampleOriginalAdmissionChecks.swift",FIXTURE)
    recipe=json.loads(read(package/"recipe.json",RECIPE))
    prepared={p:raw[p] for p in OUTPUT}
    for p in ("DuoReader/KnowledgeMap.swift","DuoReader/ReadingRecord.swift"):
        history=[]
        for op in manifest["plans"][p]["ops"]:
            es=json.loads(raw[op["recipe"]])
            for key in op["ptr"]: es=es[key]
            need("slice" not in op and not op.get("rebindText"),"unexpected recipe scope")
            old=prepared[p]
            prepared[p]=apply(old,es)
            need(blob(prepared[p].encode())==op["sha"] and apply(prepared[p],es,True)==old,"prior "+p)
            history+=es
        if p.endswith("KnowledgeMap.swift"):
            f=next(f for f in recipe["files"] if f["path"]==p)
            old=prepared[p]
            need(blob(old.encode())==f["input_sha"],"sample preimage")
            prepared[p]=apply(old,f["edits"])
            need(blob(prepared[p].encode())==f["output_sha"] and apply(prepared[p],f["edits"],True)==old,"sample post/inverse")
            history+=f["edits"]
        need(apply(prepared[p],history,True)==raw[p],"full inverse "+p)
    for p,s in prepared.items():
        need(blob(s.encode())==OUTPUT[p],"final "+p)
    # Actual whole-source import boundary; no declarations stripped, no stubs.
    allowed={"import Foundation","#if canImport(CoreGraphics)","import CoreGraphics","#endif"}
    for p,s in prepared.items():
        need(all(line in allowed for line in s.splitlines() if line.startswith(("import ","#if ","#endif"))),"import "+p)
        need("@main" not in s,"unexpected entry point "+p)
    need(fixture.count("@main enum SampleOriginalAdmissionChecks")==1,"fixture entry point")
    k=prepared["DuoReader/KnowledgeMap.swift"]
    record=prepared["DuoReader/ReadingRecord.swift"]
    window=prepared["DuoReader/ReadingWindow.swift"]
    layout=prepared["DuoReader/ReaderLayout.swift"]
    catalog=prepared["DuoReader/LibraryTexts.swift"]
    for s,needle in [(k,"let text: LibraryText"),(k,"var record: ReadingRecord"),
        (record,"func visit(_ window: ReadingWindow)"),(record,"struct ContinuousText"),
        (record,"struct PassageLocation"),(window,"-> TurnPickup"),(layout,"struct TurnPickup"),
        (catalog,"static let harbor = LibraryText("),(catalog,"static let river = LibraryText("),
        (catalog,"static let night = LibraryText("),(catalog,"static let maps = LibraryText(")]:
        need(needle in s,"dependency "+needle)
    # Shape-preserved spoof, no weaker admission expectation.
    need("forgedSnapshot.paragraphIDs = Array(forgedSnapshot.text.pages.indices)" in fixture and
         "unavailable(forgedSnapshot)" in fixture and
         "guard book.paragraphIDs == nil," in k and
         "book.paragraphIDs?[offset] ?? offset" in k, "sample spoof gate")
    prepared["SampleOriginalAdmissionChecks.swift"]=fixture
    return prepared

def stage(root, package, destination, inputs):
    # No app-tree writes, no overwrite, no compile/shell/network. Only a
    # separately specified fresh directory and the six verified whole files.
    destination=destination.resolve()
    for forbidden in (root.resolve(),package.resolve()):
        need(destination!=forbidden and forbidden not in destination.parents,
             "staging must be external to source/package")
    need(set(inputs)==set(OUTPUT)|{"SampleOriginalAdmissionChecks.swift"},"staging input closure")
    expected=dict(OUTPUT, **{"SampleOriginalAdmissionChecks.swift":FIXTURE})
    for p,s in inputs.items():
        need(blob(s.encode())==expected[p],"staging pre-write "+p)
    destination.mkdir(mode=0o700,parents=False,exist_ok=False)
    for p,s in inputs.items():
        file=destination/Path(p).name
        with file.open("xb") as out:
            out.write(s.encode("utf-8","strict"))
        need(blob(file.read_bytes())==expected[p],"staging read-back "+p)
    need({p.name for p in destination.iterdir()}=={Path(p).name for p in inputs},
         "unexpected staged file")
    print("SOURCE_ONLY_STAGED_EXACT=6",destination)

if __name__=="__main__":
    if len(sys.argv) not in (3,5) or (len(sys.argv)==5 and sys.argv[3]!="--stage"):
        raise SystemExit("usage: prepare_inputs.py ROOT SAMPLE_PACKAGE [--stage FRESH_EXTERNAL_DIR]")
    root,package=Path(sys.argv[1]),Path(sys.argv[2])
    inputs=prepare(root,package)
    for p,s in inputs.items(): print(blob(s.encode()),p)
    print("SOURCE_ONLY_PREPARED_IN_MEMORY=6")
    print("SOURCE_FIXTURE_SHAPE=ALIGNED; NO SWIFT EXECUTION")
    if len(sys.argv)==5: stage(root,package,Path(sys.argv[4]),inputs)
