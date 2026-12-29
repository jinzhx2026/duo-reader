#!/usr/bin/env python3
"""Replay dormant PDF writer wrappers exactly; no checkout or runtime changes."""
import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
R = json.loads((HERE / "recipe.json").read_text(encoding="utf-8"))

def require(ok, what):
    if not ok:
        raise ValueError(what)

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def read(root, path, sha):
    data = (root / path).read_bytes()
    require(blob(data) == sha, f"input blob changed: {path}")
    return data.decode("utf-8", errors="strict")

def one(text, old, new):
    require(text.count(old) == 1, "missing/nonunique edit anchor")
    return text.replace(old, new, 1)

def scoped(text, bounds):
    begin, end = bounds
    require(text.count(begin) == 1, "scope start changed")
    i = text.index(begin)
    require(text.count(end, i + len(begin)) == 1, "scope end changed")
    return text[i:text.index(end, i + len(begin))]

def absent(scopes):
    return {name for scope, name, term in R["source_controls"]
            if scopes[scope].count(term) != 1}

def forbidden(scopes):
    return {(scope, term) for scope, terms in R["forbidden"].items()
            for term in terms if term in scopes[scope]}

def run(root):
    contexts = {path: read(root, path, sha) for path, sha in R["context_pins"].items()}
    change = R["files"][0]
    old = read(root, change["path"], change["input_sha"])
    new = old
    for edit in change["edits"]:
        new = one(new, edit["before"], edit["after"])
    require(blob(new.encode("utf-8")) == change["output_sha"], "output blob changed")
    # The prior core must remain exactly as published; changes are only wrappers
    # and manifest/purge transition gates.
    core = contexts["ci/e01-imported-record-authority-draft/ImportedRecordAuthority.swift"]
    require(core.startswith("import Foundation\n\n"), "core header changed")
    require(new.count(core.removeprefix("import Foundation\n\n").rstrip()) == 1,
            "authority core was altered")
    rest = new
    for edit in reversed(change["edits"]):
        rest = one(rest, edit["after"], edit["before"])
    require(rest == old, "inverse mismatch")
    scopes = {name: scoped(new, bounds) for name, bounds in R["scopes"].items()}
    require(not absent(scopes), f"missing/nonunique predicates: {absent(scopes)}")
    require(not forbidden(scopes), "forbidden stock/by-pass write in typed wrappers")
    killed = 0
    for scope, name, term in R["source_controls"]:
        mutant = dict(scopes)
        mutant[scope] = one(scopes[scope], term, "/* deliberate predicate removal */")
        require(name in absent(mutant), f"mutant survived: {name}")
        killed += 1
    injected = 0
    for scope, terms in R["forbidden"].items():
        for term in terms:
            mutant = dict(scopes)
            mutant[scope] += "\n" + term
            require((scope, term) in forbidden(mutant), f"forbidden mutation survived: {scope}/{term}")
            injected += 1
    print(f"1 exact forward/inverse candidate; {len(contexts)} unchanged context pins; "
          f"{len(R['source_controls'])} positive predicates; {killed} predicate removals and "
          f"{injected} injected forbidden-call mutants rejected.")
    print("Source-only: no Swift, PDFKit, native UI, atomic or durable pair result.")

if __name__ == "__main__":
    require(len(sys.argv) == 2, "usage: python3 verify.py <frozen checkout root>")
    run(pathlib.Path(sys.argv[1]))
