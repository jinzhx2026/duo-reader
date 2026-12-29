#!/usr/bin/env python3
"""Reconstruct and test dormant source recipes; never write the checkout."""
import hashlib
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
R = json.loads((HERE / "recipe.json").read_bytes())


def need(ok, message):
    if not ok:
        raise ValueError(message)


def blob(text):
    raw = text.encode("utf-8", errors="strict")
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def apply(text, items, inverse=False):
    for item in (reversed(items) if inverse else items):
        before, after = (item["after"], item["before"]) if inverse else (item["before"], item["after"])
        need(bool(before) and text.count(before) == 1, "nonunique edit: " + repr(before[:100]))
        text = text.replace(before, after, 1)
    return text


def replay(text, item):
    label = item.get("path", item.get("file", "source"))
    need(blob(text) == item["input_sha"], "input SHA mismatch: " + label)
    candidate = apply(text, item["edits"])
    need(blob(candidate) == item["output_sha"], "output SHA mismatch: " + label)
    need(apply(candidate, item["edits"], True) == text, "inverse mismatch: " + label)
    return candidate


def between(text, first, end):
    need(text.count(first) == 1, "scope start changed: " + first)
    a = text.index(first)
    need(text.count(end, a + len(first)) == 1, "scope end changed: " + end)
    return text[a:text.index(end, a + len(first))]


def verify(root):
    original = {}
    for path, expected in R["context_pins"].items():
        data = (root / path).read_bytes()
        actual = hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()
        need(actual == expected, "context pin mismatch: " + path)
        original[path] = data.decode("utf-8", errors="strict")

    store_path = "DuoReader/CollectionStore.swift"
    shelf_path = "DuoReader/PersonalShelf.swift"
    record_path = "DuoReader/ReadingRecord.swift"
    note_path = "DuoReader/ReadingNote.swift"
    prior = R["prior"]
    text_recipe = json.loads(original[prior["text"]])
    pdf = json.loads(original[text_recipe["prior"]["pdf"]])["files"][0]
    schema = json.loads(original[text_recipe["prior"]["strict"]])["authority"]
    lock = next(f for f in json.loads(original[text_recipe["prior"]["readGate"]])["files"] if f["path"] == store_path)
    stock = original[store_path]
    pdf_post = replay(stock, pdf)
    replay(original[schema["path"]], schema)
    lock_post = replay(stock, lock)
    base = apply(apply(pdf_post, schema["edits"]), lock["edits"])
    need(blob(base) == text_recipe["prior"]["combined_sha"], "prior combined core changed")
    need(base == apply(apply(lock_post, pdf["edits"]), schema["edits"]), "prior order changed")
    need(apply(apply(apply(base, lock["edits"], True), schema["edits"], True), pdf["edits"], True) == stock,
         "prior combined inverse changed")
    text_store = replay(base, next(x for x in text_recipe["files"] if x["path"] == store_path))
    text_shelf = replay(original[shelf_path], next(x for x in text_recipe["files"] if x["path"] == shelf_path))
    need(blob(text_store) == prior["input_store"] and blob(text_shelf) == prior["input_shelf"], "prior text outputs changed")
    editor_recipe = json.loads(original[prior["editor"]])
    editor_post = replay(original[prior["editor_v1"]], editor_recipe)
    need("final class Presentation: ObservableObject" in editor_post, "editor lifetime precedent changed")

    inputs = {store_path: text_store, shelf_path: text_shelf,
              record_path: original[record_path], note_path: original[note_path]}
    final = {f["path"]: replay(inputs[f["path"]], f) for f in R["files"]}

    # Rebind both already-reviewed independent writer stages exactly. Reader
    # note inserts inside the text section, not at their shared url anchor.
    coordinator = json.loads(original[prior["coordinator"]])["files"][0]["edits"]
    anchor = json.loads(original[prior["anchor"]])["wrapper"]["edits"]
    line = "        pdfOpenings.removeValue(forKey: key)\n"
    textline = "        textOpenings.removeValue(forKey: key)\n"
    c1 = {k: coordinator[0][k].replace(line, line + textline, 1) for k in ("before", "after")}
    siblings = [c1, coordinator[1]] + anchor
    combined = apply(text_store, siblings)
    need(blob(combined) == R["composed"]["input_sha"], "combined sibling input mismatch")
    store_edit = next(f["edits"] for f in R["files"] if f["path"] == store_path)
    combined_final = apply(combined, store_edit)
    need(blob(combined_final) == R["composed"]["output_sha"], "combined final source mismatch")
    need(combined_final == apply(final[store_path], siblings), "sibling order not identical")
    need(apply(combined_final, store_edit, True) == combined, "combined reader inverse changed")
    need(apply(combined_final, siblings, True) == final[store_path], "combined sibling inverse changed")
    need(combined_final.count("private var importedPDFWriting = false") == 1, "shared guard duplicated")

    # Eight independent source invariants: original sample editor + simulator
    # instrumentation, exact stock source capture/readback/derived terms, strict
    # record core, stock remember/annotate, no caller whole-record path.
    stock_note = original[note_path]
    witness = "#if targetEnvironment(simulator)\n// Read the existing UIKit selection without establishing a new focus binding."
    need(stock_note[:stock_note.index(witness)] == final[note_path][:final[note_path].index("/// Dormant imported reader note editor:")],
         "stock sample ReadingNote prefix changed")
    need(stock_note[stock_note.index(witness):] == final[note_path][final[note_path].index(witness):],
         "stock DraftEvidence changed")
    for first, end in [
        ("    func capture(_ index:", "    func matchesFile("),
        ("    func matchesFile(", "    nonisolated static func captureSubjects("),
        ("    nonisolated static func captureSubjects(", "    func belongs(to key:"),
    ]:
        post_end = "    // Only today's byte-exact whole row" if first.startswith("    nonisolated") else end
        need(between(text_shelf, first, end) == between(final[shelf_path], first, post_end),
             "stock capture, file hash or tokenizer changed")
    need(between(text_store, "private final class ImportedRecordAuthority {", "@MainActor\nfinal class CollectionStore:") ==
         between(final[store_path], "private final class ImportedRecordAuthority {", "@MainActor\nfinal class CollectionStore:"),
         "strict shared authority changed")
    need(between(original[record_path], "    mutating func remember(", "    mutating func toggleBookmark()") ==
         between(final[record_path], "    mutating func remember(", "    // Reader-owned private note edit:"),
         "stock remember/annotate changed")
    caller = between(final[shelf_path], "@MainActor\nstruct VolumeText: View {", "private struct JacketThumbnail:")
    need("reading.save(" not in caller and "snapshot?.capture(" not in caller and "ReadingRecord.load(" not in caller,
         "legacy raw writer survives")

    scopes = {name: between(final[path], first, end) for name, (path,first,end) in R["scopes"].items()}

    def violations(s):
        fail = [c["name"] for c in R["controls"] if s[c["scope"]].count(c["needle"]) != c["count"]]
        fail += ["forbidden:" + c["scope"] + ":" + c["needle"] for c in R["forbidden"] if c["needle"] in s[c["scope"]]]
        return fail

    need(not violations(scopes), "source control failure: " + repr(violations(scopes)))
    refused = 0
    for c in R["controls"]:
        mutant = dict(scopes)
        mutant[c["scope"]] = mutant[c["scope"]].replace(c["needle"], "/* removed predicate */", 1)
        need(c["name"] in violations(mutant), "mutant accepted: " + c["name"])
        refused += 1
    for c in R["forbidden"]:
        mutant = dict(scopes)
        mutant[c["scope"]] += "\n" + c["needle"]
        need("forbidden:" + c["scope"] + ":" + c["needle"] in violations(mutant), "forbidden mutant accepted")
        refused += 1
    print(f"{len(original)} exact context pins; prior text/core/editor forward/inverse; four new exact forward/inverse replays")
    print(f"combined store both orders and inverses: {blob(combined_final)}; eight source invariants")
    print(f"{len(R['controls'])} source predicates; {refused} deliberate predicate/forbidden mutants rejected")
    print("SOURCE ONLY: no Swift compilation, UserDefaults behavior, source bytes, UI, native or durable result")


if __name__ == "__main__":
    need(len(sys.argv) in (2, 3) and (len(sys.argv) == 2 or sys.argv[2] == "--model"),
         "usage: python3 verify.py <frozen-checkout> [--model]")
    verify(pathlib.Path(sys.argv[1]))
    if len(sys.argv) == 3:
        subprocess.run(["node", str(HERE / "model.mjs")], check=True)
