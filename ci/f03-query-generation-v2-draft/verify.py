#!/usr/bin/env python3
"""Exact V1->V2 reconstruction; synthetic atomic input generation model.
No product writes, Swift execution, or UI timing claims.
"""
import hashlib
import itertools
import json
import pathlib
import sys
from dataclasses import dataclass

HERE = pathlib.Path(__file__).resolve().parent
spec = json.loads((HERE / "delta.json").read_bytes())
def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()
def require(condition, name):
    if not condition:
        raise AssertionError(name)
    print("PASS", name)
def apply(data, changes):
    for old, new in changes:
        a, b = old.encode("utf-8"), new.encode("utf-8")
        if data.count(a) != 1:
            raise ValueError("nonunique source anchor")
        data = data.replace(a, b, 1)
    return data
def reverse(changes):
    return [(b,a) for a,b in reversed(changes)]
if len(sys.argv) != 3:
    raise SystemExit("usage: verify.py STOCK_SWIFT V1_RECIPE_JSON")
stock, v1_recipe = (pathlib.Path(p).read_bytes() for p in sys.argv[1:])
require(blob(stock) == spec["stock_git_blob"], "exact stock")
require(blob(v1_recipe) == spec["v1_recipe_git_blob"], "exact V1 recipe")
v1_changes = json.loads(v1_recipe)["replacements"]
v1 = apply(stock, v1_changes)
require(blob(v1) == spec["v1_git_blob"], "exact V1")
v2_changes = spec["replacements"]
v2 = apply(v1, v2_changes)
require(blob(v2) == spec["v2_git_blob"], "exact V2")
require(apply(v2, reverse(v2_changes)) == v1, "V2 reverse exact")
require(apply(v1, reverse(v1_changes)) == stock, "V1 reverse exact")
boundary = b"\nprivate func highlighted("
require(v2.split(boundary,1)[1] == stock.split(boundary,1)[1], "matcher presentation/context unchanged")
require(v2.count(b"try Task.checkCancellation()") == stock.count(b"try Task.checkCancellation()")+1
        and b"try await Task.sleep(for: .milliseconds(250))\n                try Task.checkCancellation()" in v2, "cancel after debounce, duration unchanged")
require(b"generation: phrase == current.phraseUTF8 ? current.generation : UUID()" in v2
        and b"guard raw != current.rawUTF8 else { return }" in v2, "source generation anchors")

# deterministic generation token model, not Swift UUID or SwiftUI scheduling.
tokens = itertools.count()
@dataclass(frozen=True)
class Input:
    raw: bytes
    phrase: bytes
    generation: int
def update(current, value):
    raw = value.encode("utf-8")
    if raw == current.raw:
        return current
    phrase = value.strip().encode("utf-8")
    return Input(raw, phrase, current.generation if phrase == current.phrase else next(tokens))
def request(i, revision=1, attempt=0):
    return (revision, attempt, i.generation, i.phrase)
def admit(captured, live, cancelled=False):
    return not cancelled and captured == live
start = Input(b"",b"",next(tokens))
a1 = update(start, "A")
b = update(a1, "B")
a2 = update(b, "A")
require(a1.raw==a2.raw and a1.phrase==a2.phrase and a1.generation!=a2.generation, "A-B-A new generation before any render")
require(not admit(request(a1),request(a2)), "noncancelled old A success rejected")
require(not admit(request(a1),request(a2),False), "noncancelled old A failure rejected")
require(admit(request(a2),request(a2)), "new A success or failure admitted")
require(not admit(request(a2),request(a2),True), "cancelled current token rejects worker and completion")
require(update(a2,"A") is a2, "identical raw input no state update")
space = update(a2," A\n")
require(space.raw != a2.raw and request(space)==request(a2), "trim-only change preserves generation and raw editing")
empty = update(space,"")
require(empty.phrase==b"" and empty.generation != space.generation, "clear changes generation")
blank = update(empty," \n")
require(blank.raw != empty.raw and request(blank)==request(empty), "blank-to-blank no search generation")
require(request(update(blank,"A"))!=request(a2), "return to A after clear fresh")
composed = update(blank,"\u00e9")
decomposed = update(composed,"e\u0301")
require(composed.phrase!=decomposed.phrase and composed.generation!=decomposed.generation, "canonical forms distinct")
require(not admit(request(a2),request(a2,revision=2)), "revision rejects stale")
require(not admit(request(a2),request(a2,attempt=1)), "retry rejects stale")
print("22 offline source/model checks passed")
