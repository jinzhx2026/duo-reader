#!/usr/bin/env python3
"""Reconstruct exact dormant opening/motion policy; never modify checkout."""
import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
R = json.loads((HERE / "recipe.json").read_text(encoding="utf-8"))

def require(ok, message):
    if not ok:
        raise ValueError(message)

def blob(data):
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def one(source, old, new):
    require(bool(old) and source.count(old) == 1, "nonunique edit: " + old[:100])
    return source.replace(old, new, 1)

def apply(source, edits, reverse=False):
    for edit in (reversed(edits) if reverse else edits):
        old, new = (edit["after"], edit["before"]) if reverse else (edit["before"], edit["after"])
        source = one(source, old, new)
    return source

def between(source, first, last):
    require(source.count(first) == 1, "scope start: " + first[:100])
    i = source.index(first)
    require(source.find(last, i + len(first)) >= 0, "scope end: " + last[:100])
    return source[i:source.index(last, i + len(first))]

def equal(name, old, new):
    require(old == new, name + " changed")

def compare_unchanged(old, new):
    cover = "    private func cover(bookW: CGFloat"
    equal("cover and rest of ShelfView", old[old.index(cover):], new[new.index(cover):])
    initial = "            #if targetEnvironment(simulator)\n            ContinuousReader.openingEvidence = \"\""
    equal("record preparation", between(old, initial, "        }\n    }\n\n    private func ceremony"),
          between(new, initial, "            if !looping { openingPrepared = true }"))
    timeline = "            let t = looping ? raw.truncatingRemainder(dividingBy: 3.4) : raw"
    equal("normal timeline math", between(old, timeline, "            GeometryReader { geo in"),
          between(new, timeline, "            GeometryReader { geo in"))
    preview = "        let flow = flowCache.resolve(book, record: record, viewport: viewport, insets: insets)"
    equal("common actual preview constructor", between(old, preview, "        return ZStack {\n            paper"),
          between(new, preview, "        if stationary {\n            paper"))
    old_geometry = between(old, "        return ZStack {\n            paper",
                           "    }\n\n    private func cover(bookW: CGFloat").replace("        return ZStack {", "        ZStack {", 1)
    new_geometry = between(new, "            ZStack {\n                paper",
                           "        }\n    }\n\n    private func cover(bookW: CGFloat")
    equal("normal leaves geometry", old_geometry,
          "\n".join(line[4:] if line.startswith("    ") else line for line in new_geometry.split("\n")))

def violations(parts):
    missing = [name for scope, name, needle, count in R["source_controls"]
               if parts[scope].count(needle) != count]
    missing += [scope + "/" + needle for scope, needle in R["forbidden"] if needle in parts[scope]]
    return missing

def run(root):
    stock = {}
    for name, sha in R["context_pins"].items():
        raw = (root / name).read_bytes()
        require(blob(raw) == sha, "context blob mismatch: " + name)
        stock[name] = raw.decode("utf-8", "strict")
    old = stock[R["file"]]
    require(blob(old) == R["input_sha"], "wrong input")
    new = apply(old, R["edits"])
    require(blob(new) == R["output_sha"], "postimage differs")
    require(apply(new, R["edits"], True) == old, "inverse mismatch")
    compare_unchanged(old, new)
    a06 = json.loads(stock[R["prior_a06_recipe"]])["sources"][R["file"]]
    require(a06["stock"] == R["input_sha"], "prior A06 input differs")
    previous_edits = [{"before": a, "after": b} for a, b in a06["replacements"]]
    previous = apply(old, previous_edits)
    require(blob(previous) == a06["post"], "prior A06 postimage differs")
    require(apply(previous, previous_edits, True) == old, "prior A06 inverse mismatch")
    both1 = apply(new, previous_edits)
    both2 = apply(previous, R["edits"])
    require(both1 == both2 and blob(both1) == R["combined_a06_sha"], "combined composition differs")
    require(apply(apply(both1, previous_edits, True), R["edits"], True) == old, "combined inverse one")
    require(apply(apply(both2, R["edits"], True), previous_edits, True) == old, "combined inverse two")
    parts = {name: between(new, *bounds) for name, bounds in R["scopes"].items()}
    require(not violations(parts), "missing predicates: " + str(violations(parts)))
    rejected = 0
    for scope, name, needle, _ in R["source_controls"]:
        mutant = dict(parts)
        mutant[scope] = mutant[scope].replace(needle, "/* deliberately removed */", 1)
        require(name in violations(mutant), "predicate mutation survived: " + name)
        rejected += 1
    for scope, needle in R["forbidden"]:
        mutant = dict(parts)
        mutant[scope] += "\n" + needle
        require(scope + "/" + needle in violations(mutant), "forbidden mutation survived: " + needle)
        rejected += 1
    combined_parts = {name: between(both1, *bounds) for name, bounds in R["scopes"].items()}
    require(not violations(combined_parts), "combined predicate changed")
    print(f"{len(stock)} exact context pins; one exact forward/inverse source; prior A06 both orders and inverse; 5 stock equivalences.")
    print(f"{len(R['source_controls'])} source predicates; {rejected} deliberate mutants rejected.")
    print("Source only: no Swift compiler, real accessibility settings, lifecycle, optical or physical result.")

if __name__ == "__main__":
    require(len(sys.argv) == 2, "usage: verify.py <frozen checkout>")
    run(pathlib.Path(sys.argv[1]))
