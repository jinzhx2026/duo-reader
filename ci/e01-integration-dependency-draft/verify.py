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
    for source, record in plan["plans"].items():
        text = original = raw[source]
        all_steps = []
        for step in record["ops"]:
            change = json.loads(raw[step["recipe"]])
            for key in step["ptr"]:
                change = change[key]
            if "slice" in step:
                change = change[slice(*step["slice"])]
            if step.get("rebindText"):
                # EXACT shared invalidation rebind from the previously published
                # reader-note verifier. Do not relax the unique anchor rule.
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
        rev = text
        for change in reversed(all_steps):
            rev = edits(rev, change, reverse=True)
        require(rev == original, source + ": full inverse")
        target = record["target"]
        if target is not None and target != source:
            require(not (root / target).exists(), "unexpected active app helper: " + target)
        print(source, "->", target or "standalone witness only", sha(text))
    print(len(raw), "context pins;", sum(len(p["ops"]) for p in plan["plans"].values()), "exact forward/inverse replay steps")
    print("SOURCE ONLY: no source files emitted, no compile, no app/signing, no UI or persistence claims.")
if __name__ == "__main__":
    main(sys.argv[1:])
