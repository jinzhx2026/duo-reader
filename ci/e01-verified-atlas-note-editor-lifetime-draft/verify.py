#!/usr/bin/env python3
"""Replay the exact dormant editor graft in memory; no checkout writes."""
import hashlib
import json
import pathlib
import re
import sys
import subprocess

HERE = pathlib.Path(__file__).resolve().parent
R = json.loads((HERE / "recipe.json").read_text(encoding="utf-8"))

def expect(condition, message):
    if not condition:
        raise ValueError(message)

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def pinned(root, path, sha):
    raw = (root / path).read_bytes()
    expect(blob(raw) == sha, f"{path}: pin changed")
    return raw.decode("utf-8", errors="strict")

def one(source, before, after):
    expect(source.count(before) == 1, f"nonunique edit anchor: {before[:80]!r}")
    return source.replace(before, after, 1)

def violations(source):
    out = [name for name, marker, count in R["controls"] if source.count(marker) != count]
    out += ["forbidden " + field for field in R["forbidden"] if field in source]
    return out

def invariants(old, source):
    receive = source[source.index("        private func receive("):source.index("\n    @ObservedObject")]
    def ax(s):
        return re.findall(r'\.accessibilityIdentifier\("([^"]+)"\)', s)
    def outcomes(s):
        return s.split("    enum Outcome: Equatable {", 1)[1].split("    typealias Submit", 1)[0]
    checks = [
        ("no reset of submitted latch", source.count("submitted = false") == 1),
        ("no reset of retired latch", source.count("retired = false") == 1),
        ("no reset of closed latch", source.count("closeRequested = false") == 1),
        ("no reset of cancellation latch", source.count("cancellationSent = false") == 1),
        ("one exact submit call", source.count("await submit(intent)") == 1),
        ("one exact settlement callback", source.count("onSettled(id, result)") == 1),
        ("one exact cancel call", source.count("pending.cancel()") == 1),
        ("draft fields untouched on settlement", re.search(r"\b(?:text|important)\s*=", receive) is None),
        ("settlement precedes visible auto-close", receive.index("onSettled(id, result)") <
         receive.index("if result == .committed, !retired")),
        ("all V1 accessibility identifiers unchanged and ordered", ax(old) == ax(source)),
        ("same typed Outcome domain declarations", outcomes(old) == outcomes(source)),
    ]
    for name, passed in checks:
        expect(passed, name)
    return len(checks)

def main():
    expect(len(sys.argv) in (2,3), "usage: verify.py <frozen checkout root> [--model]")
    expect(len(sys.argv) == 2 or sys.argv[2] == "--model", "unknown argument")
    root = pathlib.Path(sys.argv[1])
    stock = {path:pinned(root,path,sha) for path,sha in R["context_pins"].items()}
    old = stock[R["file"]]
    expect(blob(old.encode("utf-8")) == R["input_sha"], "input changed")
    source = old
    for edit in R["edits"]:
        source = one(source, edit["before"], edit["after"])
    expect(blob(source.encode("utf-8")) == R["output_sha"], "post blob changed")
    restored = source
    for edit in reversed(R["edits"]):
        restored = one(restored, edit["after"], edit["before"])
    expect(restored == old, "inverse source differs")
    expect(not violations(source), "source violations: " + str(violations(source)))
    killed = 0
    for name, marker, _ in R["controls"]:
        mutant = source.replace(marker, "/* predicate removed */", 1)
        expect(name in violations(mutant), "predicate removal survived: " + name)
        killed += 1
    for marker in R["forbidden"]:
        mutant = source + "\n" + marker
        expect("forbidden " + marker in violations(mutant), "forbidden injected mutant survived: " + marker)
        killed += 1
    equalities = invariants(old, source)
    print(f"{len(stock)} exact context pins; one forward/inverse editor recipe; "
          f"{len(R['controls'])} source predicates, {killed} deliberate source mutants rejected; "
          f"{equalities} additional source invariants.")
    if len(sys.argv) == 3:
        subprocess.run(["node",str(HERE / "model.mjs")], check=True)
    print("Source/model only; no SwiftUI compilation, UI lifecycle, actual coordinator, or native evidence.")

if __name__ == "__main__":
    main()
