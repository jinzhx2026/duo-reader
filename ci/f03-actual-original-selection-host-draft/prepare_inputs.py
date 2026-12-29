#!/usr/bin/env python3
"""Exact F03 originalSelection source preparation only; no compiler, app, DB or Files."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORMAL = "4108f330d3174a22f50f897bb7238f95ed3a7b83"
WORKER = "DuoReader/CollectionPassages.swift"
INDEX = "DuoReader/PassageIndex.swift"
STICKY = "ci/f03-original-boundary-sticky-draft/recipe.json"
SCAN = "ci/f03-explicit-original-scan-draft/recipe.json"
PATCHES = (
    "ci/f02-f03-minimal-integration-draft/minimal-integration.patch",
    "ci/f03-position-domain-draft/position-domain.patch",
    "ci/f03-original-utf8-identity-draft/selected.patch",
    "ci/f03-original-mismatch-admission-draft/admission.patch",
)
PINS = {
    WORKER: "18d0699a9d19f9b68dda86db44da8f3f61a3d088",
    INDEX: "72e472042c6e72a7266eca34df66e2693b980120",
    PATCHES[0]: "f4c1da82ae88dd422f90a07b41c06f7578b0f70e",
    PATCHES[1]: "c4b3c24d3061a0154f2511f3c1035356c6ea259f",
    PATCHES[2]: "2cef81e49c1b8cdf17c4d5d360545130a0d010b2",
    PATCHES[3]: "a345af184ac6c8d9bc671bbdf0518edbd7dd4747",
    SCAN: "901b1da7090cf9a1aeb8991427752557d71e8b67",
    STICKY: "8a1e6a3e2fc1d87a864bc63a59adc8a0113d4b36",
}
WORKER_POST = "fe22652fcd33cc47bdc5536b28d3577f2b17fd45"
INDEX_POST = "5ca627a8f590a21c5e2359d297072d705ed7ad1d"
HELPER_BLOCK = "47fa1c9361d8dcc1296976d242a5a2e1076306bf"
PROJECTION = "2dbc7f29b73d3941f7bc95783fc34e646e21fd51"
FIXTURE = "94f026415fbf08484648836463703e176d7460c0"
FIXTURE_NAME = "F03OriginalSelectionChecks.swift"
PROJECTED_NAME = "F03ActualOriginalSelection.swift"


def need(ok, why):
    if not ok:
        raise ValueError(why)


def blob(value):
    if isinstance(value, str):
        value = value.encode("utf-8", "strict")
    return hashlib.sha1(b"blob " + str(len(value)).encode() + b"\0" + value).hexdigest()


def read(path, expected):
    need(path.is_file() and path.resolve() == path and path.stat().st_nlink == 1,
         "regular pinned input: " + str(path))
    data = path.read_bytes()
    need(blob(data) == expected, "pin mismatch: " + str(path))
    return data.decode("utf-8", "strict")


def edit(source, changes, reverse=False):
    for op in reversed(changes) if reverse else changes:
        before, after = op["before"], op["after"]
        if reverse:
            before, after = after, before
        need(bool(before) and source.count(before) == 1, "unique edit anchor")
        source = source.replace(before, after, 1)
    return source


def patch(source, path):
    # Same narrow public hunk projection as boundary-sticky verify.py;
    # entire relevant worker/index bytes and each intermediate checked below.
    lines = source.split("\n")
    active = False
    edits = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("diff --git "):
            active = line.endswith(" b/" + path)
        elif line.startswith("--- a/") and not source.startswith("diff --git "):
            active = line == "--- a/" + path
        if active and line.startswith("@@ "):
            before, after = [], []
            i += 1
            while i < len(lines) and lines[i][:1] in (" ", "+", "-") and not lines[i].startswith("--- a/"):
                item = lines[i]
                if item[0] != "+":
                    before.append(item[1:])
                if item[0] != "-":
                    after.append(item[1:])
                i += 1
            edits.append({
                "before": "\n".join(before) + "\n" if before else "",
                "after": "\n".join(after) + "\n" if after else "",
            })
            continue
        i += 1
    return edits


def replay(raw, sticky, scan, path):
    start = raw[path]
    result = start
    all_edits = []
    stages = []
    for patch_path in PATCHES:
        changes = patch(raw[patch_path], path)
        if not changes:
            continue
        old = result
        result = edit(old, changes)
        need(edit(result, changes, True) == old, "patch inverse: " + patch_path)
        all_edits.extend(changes)
        stages.append(blob(result))
    need(stages == sticky["prior_stage_hashes"][path], "selected patch stages")
    need(blob(result) == sticky["prior_preimage_hashes"][path], "pre-scan source")
    for recipe in (scan, sticky):
        files = [entry for entry in recipe["files"] if entry["path"] == path]
        need(len(files) <= 1, "unique recipe path")
        if not files:
            continue
        entry = files[0]
        old = result
        need(blob(old) == entry["input_sha"], "recipe preimage")
        result = edit(old, entry["edits"])
        need(blob(result) == entry["output_sha"] and edit(result, entry["edits"], True) == old,
             "recipe output and inverse")
        all_edits.extend(entry["edits"])
        stages.append(blob(result))
    wanted = WORKER_POST if path == WORKER else INDEX_POST
    need(len(all_edits) == (16 if path == WORKER else 12), "exact relevant edit inventory")
    need(blob(result) == sticky["finalF03"][path] == wanted, "complete selected source")
    need(edit(result, all_edits, True) == start, "full reverse restoration")
    if path == INDEX:
        need(scan["unchanged_index_sha"] == wanted, "explicit scan retains selected index")
    return result, stages


def prepare(root):
    root = root.resolve()
    raw = {path: read(root / path, expected) for path, expected in PINS.items()}
    sticky = json.loads(raw[STICKY])
    scan = json.loads(raw[SCAN])
    need(sticky["prerequisite_patch_order"] == list(PATCHES), "patch provenance")
    need(sticky["explicit_scan_recipe"] == SCAN, "scan provenance")
    need(all(sticky["context_pins"][path] == sha for path, sha in PINS.items() if path != STICKY),
         "recipe and outer pins agree")
    worker, w_stages = replay(raw, sticky, scan, WORKER)
    index, i_stages = replay(raw, sticky, scan, INDEX)

    actor = "actor CollectionPassages {\n"
    cls = "final class PassageIndex {\n"
    line = "    enum Failure: Error { case invalidInput, database(String), termsMismatch }\n"
    begin = "    private static func admittedSelection("
    end = "    // Explicit source-only check."
    need(worker.count(actor) == index.count(cls) == index.count(line) == 1, "actual declarations")
    need(worker.count(begin) == worker.count(end) == 1, "unique helper boundaries")
    need(worker.index(begin) < worker.index(end), "helper order")
    block = worker[worker.index(begin):worker.index(end)]
    need(blob(block) == HELPER_BLOCK, "exact unchanged helper bytes")
    need(block.count("    private static func ") == 2, "two helper methods only")
    for caller in (
        "if admittedSelection(found, in: text, phrase: phrase)",
        "let (selection, unresolved) = try Self.originalSelection(in: line, phrase: phrase,",
        "Self.admittedSelection(hit.selection, in: match.text, phrase: match.phrase)",
        "guard Self.admittedSelection(hit.selection, in: lines[i], phrase: match.phrase)",
    ):
        need(worker.count(caller) == 1, "actual helper use: " + caller)
    projected = (
        "import Foundation\n\n" + cls + line + "}\n\n" + actor + block +
        "    // Test-only transparent entry points: no alternative matching logic.\n"
        "    static func fixtureAdmission(_ range: NSRange, in text: String, phrase: String) -> Bool {\n"
        "        admittedSelection(range, in: text, phrase: phrase)\n"
        "    }\n"
        "    static func fixtureSelection(in text: String, phrase: String,\n"
        "                                 deadline: ContinuousClock.Instant) throws -> (NSRange?, Bool) {\n"
        "        try originalSelection(in: text, phrase: phrase, deadline: deadline)\n"
        "    }\n"
        "}\n"
    )
    need(blob(projected) == PROJECTION, "projection pin")
    fixture = read(HERE / FIXTURE_NAME, FIXTURE)
    need(fixture.count("@main") == 1 and fixture.count("F03_ACTUAL_ORIGINAL_SELECTION_CHECK_OK cases=16") == 1,
         "fixture identity/marker")
    files = {PROJECTED_NAME: projected, FIXTURE_NAME: fixture}
    return files, {"base": FORMAL, "worker": WORKER_POST, "workerStages": w_stages,
                   "index": INDEX_POST, "indexStages": i_stages,
                   "helper": HELPER_BLOCK, "files": {k: blob(v) for k, v in files.items()},
                   "scope": "EXACT_TWO_WORKER_HELPERS_SOURCE_PREP_ONLY", "compiled": False,
                   "executed": False}


def write_stage(root, requested, files):
    root, out = root.resolve(), requested.resolve()
    need(out == requested.absolute(), "physical output path")
    for forbidden in (root, HERE):
        need(out != forbidden and not out.is_relative_to(forbidden) and not forbidden.is_relative_to(out),
             "fresh disjoint output")
    need(out.parent.is_dir() and not out.exists(), "fresh output")
    out.mkdir(mode=0o700, exist_ok=False)
    for name, value in files.items():
        p = out / name
        with p.open("xb") as handle:
            handle.write(value.encode("utf-8", "strict"))
        need(blob(p.read_bytes()) == blob(value), "exact write back")
    need({p.name for p in out.iterdir()} == set(files), "stage inventory")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--stage", type=Path)
    args = parser.parse_args()
    files, facts = prepare(args.root)
    if args.stage is not None:
        write_stage(args.root, args.stage, files)
    print(json.dumps(facts, sort_keys=True))
