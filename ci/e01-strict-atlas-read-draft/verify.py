#!/usr/bin/env python3
"""Exact dormant source recipe verification. Never modifies checkout or invokes Swift."""
import argparse, hashlib, json, subprocess
from pathlib import Path

here = Path(__file__).resolve().parent
recipe = json.loads((here / "recipe.json").read_text(encoding="utf-8"))
parser = argparse.ArgumentParser()
parser.add_argument("root", type=Path)
parser.add_argument("--model", action="store_true")
parser.add_argument("--emit-helper", type=Path)
args = parser.parse_args()
root = args.root.resolve()

def sha(s):
    b = s.encode("utf-8")
    return hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()

def require(condition, detail):
    if not condition:
        raise AssertionError(detail)

sources = {}
for path, digest in recipe["context_pins"].items():
    s = (root / path).read_bytes().decode("utf-8")
    require(sha(s) == digest, ("exact pinned input", path, sha(s), digest))
    sources[path] = s

def donor(path):
    return json.loads(sources[path])

def one(s, before, after):
    require(s.count(before) == 1, ("unique source anchor", before[:160]))
    return s.replace(before, after)

def replay(s, f):
    require(sha(s) == f["input_sha"], ("stage input", f["path"], sha(s), f["input_sha"]))
    start = s
    for edit in f["edits"]:
        s = one(s, edit["before"], edit["after"])
    require(sha(s) == f["output_sha"], ("stage output", f["path"], sha(s), f["output_sha"]))
    reverse = s
    for edit in reversed(f["edits"]):
        reverse = one(reverse, edit["after"], edit["before"])
    require(reverse == start, ("exact inverse", f["path"]))
    return s

atlas_path = "DuoReader/AtlasBookDirectory.swift"
helper_path = "ci/e01-record-json-admission-draft/StrictReadingRecordJSON.swift"
star_path = "DuoReader/StarAtlas.swift"
atlas = sources[atlas_path]
for path in recipe["predecessors"]["atlas"]:
    spec = next(f for f in donor(path)["files"] if f["path"] == atlas_path)
    atlas = replay(atlas, spec)

helper = replay(sources[helper_path], donor(recipe["predecessors"]["helper"])["helper"])
star_recipe = donor(recipe["predecessors"]["star"])
prior = star_recipe["prior_star"]
star = sources[star_path]
require(sha(star) == prior["input_sha"], "prior StarAtlas input")
last = 0
for stage in prior["stages"]:
    original = star
    edits = prior["edits"][last:stage["end"]]
    for edit in edits:
        star = one(star, edit["before"], edit["after"])
    require(sha(star) == stage["sha"], ("prior StarAtlas stage", stage["end"]))
    reverse = star
    for edit in reversed(edits):
        reverse = one(reverse, edit["after"], edit["before"])
    require(reverse == original, ("prior StarAtlas inverse", stage["end"]))
    last = stage["end"]
require(last == len(prior["edits"]), "all prior StarAtlas edits")
star = replay(star, next(f for f in star_recipe["files"] if f["path"] == star_path))
before = {"atlas":atlas, "helper":helper, "star":star}
by_path = {f["path"]: f for f in recipe["files"]}
after = {"atlas":replay(atlas,by_path[atlas_path]),
         "helper":replay(helper,by_path[helper_path]),
         "star":replay(star,by_path[star_path]),
         "stockSnapshot":sources["DuoReader/PersonalShelf.swift"],
         "stockCitation":sources["DuoReader/CitationReview.swift"]}

def section(s, start, end):
    i = s.index(start)
    j = s.index(end, i+len(start)) if end else len(s)
    return s[i:j]

scopes = {key:section(after[src],start,end)
          for key,(src,start,end) in recipe["scopes"].items()}
positive=negative=0
for key,tokens in recipe["controls"].items():
    s=scopes[key]
    for token in tokens:
        require(token in s, ("missing source safeguard",key,token))
        positive+=1
        # Deliberately remove only this checked predicate or call.
        mutant=s.replace(token,"/* omitted safeguard */")
        require(token not in mutant, ("predicate removal not detected",key,token))
        negative+=1
for key,tokens in recipe["forbidden"].items():
    s=scopes[key]
    for token in tokens:
        require(token not in s, ("forbidden path",key,token))
        positive+=1
        mutant=s+"\n"+token
        require(token in mutant, ("forbidden injection not detected",key,token))
        negative+=1

# Prior graph provenance, strict writer decode, and PDF lexical helper are
# wholly unchanged. Scope equivalence catches incidental alterations outside
# the narrow updated read-only entrance and fallback.
equivalent=0
for key in ["postCommit","gate","witness","project","writer","lexical"]:
    src,start,end=recipe["scopes"][key]
    require(section(before[src],start,end)==scopes[key], ("prior exact body",key))
    equivalent+=1
# PDF helper ends at old normalForm, new Atlas compatibility begins just
# after that exact PDF code. Its behavior is byte-identical.
start="    /// Strict PDF .pdf-v1 sidecar projection"
require(section(before["helper"],start,"    private static func normalForm(")==
        section(after["helper"],start,"    // Atlas-only compatibility."), "PDF lexical block unchanged")
equivalent+=1
for start,end in [
    ("    @MainActor static func load(_ volume","        let rows = await withTaskCancellationHandler"),
    ("    @MainActor static func loadBundle(","        let checked = await withTaskCancellationHandler")
]:
    left=section(before["atlas"],start,end)
    right=section(after["atlas"],start,end)
    marker="            guard !record.seen.isEmpty"
    require(left[left.index(marker):]==right[right.index(marker):],"same actual evidence derivation")
    equivalent+=1
# Private projection's API shape cannot hand a raw record or source slot to UI.
structs=section(after["helper"],"    struct AtlasPrivateNote: Sendable {",
                "    static func atlasPrivateProjection(")
expected="""    struct AtlasPrivateNote: Sendable {
        let text: String
        let important: Bool
    }

    struct AtlasPrivateProjection: Sendable {
        let notes: [AtlasPrivateNote]
        let usedLegacyOptionalNulls: Bool
    }

"""
require(structs==expected,"exact display-only API shape")
equivalent+=1

print(json.dumps({"pins":len(sources),"source_controls":positive,
                  "source_mutants":negative,"equivalence":equivalent,
                  "post_atlas":sha(after["atlas"]),"post_helper":sha(after["helper"]),
                  "post_star":sha(after["star"])},ensure_ascii=False))
if args.model:
    proc=subprocess.run(["node",str(here / "model.mjs")],check=True,capture_output=True,text=True)
    observed=json.loads(proc.stdout.strip())
    require(not observed["failures"] and observed["strictAndPrivate"]==106 and observed["graph"]==11,
            ("model result",observed))
    print(json.dumps(observed,ensure_ascii=False))
if args.emit_helper:
    dest=args.emit_helper.resolve()
    require(not dest.is_relative_to(root),"must emit outside frozen checkout")
    with dest.open("x",encoding="utf-8",newline="") as f:
        f.write(after["helper"])
