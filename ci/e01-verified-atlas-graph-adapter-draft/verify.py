#!/usr/bin/env python3
"""Exact dormant graph recipe replay; no checkout writes or Swift execution."""
import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
RECIPE = json.loads((HERE / "recipe.json").read_text(encoding="utf-8"))

def fail(message):
    raise ValueError(message)

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()

def verify_text(text, sha, label):
    if git_blob(text.encode("utf-8")) != sha:
        fail(f"{label}: exact blob changed")
    return text

def read(root, path, sha):
    raw = (root / path).read_bytes()
    if git_blob(raw) != sha:
        fail(f"{path}: exact input blob changed")
    return raw.decode("utf-8", errors="strict")

def once(text, before, after):
    if text.count(before) != 1:
        fail("nonunique or missing recipe anchor")
    return text.replace(before, after, 1)

def replay(root, entries, initial):
    outputs = dict(initial)
    for entry in entries:
        name = entry["path"]
        if name in outputs:
            old = verify_text(outputs[name], entry["input_sha"], name)
        else:
            old = read(root, name, entry["input_sha"])
        new = old
        for edit in entry["edits"]:
            new = once(new, edit["before"], edit["after"])
        verify_text(new, entry["output_sha"], name)
        back = new
        for edit in reversed(entry["edits"]):
            back = once(back, edit["after"], edit["before"])
        if back != old:
            fail(f"{name}: inverse differs")
        outputs[name] = new
    return outputs

def between(text, first, last):
    if text.count(first) != 1 or text.count(last) != 1:
        fail("scope anchor changed")
    return text.split(first, 1)[1].split(last, 1)[0]

def main():
    if len(sys.argv) != 2:
        fail("usage: python3 verify.py <exact checkout root>")
    root = pathlib.Path(sys.argv[1])
    for name, sha in RECIPE["context_pins"].items():
        read(root, name, sha)
    prior_path = RECIPE["prior_recipe"]
    prior = json.loads(read(root, prior_path, RECIPE["context_pins"][prior_path]))
    for name, sha in prior["context_pins"].items():
        read(root, name, sha)
    previous = replay(root, prior["files"], {})
    candidate = replay(root, RECIPE["files"], previous)
    graph_name = "DuoReader/KnowledgeMap.swift"
    graph = candidate[graph_name]
    stock_graph = read(root, graph_name, RECIPE["files"][0]["input_sha"])
    atlas_name = "DuoReader/AtlasBookDirectory.swift"
    atlas = candidate[atlas_name]
    gate_name = "DuoReader/AtlasTopicCheck.swift"
    gate = candidate[gate_name]
    stock_gate = read(root, gate_name, RECIPE["files"][2]["input_sha"])

    if graph.split("struct KnowledgeMap {")[0] != stock_graph.split("struct KnowledgeMap {")[0]:
        fail("legacy ReadingSource type changed")
    old_loop = between(stock_graph, "        var documents = [Passage]()", "        passages = documents")
    new_loop = between(graph, "        var documents = [Passage]()", "        return documents")
    if old_loop != new_loop:
        fail("legacy document projection changed")
    rank_start = "    private static func rank"
    rank_end = "    // Extract one sentence"
    if between(stock_graph, rank_start, rank_end) != between(graph, rank_start, rank_end):
        fail("ranking recurrence changed")
    if atlas.split("// Read-only bridge")[0] != previous[atlas_name].split("struct AtlasBookDirectory: View")[0]:
        fail("prior verified bundle changed")
    if atlas.split("struct AtlasBookDirectory: View")[1] != previous[atlas_name].split("struct AtlasBookDirectory: View")[1]:
        fail("stock AtlasBookDirectory UI changed")
    if gate.split("        for hit in hits where")[1] != stock_gate.split("        for hit in hits where")[1]:
        fail("stock gate predicates changed")

    adapter = between(atlas, "// Read-only bridge", "struct AtlasBookDirectory: View")
    graph_row = between(graph, "    struct VerifiedRow: Equatable {", "    // The bundled")
    scopes = {"graph": graph[graph.index("struct KnowledgeMap {"):], "adapter": adapter, "topic": gate}
    checks = RECIPE["source_controls"]
    def invalid(values):
        return {c["name"] for c in checks if values[c["scope"]].count(c["required"]) != 1}
    if invalid(scopes):
        fail(f"source predicates: {invalid(scopes)}")
    killed = 0
    for c in checks:
        mutant = dict(scopes)
        mutant[c["scope"]] = once(mutant[c["scope"]], c["required"], c["rejected"])
        if c["name"] not in invalid(mutant):
            fail(f"survived predicate mutant {c['name']}")
        killed += 1

    def forbidden(text, fields):
        return {item for item in fields if item in text}
    structural_mutants = 0
    for scope, field in ((adapter, "forbidden_adapter_calls"), (graph_row, "forbidden_graph_fields")):
        fields = RECIPE[field]
        if forbidden(scope, fields):
            fail(f"forbidden contents: {forbidden(scope, fields)}")
        for item in fields:
            if item not in forbidden(scope + "\n" + item, fields):
                fail(f"mutation survived {item}")
            structural_mutants += 1
    print(f"{len(prior['files'])} prior + {len(RECIPE['files'])} exact forward/inverse source replays; "
          f"{len(RECIPE['context_pins'])} context blob pins + prior recipe context; "
          f"{len(checks)} exact positive predicates; {killed} predicate and {structural_mutants} structural mutants rejected; "
          "6 stock/prior equivalence comparisons.")
    print("Source-only; no Swift compile, app caller activation, UI or durable write claim.")

if __name__ == "__main__":
    main()
