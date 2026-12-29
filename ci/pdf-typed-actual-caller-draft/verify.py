#!/usr/bin/env python3
"""Read-only exact source candidate reconstruction, no Swift or app mutation."""
import hashlib
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
R = json.loads((HERE / "recipe.json").read_bytes())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def blob(text):
    raw = text.encode("utf-8")
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def pinned(root, path, sha):
    raw = (root / path).read_bytes()
    actual = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
    require(actual == sha, f"changed exact source: {path}")
    return raw.decode("utf-8", "strict")


def modify(source, edits, reverse=False):
    for edit in (reversed(edits) if reverse else edits):
        a, b = (edit["after"], edit["before"]) if reverse else (edit["before"], edit["after"])
        require(bool(a) and source.count(a) == 1, f"nonunique source anchor: {a[:100]}")
        source = source.replace(a, b, 1)
    return source


def replay(source, spec):
    require(blob(source) == spec["input_sha"], f"wrong input: {spec['path']}")
    out = modify(source, spec["edits"])
    require(blob(out) == spec["output_sha"], f"wrong output: {spec['path']}")
    require(modify(out, spec["edits"], True) == source, f"inverse mismatch: {spec['path']}")
    return out


def scope(source, first, last):
    require(source.count(first) == 1, "missing/ambiguous start: " + first)
    i = source.index(first)
    if last is None:
        return source[i:]
    require(source.count(last, i + len(first)) == 1, "missing/ambiguous end: " + last)
    return source[i:source.index(last, i + len(first))]


def main(args):
    require(len(args) == 1, "usage: python3 verify.py <exact frozen checkout>")
    root = pathlib.Path(args[0])
    stock = {path: pinned(root, path, sha) for path, sha in R["context_pins"].items()}
    for path, needle, count in R["facts"]:
        require(stock[path].count(needle) == count, f"source fact changed: {path}/{needle[:100]}")
    prior = R["prior"]
    pdf = json.loads(stock[prior["pdf"]])["files"][0]
    schema = json.loads(stock[prior["schema"]])["authority"]
    lock = next(f for f in json.loads(stock[prior["bundle"]])["files"] if f["path"] == pdf["path"])
    strict = json.loads(stock[prior["anchor"]])
    base = stock[pdf["path"]]
    pdf_post = replay(base, pdf)
    replay(stock[schema["path"]], schema)
    lock_post = replay(base, lock)
    combined = modify(pdf_post, schema["edits"] + lock["edits"])
    alternate = modify(lock_post, pdf["edits"] + schema["edits"])
    require(combined == alternate and blob(combined) == prior["combined_sha"], "exact prior composition changed")
    require(modify(combined, pdf["edits"] + schema["edits"] + lock["edits"], True) == base, "first inverse")
    require(modify(alternate, lock["edits"] + pdf["edits"] + schema["edits"], True) == base, "second inverse")
    strict_store = replay(combined, strict["wrapper"])
    require(blob(strict_store) == prior["strict_sha"], "strict predecessor changed")
    replay(stock[strict["helper"]["path"]], strict["helper"])
    store = replay(strict_store, R["files"][0])
    caller = replay(stock[R["files"][1]["path"]], R["files"][1])

    # Exact full sibling composition rebind, not an activation. Same unique
    # inspector insertion applies after the existing shared-guard composition.
    full = R["fullComposition"]
    text = json.loads(stock[full["text"]])["files"][0]
    coord = json.loads(stock[full["coord"]])["files"][0]
    replay(combined, text)
    replay(combined, coord)
    line = "        pdfOpenings.removeValue(forKey: key)\n"
    textline = "        textOpenings.removeValue(forKey: key)\n"
    c1 = {"before": coord["edits"][0]["before"].replace(line, line + textline),
          "after": coord["edits"][0]["after"].replace(line, line + textline)}
    sequence = text["edits"] + [c1, coord["edits"][1]] + strict["wrapper"]["edits"]
    full_store = modify(combined, sequence)
    require(blob(full_store) == full["input_sha"], "full predecessor changed")
    full_out = modify(full_store, R["files"][0]["edits"])
    require(blob(full_out) == full["output_sha"], "full candidate changed")
    require(modify(full_out, sequence + R["files"][0]["edits"], True) == combined, "full composition inverse")
    require(full_out.count("private var importedPDFWriting = false") == 1, "duplicate writer fence")

    # The source reader, digest, PDFKit checks and text scanner remain exactly
    # stock bytes; existing AX IDs and ordinary dual-book controls remain.
    old_caller = stock[R["files"][1]["path"]]
    require(old_caller.split("private struct PDFOriginal:", 1)[0] ==
            caller.split("// DORMANT caller:", 1)[0], "VolumePDF source/scanner changed")
    ids = r'accessibilityIdentifier\s*(?:\(\s*|=\s*)"([^"]+)"'
    before_ids = re.findall(ids, old_caller)
    after_ids = re.findall(ids, caller)
    require(all(after_ids.count(value) == before_ids.count(value) for value in before_ids), "old AX identifier changed")
    sources = {"store": store, "pdf": caller}
    scopes = {name: scope(sources[spec["file"]], spec["first"], spec["last"])
              for name, spec in R["scopes"].items()}

    def violations(values):
        bad = [title for name, title, term, count in R["controls"] if values[name].count(term) != count]
        bad += [name + "/" + term for name, term in R["forbidden"] if term in values[name]]
        return bad

    require(not violations(scopes), f"baseline source checks {violations(scopes)}")
    killed = 0
    for name, title, term, count in R["controls"]:
        mutant = dict(scopes)
        mutant[name] = mutant[name].replace(term, "/* missing predicate */", 1)
        require(title in violations(mutant), "survived predicate mutation: " + title)
        killed += 1
    for name, term in R["forbidden"]:
        mutant = dict(scopes)
        mutant[name] += "\n" + term
        require(name + "/" + term in violations(mutant), "survived forbidden injection")
        killed += 1

    orders = [
        ("run", "let token = try store.beginPDFReading", "try await Self.originalBytes"),
        ("run", "try await Self.originalBytes", "let pdf = try VolumePDF.checked(data)"),
        ("run", "let pdf = try VolumePDF.checked(data)", "store.bindPDFReading(token, verifiedPageCount: pdf.pageCount)"),
        ("run", "if let line = anchor.line, !lines.indices.contains(line)", "store.selectPDFPage(token"),
        ("history", "try validatePDFAnchor(anchor, count: verifiedPageCount, lineCount: nil)", "switch (record.version.data, anchor)"),
        ("request", "try await Self.reverify", "enteredWriter = true"),
        ("request", "try Task.checkCancellation()", "enteredWriter = true"),
        ("request", "self.render == token, self.source?.document === bound.document", "enteredWriter = true"),
        ("request", "result = try store.savePDFPresentation", "self.settle(id, outcome: result"),
        ("settle", "ticket = state.ticket", "show(id, pdf: pdf, anchor: state.anchor"),
        ("original", "synchronizing = true", "view.go(to: page)"),
        ("original", "pdf.index(for: current) == target", "self.changed?(target, token)"),
        ("close", "guard isCurrent(id), operation == nil, activeScroll == nil", "retire(id)"),
        ("historyUI", "releaseWriter()", "show(id, pdf: pdf, anchor: Anchor(page: page"),
    ]
    for name, a, b in orders:
        require(0 <= scopes[name].find(a) < scopes[name].find(b), "source order changed: " + name + "/" + a)
    tail = scopes["request"].split("enteredWriter = true", 1)[1].split("self.settle(id, outcome: result", 1)[0]
    require("Task.checkCancellation()" not in tail, "post-write cancellation reclassification")
    for token in ("UserDefaults.standard.set(", "UserDefaults.standard.removeObject(", "store.set(encoded, forKey: session.key)"):
        require(store.count(token) == strict_store.count(token), "new persisted write in inspector stage")
    print(f"{len(stock)} exact context pins, {len(R['facts'])} public source facts, "
          f"5 prior and 2 sibling exact forward/inverse replays; 2 final replays and full composition/inverse.")
    print(f"{len(R['controls'])} positive source predicates, {killed} deliberate mutants rejected; "
          f"{len(orders)} order invariants and stock scanner/AX/no-new-write checks.")
    print("Source only. No Swift, PDFKit, UserDefaults durability, product wiring or native result.")


if __name__ == "__main__":
    main(sys.argv[1:])
