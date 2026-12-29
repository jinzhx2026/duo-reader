#!/usr/bin/env python3
"""Reconstruct exact selected E05 source compatibility; never execute Swift."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
M = json.loads((HERE / "manifest.json").read_bytes())


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def digest(s):
    return blob(s.encode("utf-8", "strict"))


def read(path, expected):
    need(path.is_file() and not path.is_symlink(), "unsafe input " + str(path))
    data = path.read_bytes()
    need(blob(data) == expected, "blob " + str(path))
    return data.decode("utf-8", "strict")


def edit(s, edits, reverse=False):
    for item in reversed(edits) if reverse else edits:
        a, b = (item["before"], item["after"]) if isinstance(item, dict) else item
        if reverse:
            a, b = b, a
        need(bool(a) and s.count(a) == 1, "ambiguous or absent anchor " + a[:80])
        s = s.replace(a, b, 1)
    return s


def patch_edits(patch, path):
    lines = patch.split("\n")
    active = False
    edits = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("diff --git "):
            active = line.endswith(" b/" + path)
        if active and line.startswith("@@ "):
            a, b = [], []
            i += 1
            while i < len(lines) and lines[i][:1] in (" ", "+", "-") and not lines[i].startswith("--- a/"):
                x = lines[i]
                if x[0] != "+":
                    a.append(x[1:])
                if x[0] != "-":
                    b.append(x[1:])
                i += 1
            edits.append(("\n".join(a) + "\n", "\n".join(b) + "\n"))
            continue
        i += 1
    return edits


def checked(s, edits, pre, post, name):
    need(digest(s) == pre, "pre " + name)
    nxt = edit(s, edits)
    need(digest(nxt) == post and edit(nxt, edits, True) == s, "post/inverse " + name)
    return nxt


def reconstruct(root):
    raw = {}
    for p, h in M["context_pins"].items():
        path = root / p
        need(path.resolve().is_relative_to(root), "input outside frozen tree")
        raw[p] = read(path, h)
    selected = json.loads(raw[M["selected_manifest"]])
    results = {}
    stage_count = 0
    for path, extras in M["extensions"].items():
        s = raw[path]
        history = []
        for op in selected["plans"][path]["ops"]:
            edits = json.loads(raw[op["recipe"]])
            for key in op["ptr"]:
                edits = edits[key]
            if "slice" in op:
                edits = edits[slice(*op["slice"])]
            need(not op.get("rebindText"), "unexpected Store scope")
            s = checked(s, edits, digest(s), op["sha"], path + " " + op["recipe"])
            history += edits
            stage_count += 1
        for recipe in extras:
            rows = [f for f in json.loads(raw[recipe])["files"] if f["path"] == path]
            need(len(rows) == 1, "extension file census")
            spec = rows[0]
            s = checked(s, spec["edits"], spec["input_sha"], spec["output_sha"], path + " " + recipe)
            history += spec["edits"]
            stage_count += 1
        if path in M["before_scope"]:
            unchanged = s
            scope = patch_edits(raw[M["scope_patch"]], path)
            need(len(scope) == M["scope_hunks"][path], "existing E05 hunk count")
            s = checked(s, scope, M["before_scope"][path], M["after_scope"][path], path + " E05")
            need(edit(s, scope, True) == unchanged, "exact latest preimage")
            history += scope
            stage_count += 1
        need(edit(s, history, True) == raw[path], "full inverse " + path)
        results[path] = s
    need(stage_count == 17, "exact 11 E01 + 4 extension + 2 E05 source stages")

    km = results["DuoReader/KnowledgeMap.swift"]
    star = results["DuoReader/StarAtlas.swift"]
    owner_recipe = json.loads(raw["ci/e01-verified-atlas-read-owner-draft/recipe.json"])
    owner_edits = next(row["edits"] for row in owner_recipe["files"]
                       if row["path"] == "DuoReader/LibraryView.swift")
    fixture = read(HERE / "E05VerifiedRowsScopeChecks.swift",
                   M["stage_outputs"]["E05VerifiedRowsScopeChecks.swift"])
    controls = [
        (km, "init(samples: [ReadingSource], verifiedRows: [VerifiedRow], includeUnseen: Bool = false)"),
        (km, 'samples.filter { !$0.key.hasPrefix("owned.") }'),
        (km, "guard groups[row.address]?.count == 1 else { return nil }"),
        (km, "self.init(documents: samples + verified)"),
        (km, "row.revision == \"import-1:\" + String(row.address.book.dropFirst(6))"),
        (km, "annotation: nil, verifiedRow: admitted"),
        (km, "guard !books.contains(where: { $0.paragraphIDs != nil }) else { return candidateCaption }"),
        (km, "visited[$0.address.book]?.contains($0.address.page) == true"),
        (km, "guard books.count == 1, let book = books.first, book.paragraphIDs == nil else { return false }"),
        (star, "KnowledgeMap.offersWholeBook(sources)"),
        (star, "graph.scopeCaption(sources, whole: whole)"),
        (star, "verifiedSnapshot?.graph(samples: sources, includeUnseen: all)"),
        (star, "?? KnowledgeMap(samples: sources, verifiedRows: [], includeUnseen: all)"),
        ("\n".join(e["after"] for e in owner_edits), "The sources handed here are ordinary samples."),
        ("\n".join(e["after"] for e in owner_edits), "Never project legacy owned record extracts into the graph."),
        (fixture, "KnowledgeMap(samples: [], verifiedRows: [checked])"),
        (fixture, "KnowledgeMap(samples: samples, verifiedRows: [checked])"),
        (fixture, "KnowledgeMap(samples: samples, verifiedRows: [checked, checked] + invalid)"),
        (fixture, "KnowledgeMap(samples: samples + [legacyOwned], verifiedRows: [])"),
        (fixture, "verifiedRows: [checked], includeUnseen: true)"),
        (fixture, 'print("E05_VERIFIED_ROWS_SCOPE_OK")'),
    ]
    for s, anchor in controls:
        need(anchor in s, "source control " + anchor)
    need(fixture.count("@main enum E05VerifiedRowsScopeChecks") == 1, "fixture entry")
    need("ReadingSource.imported" not in fixture and ".annotate(" not in fixture and
         ".bookmarks.insert(" not in fixture, "avoid older legacy fixture coverage")
    outputs = {
        "KnowledgeMap.swift": km,
        "ReadingRecord.swift": results["DuoReader/ReadingRecord.swift"],
        "LibraryTexts.swift": raw["DuoReader/LibraryTexts.swift"],
        "ReadingWindow.swift": raw["DuoReader/ReadingWindow.swift"],
        "ReaderLayout.swift": raw["DuoReader/ReaderLayout.swift"],
        "E05VerifiedRowsScopeChecks.swift": fixture,
    }
    need(set(outputs) == set(M["stage_outputs"]), "pure closure census")
    allowed = {"import Foundation", "#if canImport(CoreGraphics)", "import CoreGraphics", "#endif"}
    for p, s in outputs.items():
        need(digest(s) == M["stage_outputs"][p], "closure post " + p)
        need(all(line in allowed for line in s.splitlines()
                 if line.startswith(("import ", "#if ", "#endif"))), "unexpected framework " + p)
        if p != "E05VerifiedRowsScopeChecks.swift":
            need("@main" not in s, "unexpected entry point " + p)
    need("-> TurnPickup" in outputs["ReadingWindow.swift"] and
         "struct TurnPickup" in outputs["ReaderLayout.swift"], "actual dependency closure")
    return outputs


def stage(root, out, outputs):
    out = out.absolute()
    need(not out.exists() and not out.is_symlink(), "fresh external output")
    need(not out.resolve().is_relative_to(root), "output inside source")
    need(not out.resolve().is_relative_to(HERE), "output inside package")
    need(out.parent.is_dir() and out.parent.resolve() == out.parent, "unsafe output parent")
    out.mkdir(mode=0o700)
    for name, code in outputs.items():
        with (out / name).open("xb") as f:
            f.write(code.encode("utf-8"))
        (out / name).chmod(0o400)
        need(blob((out / name).read_bytes()) == M["stage_outputs"][name], "staged blob " + name)
    need({p.name for p in out.iterdir()} == set(outputs), "staged inventory")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--stage", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    outputs = reconstruct(root)
    if args.stage:
        stage(root, args.stage, outputs)
    print("E05 18 context pins; 17 exact forward/inverse source stages; 21 source controls.")
    print("Six Foundation inputs prepared; no Swift, app, native or owner execution.")


if __name__ == "__main__":
    main()
