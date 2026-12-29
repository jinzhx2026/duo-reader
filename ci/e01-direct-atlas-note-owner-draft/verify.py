#!/usr/bin/env python3
"""Replay dormant direct Atlas owner against exact pinned predecessors. No source writes."""
import hashlib
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
R = json.loads((HERE / "recipe.json").read_bytes())

def require(ok, why):
    if not ok:
        raise ValueError(why)

def blob(text):
    raw = text.encode("utf-8", "strict")
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def pin(root, path, sha):
    raw = (root / path).read_bytes()
    text = raw.decode("utf-8", "strict")
    require(blob(text) == sha, "exact pin changed: " + path)
    return text

def apply(text, edits, reverse=False):
    for edit in reversed(edits) if reverse else edits:
        a, b = edit["before"], edit["after"]
        if reverse:
            a, b = b, a
        require(a and text.count(a) == 1, "unbound anchor: " + a[:80])
        text = text.replace(a, b, 1)
    return text

def replay(text, item):
    require(blob(text) == item["input_sha"], "input hash changed: " + item.get("path", "editor"))
    post = apply(text, item["edits"])
    require(blob(post) == item["output_sha"], "output hash changed: " + item.get("path", "editor"))
    require(apply(post, item["edits"], True) == text, "inverse differs")
    return post

def selected(text, spec):
    if "start" not in spec:
        return text
    a, b = spec["start"], spec["end"]
    require(text.count(a) == 1 and text.count(b) == 1, "scope changed: " + a)
    i = text.index(a)
    return text[i:text.index(b, i+len(a))]

def violations(scopes):
    errors = [label for name,label,needle,count in R["controls"] if scopes[name].count(needle) != count]
    errors.extend(name + ":" + term for name,term in R["forbidden"] if term in scopes[name])
    return errors

def main(argv):
    require(len(argv) in (1,2) and (len(argv)==1 or argv[1]=="--model"),
            "usage: python3 verify.py EXACT_CHECKOUT [--model]")
    stock = {name:pin(pathlib.Path(argv[0]), name, sha) for name,sha in R["context_pins"].items()}
    p = R["predecessor"]
    read, editor, coord, graph = [json.loads(stock[p[name]]) for name in ("read","editor","coordinator","graph")]
    star, library = "DuoReader/StarAtlas.swift", "DuoReader/LibraryView.swift"
    prior = read["prior_star"]
    require(blob(stock[star]) == prior["input_sha"], "prior star stock")
    staged = apply(stock[star], prior["edits"])
    require(apply(staged, prior["edits"], True) == stock[star], "prior star inverse")
    adapted = {star:staged, library:stock[library]}
    for item in read["files"]:
        adapted[item["path"]] = replay(adapted[item["path"]], item)
    v2 = replay(stock[editor["file"]], editor)
    # Verify the actual upstream typed API and presentation entry contract,
    # not a newly invented stand-in coordinator/editor.
    coord_delta = "\n".join(e["after"] for item in coord["files"] for e in item["edits"])
    graph_delta = "\n".join(e["after"] for item in graph["files"] for e in item["edits"])
    upstream = [
        (coord_delta, "func beginVerifiedAtlasNote(at address: PageAddress, requestedSubject: String?) async throws -> VerifiedNoteOpening"),
        (coord_delta, "func endVerifiedAtlasNote(_ ticket: VerifiedNoteTicket)"),
        (coord_delta, "func submitVerifiedAtlasNote(_ ticket: VerifiedNoteTicket, intent: VerifiedNoteIntent) async -> VerifiedNoteOutcome"),
        (coord_delta, "case committed(VerifiedAtlasBundle)"),
        (coord_delta, "case reconciliationRequired"),
        (graph_delta, "func matches(_ hits: [KnowledgeMap.Passage], topic: String,"),
        (graph_delta, "let unavailablePrivateBooks: [String]"),
        (graph_delta, "let verifiedRow: VerifiedRow?"),
        (v2, "if firstRetirement { onRetired(id, retirementStatus) }"),
        (v2, "onSettled(id, result)"),
        (v2, "onClose(id)"),
        (v2, "pending.cancel()"),
        (v2, "retired = true"),
        (v2, "func disappear()"),
        (v2, "func finish(from appearance: UUID?)"),
        (stock["project.yml"], "path: DuoReader"),
    ]
    for source, term in upstream:
        require(term in source, "upstream fact missing: " + term)
    for item in R["files"]:
        adapted[item["path"]] = replay(adapted[item["path"]], item)
    scopes = {name:selected(adapted[spec["file"]], spec) for name,spec in R["scopes"].items()}
    require(not violations(scopes), "post-image controls failed: " + repr(violations(scopes)))
    mutations = 0
    for name, label, term, count in R["controls"]:
        require(count > 0, "positive expected")
        mutant = dict(scopes)
        mutant[name] = mutant[name].replace(term, "", 1)
        require(label in violations(mutant), "missed positive removal: " + label)
        mutations += 1
    for name,term in R["forbidden"]:
        mutant = dict(scopes)
        mutant[name] += "\n" + term
        require(name + ":" + term in violations(mutant), "missed forbidden insertion")
        mutations += 1
    controls = len(R["controls"]) + len(R["forbidden"]) + len(upstream)
    print(f"{len(stock)} exact pins; 6 forward/inverse replays (prior star, 2 read, editor, 2 direct); {controls} source/upstream controls; {mutations} hostile mutants rejected")
    if len(argv) == 2:
        subprocess.run([sys.executable, str(HERE / "model.py")], check=True)
    print("Dormant source only; no Swift/Xcode/UI execution.")

if __name__ == "__main__":
    main(sys.argv[1:])
