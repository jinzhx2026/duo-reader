#!/usr/bin/env python3
"""Read-only dependency replay. Never emits source files, modifies targets, or invokes build tools."""
import hashlib
import json
from pathlib import Path
import sys

def require(condition, message):
    if not condition:
        raise ValueError(message)
def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()
def sha(text):
    return blob(text.encode("utf-8"))
def edits(text, changes, reverse=False):
    for item in (reversed(changes) if reverse else changes):
        a, b = (item["before"], item["after"]) if isinstance(item, dict) else item
        if reverse:
            a, b = b, a
        require(bool(a) and text.count(a) == 1, "nonunique edit: " + repr(a[:70]))
        text = text.replace(a, b, 1)
    return text

def main(args):
    require(len(args) == 2, "usage: python3 verify.py manifest.json <exact-root>")
    plan = json.loads(Path(args[0]).read_bytes())
    root = Path(args[1])
    raw = {}
    for name, expected in plan["pins"].items():
        data = (root / name).read_bytes()
        require(blob(data) == expected, name + ": stock pin mismatch")
        raw[name] = data.decode("utf-8", "strict")
    def replay(start, ops, source):
        text = start
        stages = [start]
        all_steps = []
        for step in ops:
            change = json.loads(raw[step["recipe"]])
            for key in step["ptr"]:
                change = change[key]
            if "slice" in step:
                change = change[slice(*step["slice"])]
            if step.get("rebindText"):
                line = "        pdfOpenings.removeValue(forKey: key)\n"
                extra = "        textOpenings.removeValue(forKey: key)\n"
                pair = {}
                for side in ("before", "after"):
                    require(change[0][side].count(line) == 1, "invalidation anchor")
                    pair[side] = change[0][side].replace(line, line + extra, 1)
                change = [pair, change[1]]
            before = text
            text = edits(text, change)
            require(sha(text) == step["sha"], source + ": intermediate pin mismatch")
            require(edits(text, change, reverse=True) == before, source + ": step inverse")
            all_steps.append(change)
            stages.append(text)
        rev = text
        for change in reversed(all_steps):
            rev = edits(rev, change, reverse=True)
        require(rev == start, source + ": full inverse")
        return stages
    complete = {}
    for source, record in plan["plans"].items():
        complete[source] = replay(raw[source], record["ops"], source)
        target = record["target"]
        if target is not None and target != source:
            require(not (root / target).exists(), "unexpected active app helper: " + target)
        print(source, "->", target or "standalone witness only", sha(complete[source][-1]))
    for alt in plan["alternates"]:
        source = alt["source"]
        steps = replay(complete[source][alt["from"]], alt["ops"], source + " alternate")
        require(steps[-1] == complete[source][-1], source + ": different alternate final bytes")
        print(source, "alternate exact", sha(steps[-1]))
    # Stock vs intended final source membership. Never emit candidate sources.
    target_sources = {rec["target"]: complete[source][-1]
                      for source, rec in plan["plans"].items() if rec["target"] is not None}
    future_helpers = {rec["target"] for source, rec in plan["plans"].items()
                      if rec["target"] is not None and rec["target"] != source}
    actual = {
      "app": {str(f.relative_to(root)) for f in (root/"DuoReader").rglob("*.swift")} | {"Config/Inbox.swift"},
      "share": {str(f.relative_to(root)) for f in (root/"Share").rglob("*.swift")} | {"Config/Inbox.swift"},
      "uiTests": {str(f.relative_to(root)) for f in (root/"DuoReaderUITests").rglob("*.swift")}
    }
    for name, inventory in plan["compilerSourceInventory"].items():
        require(actual[name] == set(inventory) - future_helpers, name + ": stock Swift source membership")
    actual_other = {str(f.relative_to(root)) for f in (root/"DuoReader").rglob("*.metal")}
    require(actual_other == set(plan["otherCompilerSourceHashes"]["app"]), "stock Metal source membership")
    for group in ("compilerSourceHashes", "otherCompilerSourceHashes", "fixtureSourceHashes"):
        for name, hashes in plan[group].items():
            for path, expected in hashes.items():
                candidate = target_sources[path] if path in target_sources else raw[path]
                require(sha(candidate) == expected, name + ": candidate source pin " + path)
    for path, expected in plan["fixtureDriverHashes"].items():
        candidate = target_sources[path] if path in target_sources else raw[path]
        require(sha(candidate) == expected, "fixture driver pin " + path)
    print("App, Share, UITest Swift membership + app Metal and candidate compiler input hashes matched; fixture inputs/drivers hashed.")
    print(len(raw), "context pins;", sum(len(p["ops"]) for p in plan["plans"].values()), "exact forward/inverse replay steps")
    print(sum(len(a["ops"]) for a in plan["alternates"]), "alternate forward/inverse steps; exact same final bytes")
    print("SOURCE ONLY: no source files emitted, no compile, no app/signing, no UI or persistence claims.")
if __name__ == "__main__":
    main(sys.argv[1:])
