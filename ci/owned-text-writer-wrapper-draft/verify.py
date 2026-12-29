#!/usr/bin/env python3
"""Exact dormant owned text wrapper source replay; no checkout or native changes."""
import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
R = json.loads((HERE / "recipe.json").read_text(encoding="utf-8"))

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def blob(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()

def once(s, before, after):
    require(s.count(before) == 1, "nonunique edit anchor: " + before[:120])
    return s.replace(before, after, 1)

def replay(s, edits, inverse=False):
    if inverse:
        return replay(s, [{"before":e["after"],"after":e["before"]} for e in reversed(edits)])
    for e in edits:
        s = once(s, e["before"], e["after"])
    return s

def exact(s, spec):
    require(blob(s) == spec["input_sha"], "wrong input: " + spec["path"])
    out = replay(s, spec["edits"])
    require(blob(out) == spec["output_sha"], "wrong output: " + spec["path"])
    require(replay(out,spec["edits"],inverse=True) == s, "inverse: " + spec["path"])
    return out

def scopes(w, c):
    caller = c[c.index("struct VolumeText: View"):c.index("private struct JacketThumbnail")]
    seam = caller.index("        // BLOCKING LEGACY NOTE SEAM")
    tail = caller.index("        .task {\n            var acquired", seam)
    return {
        "wrapper": w[w.index("    // DORMANT typed imported text wrapper."):w.index("    func url(_ volume:")],
        "caller": caller,
        "fullstore": w,
        "callerNoNote": caller[:seam] + caller[tail:]
    }

def violations(s):
    out = {name for scope,name,term,n in R["controls"] if s[scope].count(term) != n}
    out |= {scope+":"+term for scope,term in R["forbidden"] if term in s[scope]}
    return out

def between(s, start, end):
    require(s.count(start) == 1, "nonunique scope start")
    return s.split(start,1)[1].split(end,1)[0]

def run(root):
    stock = {}
    for path, sha in R["context_pins"].items():
        raw = (root / path).read_bytes()
        require(blob(raw) == sha, "wrong context Git blob: " + path)
        stock[path] = raw.decode("utf-8", errors="strict")
    raw_store = stock["DuoReader/CollectionStore.swift"]
    raw_caller = stock["DuoReader/PersonalShelf.swift"]
    p = R["prior"]
    pdf = json.loads(stock[p["pdf"]])["files"][0]
    strict = json.loads(stock[p["strict"]])["authority"]
    read = next(x for x in json.loads(stock[p["readGate"]])["files"] if x["path"] == "DuoReader/CollectionStore.swift")
    exact(stock[strict["path"]], strict)
    pdf_post = exact(raw_store, pdf)
    exact(raw_store, read)
    combined = replay(replay(pdf_post, strict["edits"]),read["edits"])
    other = replay(replay(replay(raw_store, read["edits"]),pdf["edits"]),strict["edits"])
    require(combined == other and blob(combined) == p["combined_sha"], "prior combined mismatch")
    for order in (pdf["edits"]+strict["edits"]+read["edits"],read["edits"]+pdf["edits"]+strict["edits"]):
        require(replay(combined,order,inverse=True) == raw_store, "prior composition inverse")
    w = exact(combined, R["files"][0])
    c = exact(raw_caller, R["files"][1])
    s = scopes(w,c)
    require(not violations(s), "missing predicates: " + str(violations(s)))
    killed=0
    for scope,name,term,n in R["controls"]:
        mutant=dict(s)
        mutant[scope]=s[scope].replace(term, "/* deliberate mutant */",1)
        require(name in violations(mutant), "predicate mutant survived: " + name)
        killed+=1
    for scope,term in R["forbidden"]:
        mutant=dict(s)
        mutant[scope]+="\n"+term
        require(scope+":"+term in violations(mutant), "forbidden mutant survived: " + term)
        killed+=1
    # Prove the actual note callback is unchanged and blocking, the previous
    # capture/rehash semantics remain unchanged, and NLP is merely relocated.
    note_start = "        .sheet(item: $annotation) { anchor in\n            let i = anchor.page\n            let old = reading.notes[i]"
    require(between(raw_caller,note_start,"        .task {") == between(c,note_start,"        .task {"), "legacy note seam changed")
    capture_start = "    func capture(_ index: Int, key: String, quote: String, terms: [String],"
    require(between(raw_caller,capture_start,"    func matchesFile(") == between(c,capture_start,"    func matchesFile("), "capture changed")
    hash_start = "    func matchesFile(_ url: URL) -> Bool {"
    def hash_body(x):
        return between(x,hash_start,"    func belongs(").split("    nonisolated static func captureSubjects",1)[0].rstrip()
    require(hash_body(raw_caller)==hash_body(c), "file rehash changed")
    old_nlp=between(raw_caller,"    nonisolated private static func subjects(_ excerpt: String) -> [String] {","\n    @EnvironmentObject").strip()
    new_nlp=between(c,"    nonisolated static func captureSubjects(_ excerpt: String) -> [String] {","\n    func belongs(").strip()
    require(old_nlp==new_nlp, "NLP helper body changed")
    require(s["caller"].count("reading.save(key:") == 1, "extra direct legacy write path")
    print(f"{len(stock)} exact context Git blobs; prior PDF/core/read gate composition both orders and inverse; two exact forward/inverse wrapper/caller sources; 4 stock equivalences.")
    print(f"{len(R['controls'])} source predicates, {killed} deliberate predicate/forbidden-call mutants rejected; one unchanged blocking legacy note callback.")
    print("Source-only: no Swift, Foundation runtime, actual UserDefaults, device, UI, file or durability claim.")

if __name__ == "__main__":
    require(len(sys.argv)==2,"usage: python3 verify.py <exact frozen checkout>")
    run(pathlib.Path(sys.argv[1]))
