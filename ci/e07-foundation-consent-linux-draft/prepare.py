#!/usr/bin/env python3
"""Stage exactly three public Foundation sources; never fetch, execute, or build."""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
M = json.loads((HERE / "manifest.json").read_bytes())


def need(condition, message):
    if not condition:
        raise ValueError(message)


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def pinned(root, row):
    path = root / row["path"]
    need(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root),
         "unsafe or absent input " + row["path"])
    data = path.read_bytes()
    need(blob(data) == row["blob"], "input blob " + row["path"])
    return data.decode("utf-8", "strict")


def patch_edits(patch, path):
    lines = patch.split("\n")
    active = False
    edits = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("diff --git "):
            active = line.endswith(" b/" + path)
        elif line.startswith("--- a/") and not patch.startswith("diff --git "):
            active = line == "--- a/" + path
        if active and line.startswith("@@ "):
            before, after = [], []
            i += 1
            while i < len(lines) and lines[i][:1] in (" ", "+", "-") and not lines[i].startswith("--- a/"):
                x = lines[i]
                if x[0] != "+":
                    before.append(x[1:])
                if x[0] != "-":
                    after.append(x[1:])
                i += 1
            edits.append(("\n".join(before) + "\n" if before else "",
                          "\n".join(after) + "\n" if after else ""))
            continue
        i += 1
    return edits


def replay(source, edits, reverse=False):
    for a, b in reversed(edits) if reverse else edits:
        if reverse:
            a, b = b, a
        if not a:
            need(not source, "new source was not empty")
            source = b
        else:
            need(source.count(a) == 1, "ambiguous or absent source hunk")
            source = source.replace(a, b, 1)
    return source


def assemble(root, owner):
    root = root.resolve()
    need(not (root / M["helper"]).exists() and not (root / M["helper"]).is_symlink(),
         "unexpected active app helper")
    need(owner.is_file() and not owner.is_symlink(), "missing or symlink owner reference")
    owner_data = owner.read_bytes()
    need(blob(owner_data) == M["owner"]["blob"], "owner public workflow blob")
    owner_text = owner_data.decode("utf-8", "strict")
    for control in (M["owner"]["image"], "--pull=never", "--network=none", "--read-only",
                    "--cap-drop=ALL", "--security-opt=no-new-privileges",
                    '--user "$(id -u):$(id -g)"', r"Swift version 6\.4\.3",
                    "30 strict PDF lexical fixtures passed; no actual app/PDFKit/UserDefaults"):
        need(control in owner_text, "owner reference control " + control)

    recipe = json.loads(pinned(root, M["recipe"]))
    composed = json.loads(pinned(root, M["composition"]))
    helper = M["helper"]
    rows = [row for row in recipe["files"] if row["path"] == helper]
    expected = M["outputs"]["LocalInsightRequest.swift"]
    need(rows == [{"path": helper, "input_sha": M["empty"],
                   "output_sha": expected, "edits": []}], "exact final helper recipe")
    need(recipe["prior_patches"] == [row["path"] for row in M["patches"]], "patch order")
    need(recipe["prior_posts"][helper] == expected, "recipe helper post")
    need(composed["postHashes"][helper] == expected and
         composed["pins"][M["recipe"]["path"]] == M["recipe"]["blob"], "composition helper post")
    source = ""
    need(blob(source.encode()) == M["empty"], "empty input")
    all_edits = []
    for entry in M["patches"]:
        patch = pinned(root, entry)
        need(recipe["context_pins"][entry["path"]] == entry["blob"], "recipe patch pin")
        edits = patch_edits(patch, helper)
        need(len(edits) == entry["hunks"], "helper hunk count")
        old = source
        source = replay(source, edits)
        all_edits.extend(edits)
        need(blob(source.encode("utf-8")) == entry["post"], "stage post " + entry["path"])
        need(replay(source, edits, True) == old, "inverse " + entry["path"])
    need(replay(source, all_edits, True) == "", "full inverse")
    outputs = {"LocalInsightRequest.swift": source}
    for fixture in M["fixtures"]:
        code = pinned(root, fixture)
        need(fixture["marker"] in code and "@main" in code, "fixture marker or entry")
        outputs[Path(fixture["path"]).name] = code
    need(set(outputs) == set(M["outputs"]), "output file inventory")
    for path, code in outputs.items():
        need(blob(code.encode("utf-8")) == M["outputs"][path], "output pin " + path)
        imports = [line.strip() for line in code.splitlines() if line.strip().startswith("import ")]
        need(imports == ["import Foundation"], "non-Foundation import")
    return outputs


def stage(root, owner, out):
    root = root.resolve()
    out = out.absolute()
    need(not out.exists() and not out.is_symlink(), "fresh output directory required")
    need(not out.resolve().is_relative_to(root), "output inside frozen source tree")
    need(out.parent.is_dir() and out.parent.resolve() == out.parent, "unsafe output parent")
    outputs = assemble(root, owner)
    out.mkdir(mode=0o700)
    for path, code in outputs.items():
        with (out / path).open("xb") as destination:
            destination.write(code.encode("utf-8"))
        (out / path).chmod(0o400)
    need(set(path.name for path in out.iterdir()) == set(M["outputs"]), "staged inventory")
    for path, digest in M["outputs"].items():
        need(blob((out / path).read_bytes()) == digest, "staged output " + path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("owner_workflow", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    stage(args.root, args.owner_workflow, args.out)
    print("E07 Foundation source prep: exact helper and two unchanged Swift fixtures; execution pending.")


if __name__ == "__main__":
    main()
