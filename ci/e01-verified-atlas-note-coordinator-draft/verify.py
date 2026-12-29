#!/usr/bin/env python3
"""Exact dormant verified-note coordinator reconstruction; no checkout writes or Swift execution."""
import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
R = json.loads((HERE / "recipe.json").read_text(encoding="utf-8"))

def require(ok, label):
    if not ok:
        raise ValueError(label)

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def pin(root, path, sha):
    raw = (root / path).read_bytes()
    require(blob(raw) == sha, "changed blob " + path)
    return raw.decode("utf-8", errors="strict")

def exact(text, sha, label):
    require(blob(text.encode("utf-8")) == sha, "changed reconstruction " + label)

def apply(text, edits, reverse=False):
    for item in reversed(edits) if reverse else edits:
        before, after = (item["after"], item["before"]) if reverse else (item["before"], item["after"])
        require(bool(before) and text.count(before) == 1, "missing/nonunique anchor " + before[:120])
        text = text.replace(before, after, 1)
    return text

def replay(text, spec):
    name = spec["path"]
    exact(text, spec["input_sha"], name + " input")
    new = apply(text, spec["edits"])
    exact(new, spec["output_sha"], name + " output")
    require(apply(new, spec["edits"], reverse=True) == text, name + " inverse")
    return new

def between(text, begin, end):
    require(text.count(begin) == 1, "multiple/missing scope starts " + begin)
    start = text.index(begin)
    require(text.find(end, start + len(begin)) >= 0, "missing scope end " + end)
    return text[start:text.index(end, start + len(begin))]

def scopes(store, atlas):
    co = between(store, "    // DORMANT verified Atlas-note coordinator.", "    func url(_ volume: OwnedVolume)")
    return {
        "invalidation": between(store, "    private func invalidateImportedLifetime(", "    private func requireLivePDF("),
        "coordinator": co,
        "ticket": between(co, "    struct VerifiedNoteTicket {", "    private func exactVerifiedNote("),
        "live": between(co, "    private func requireLiveVerifiedNote(", "    private func verifiedNoteIsCurrent("),
        "exact": between(co, "    private func exactVerifiedNote(", "    private func hasIndependentVerifiedNoteExtract("),
        "admit": between(co, "    private func hasIndependentVerifiedNoteExtract(", "    func beginVerifiedAtlasNote("),
        "begin": between(co, "    func beginVerifiedAtlasNote(", "    private func normalizedVerifiedNoteIntent("),
        "intent": between(co, "    private func normalizedVerifiedNoteIntent(", "    private func commitVerifiedNote("),
        "commit": between(co, "    private func commitVerifiedNote(", "    func submitVerifiedAtlasNote("),
        "submit": between(co, "    func submitVerifiedAtlasNote(", "        // The commit boundary has passed."),
        "post": co[co.index("        // The commit boundary has passed."):],
        "reload": between(atlas, "    // Post-commit-only reconstruction.", "// Read-only bridge between verified source bundles")
    }

def code(text):
    return "\n".join(line.split("//", 1)[0] for line in text.splitlines())

def reconstruct(root):
    public = {p: pin(root, p, sha) for p, sha in R["context_pins"].items()}
    paths = R["prior"]
    bundle = json.loads(public[paths["bundle"]])
    pdf = json.loads(public[paths["pdf"]])
    strict = json.loads(public[paths["strict"]])
    graph = json.loads(public[paths["graph"]])
    require(graph["prior_recipe"] == paths["bundle"], "graph depends on different bundle")
    cs = "DuoReader/CollectionStore.swift"
    ab = "DuoReader/AtlasBookDirectory.swift"
    stock_store = public[cs]
    pdf_spec = next(f for f in pdf["files"] if f["path"] == cs)
    pdf_store = replay(stock_store, pdf_spec)
    strict_spec = strict["authority"]
    strict_core = public[strict_spec["path"]]
    new_core = replay(strict_core, strict_spec)
    helper = "StrictReadingRecordJSON.swift"
    exact(public["ci/e01-record-json-admission-draft/" + helper], strict["files"][helper], "strict helper")
    embedded = strict_core.removeprefix("import Foundation\n\n").rstrip()
    strict_embedded = new_core.removeprefix("import Foundation\n\n").rstrip()
    require(pdf_store.count(embedded) == 1, "unexpected authority core")
    strict_store = apply(pdf_store, strict_spec["edits"])
    require(strict_store.count(strict_embedded) == 1 and apply(strict_store, strict_spec["edits"], reverse=True) == pdf_store,
            "strict core composition")
    lock_spec = next(f for f in bundle["files"] if f["path"] == cs)
    lock_store = replay(stock_store, lock_spec)
    combined_store = apply(strict_store, lock_spec["edits"])
    exact(combined_store, paths["combined_store_sha"], "prior composed CollectionStore")
    alternate = apply(apply(lock_store, pdf_spec["edits"]), strict_spec["edits"])
    require(alternate == combined_store, "prior lock composition order changed")
    require(apply(apply(apply(combined_store, lock_spec["edits"], reverse=True), strict_spec["edits"], reverse=True),
                  pdf_spec["edits"], reverse=True) == stock_store, "prior full inverse")
    atlas_spec = next(f for f in bundle["files"] if f["path"] == ab)
    bundle_atlas = replay(public[ab], atlas_spec)
    graph_outputs = {}
    for spec in graph["files"]:
        path = spec["path"]
        graph_outputs[path] = replay(bundle_atlas if path == ab else public[path], spec)
    graph_atlas = graph_outputs[ab]
    exact(graph_atlas, paths["graph_atlas_sha"], "prior graph AtlasBookDirectory")

    base = {cs: combined_store, ab: graph_atlas}
    outputs = {spec["path"]: replay(base[spec["path"]], spec) for spec in R["files"]}
    store, atlas = outputs[cs], outputs[ab]
    # Preserve existing normal loader and graph adapter verbatim. The new
    # reload is separate, including its checked-empty deletion semantics.
    begin = "    // Dormant canonical path."
    require(between(graph_atlas, begin, "}\n\n// Read-only bridge") ==
            between(atlas, begin, "\n    // Post-commit-only reconstruction.").rstrip() + "\n",
            "normal loadBundle changed")
    suffix = "// Read-only bridge between verified source bundles"
    require(graph_atlas[graph_atlas.index(suffix):] == atlas[atlas.index(suffix):], "prior graph/UI changed")
    prior_authority = between(combined_store, "@MainActor\nprivate final class ImportedRecordAuthority {", "@MainActor\nfinal class CollectionStore")
    require(prior_authority == between(store, "@MainActor\nprivate final class ImportedRecordAuthority {", "@MainActor\nfinal class CollectionStore"),
            "prior strict writer core changed")
    return public, outputs

def verify_source(outputs):
    s = scopes(outputs["DuoReader/CollectionStore.swift"], outputs["DuoReader/AtlasBookDirectory.swift"])
    controls = R["controls"]
    faults = lambda x: {name for scope, name, required, _ in controls if x[scope].count(required) != 1}
    forbidden = lambda x: {(scope, needle) for scope, needle in R["forbidden"] if needle in code(x[scope])}
    require(not faults(s), "positive source controls missing: " + repr(faults(s)))
    require(not forbidden(s), "forbidden code: " + repr(forbidden(s)))
    rejected = 0
    for scope, name, required, mutant in controls:
        changed = dict(s)
        changed[scope] = apply(s[scope], [{"before": required, "after": mutant}])
        require(name in faults(changed), "predicate mutant survived " + name)
        rejected += 1
    blocked = 0
    for scope, needle in R["forbidden"]:
        changed = dict(s)
        changed[scope] += "\n" + needle
        require((scope, needle) in forbidden(changed), "forbidden injection survived")
        blocked += 1

    b, q, c, p = (s[x] for x in ("begin", "submit", "commit", "post"))
    require(b.index("let start = try importedRecordAuthority.snapshot") <
            b.index("let checked = await AtlasSourceCheck.loadBundle") <
            b.index("exactVerifiedNoteVersion(start.version, current.version)") <
            b.index("verifiedNoteReady[ticket.key] = VerifiedNoteState"), "begin source/version order")
    require(q.index("verifiedNoteReady.removeValue") <
            q.index("let checked = await AtlasSourceCheck.loadBundle") <
            q.index("exactVerifiedNoteVersion(current.version, state.version)") <
            q.index("exactVerifiedEvidence(fresh.row, row)") <
            q.index("written = try commitVerifiedNote"), "submission source/version order")
    tail = q[q.index("exactVerifiedEvidence(fresh.row, row)"):q.index("written = try commitVerifiedNote")]
    require("await " not in code(tail) and "await " not in code(c), "await at final commit boundary")
    require(c.count("latest.annotate(") == 2 and s["coordinator"].count("latest.annotate(") == 2,
            "extra or missing note writes")
    require(p.index("let reconcile = Task<") < p.index("await AtlasSourceCheck.reloadAfterVerifiedNote") <
            p.index("self.exactVerifiedNoteVersion(current.version, written.version)") <
            p.index("return .committed(reloaded)"), "post-commit confirmation order")
    print(f"{len(controls)} positive source predicates, {rejected} predicate mutants and {blocked} forbidden call injections rejected; order constraints confirmed.")

def main():
    require(len(sys.argv) == 2, "usage: verify.py <exact frozen checkout root>")
    public, outputs = reconstruct(pathlib.Path(sys.argv[1]))
    verify_source(outputs)
    print(f"{len(public)} exact stock/prior blob pins; prior combined store and graph reconstructed; two final candidates and inverse checked.")
    print("No Swift compile, actual UI, UserDefaults, cross-process storage or product activation claim.")

if __name__ == "__main__":
    main()
