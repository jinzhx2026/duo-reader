#!/usr/bin/env python3
"""Replay exact dormant Swift source recipe in memory; do not modify a checkout."""
import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
RECIPE = json.loads((HERE / "recipe.json").read_text(encoding="utf-8"))

def fail(message):
    raise ValueError(message)

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()

def read_pinned(root, path, expected):
    raw = (root / path).read_bytes()
    if git_blob(raw) != expected:
        fail(f"{path}: exact input blob changed")
    return raw.decode("utf-8", errors="strict")

def replace_once(text, before, after):
    if text.count(before) != 1:
        fail("non-unique or missing recipe anchor")
    return text.replace(before, after, 1)

def replay(root):
    for name, sha in RECIPE["context_pins"].items():
        read_pinned(root, name, sha)
    originals = {}
    candidates = {}
    for entry in RECIPE["files"]:
        name = entry["path"]
        old = read_pinned(root, name, entry["input_sha"])
        new = old
        for edit in entry["edits"]:
            new = replace_once(new, edit["before"], edit["after"])
        if git_blob(new.encode("utf-8")) != entry["output_sha"]:
            fail(f"{name}: output blob differs")
        reversed_text = new
        for edit in reversed(entry["edits"]):
            reversed_text = replace_once(reversed_text, edit["after"], edit["before"])
        if reversed_text != old:
            fail(f"{name}: inverse recipe differs")
        originals[name], candidates[name] = old, new
    return originals, candidates

def between(text, begin, end):
    if text.count(begin) != 1 or text.count(end) != 1:
        fail("scope anchors changed")
    start = text.index(begin)
    stop = text.index(end, start + len(begin))
    return text[start:stop]

def scopes_of(orig, candidate):
    atlas = "DuoReader/AtlasBookDirectory.swift"
    old, new = orig[atlas], candidate[atlas]
    legacy = "// Only a local import"
    ui = "\n}\n\nstruct AtlasBookDirectory"
    loader = "\n\n    // Dormant canonical path."
    if between(old, legacy, ui) != between(new, legacy, loader):
        fail("compatibility load path changed")
    if old[old.index("struct AtlasBookDirectory: View"):] != new[new.index("struct AtlasBookDirectory: View"):]:
        fail("existing SwiftUI caller changed")
    return {
        "projection": between(new, "// Read-only stage:", legacy),
        "loader": between(new, loader, ui),
        "store": candidate["DuoReader/CollectionStore.swift"]
    }

def invalid_controls(scopes):
    return {c["name"] for c in RECIPE["source_controls"]
            if scopes[c["scope"]].count(c["required"]) != 1}

def disallowed_calls(scopes):
    return {f for f in RECIPE["forbidden_read_only_calls"]
            if f in scopes["loader"] or f in scopes["projection"]}

def test_scopes(scopes):
    if invalid_controls(scopes):
        fail(f"missing/duplicate source predicates: {invalid_controls(scopes)}")
    if disallowed_calls(scopes):
        fail("unexpected write/open call in read-only stage")
    killed = 0
    for c in RECIPE["source_controls"]:
        mutant = dict(scopes)
        mutant[c["scope"]] = replace_once(mutant[c["scope"]], c["required"], c["rejected"])
        if c["name"] not in invalid_controls(mutant):
            fail(f"predicate mutation survived: {c['name']}")
        killed += 1
    for call in RECIPE["forbidden_read_only_calls"]:
        mutant = dict(scopes)
        mutant["loader"] += "\n" + call
        if call not in disallowed_calls(mutant):
            fail(f"write-call mutation survived: {call}")
        killed += 1
    return killed

def main():
    if len(sys.argv) != 2:
        fail("usage: python3 verify.py <exact checkout root>")
    originals, candidates = replay(pathlib.Path(sys.argv[1]))
    scopes = scopes_of(originals, candidates)
    killed = test_scopes(scopes)
    print(f"{len(RECIPE['files'])} exact forward/inverse source replays; "
          f"{len(RECIPE['context_pins'])} unchanged context blob pins; "
          f"{len(RECIPE['source_controls'])} exact positive source predicates; "
          f"{killed} deliberate source mutants rejected.")
    print("Source-only. No Swift compile, UI, native write, or cold durability claim.")

if __name__ == "__main__":
    main()
