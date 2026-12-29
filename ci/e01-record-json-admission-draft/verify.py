#!/usr/bin/env python3
"""Reconstruct dormant authority graft and exact source controls; no checkout writes."""
import hashlib
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
RECIPE = json.loads((HERE / "recipe.json").read_bytes())

def expect(condition, message):
    if not condition:
        raise ValueError(message)

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def pinned(root, path, sha):
    raw = (root / path).read_bytes()
    expect(blob(raw) == sha, f"{path}: pin changed")
    return raw.decode("utf-8", errors="strict")

def patch_once(text, before, after):
    expect(bool(before) and text.count(before) == 1, "nonunique recipe anchor")
    return text.replace(before, after, 1)

def controls(text, checks):
    for name, needle, expected in checks:
        expect(text.count(needle) == expected, f"{name}: exact source control changed")
        mutant = text.replace(needle, "SOURCE_CONTROL_REMOVED", 1)
        expect(mutant.count(needle) != expected, f"{name}: deliberate source mutant survived")
    return len(checks)

def main(argv):
    expect(len(argv) in (1, 2), "usage: verify.py <frozen checkout> [--model]")
    root = pathlib.Path(argv[0])
    expect(len(argv) == 1 or argv[1] == "--model", "unknown argument")
    stock = {name:pinned(root,name,sha) for name,sha in RECIPE["context_pins"].items()}
    package = {name:pinned(HERE,name,sha) for name,sha in RECIPE["files"].items()}
    spec = RECIPE["authority"]
    old = pinned(root, spec["path"], spec["input_sha"])
    candidate = old
    for edit in spec["edits"]:
        candidate = patch_once(candidate, edit["before"], edit["after"])
    expect(blob(candidate.encode("utf-8")) == spec["output_sha"], "exact authority output changed")
    reverted = candidate
    for edit in reversed(spec["edits"]):
        reverted = patch_once(reverted, edit["after"], edit["before"])
    expect(reverted == old, "authority inverse differs")
    helper = package["StrictReadingRecordJSON.swift"]
    positive = controls(helper, RECIPE["source_controls"]) + controls(candidate, RECIPE["authority_controls"])
    expect("private func canonical(" not in candidate and "JSONSerialization." not in candidate and
           "JSONSerialization." not in helper, "dictionary canonicalizer survived")
    expect(candidate.index("_ = try StrictReadingRecordJSON.readingRecord(from: encoded)") <
           candidate.index("guard matches(before.version, now)") <
           candidate.index("store.set(encoded, forKey: session.key)"), "preflight/compare/write order changed")
    expect(candidate.count("store.set(encoded, forKey: session.key)") == old.count("store.set(encoded, forKey: session.key)") == 1,
           "new write path")
    fixtures = {f["name"]:f for f in json.loads(package["fixtures.json"])}
    expect(fixtures["repository-oldest"]["raw"] in stock["ci/KnowledgeTests.swift"], "oldest source fixture changed")
    expect(fixtures["repository-legacy-note-extract"]["raw"] in stock["ci/ReadCitationProbe.swift"], "legacy source fixture changed")
    expect(len(fixtures) == 56, "fixture corpus changed")
    print(f"{len(stock)} exact context pins, {len(package)} exact package pins, 1 forward/inverse authority recipe, "
          f"{positive} source predicates and {positive} deliberate source mutants rejected.")
    if len(argv) == 2:
        code = '''import {readFileSync} from "node:fs";
import {verify} from "./model.mjs";
const cases = JSON.parse(readFileSync("./fixtures.json","utf8"));
const result = verify(cases);
const failures = result.filter(r=>!r[3]);
if (failures.length) { console.error(failures); process.exitCode=1; }
else console.log(result.length + " independent synthetic fixture controls passed; no Swift.");
'''
        subprocess.run(["node", "--input-type=module", "-e", code], cwd=HERE, check=True)
    print("No Swift, Codable, UserDefaults, persistent storage, native or app claim.")

if __name__ == "__main__":
    main(sys.argv[1:])
