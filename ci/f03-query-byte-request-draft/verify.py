#!/usr/bin/env python3
"""Offline exact source reconstruction and synthetic UTF-8 request controls.
No writes to product, no Swift execution, no native/UI acceptance.
"""
import hashlib
import json
import pathlib
import sqlite3
import sys
import unicodedata

HERE = pathlib.Path(__file__).resolve().parent
spec = json.loads((HERE / "recipe.json").read_text(encoding="utf-8"))

def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()

def require(condition, name):
    if not condition:
        raise AssertionError(name)
    print("PASS", name)

def apply(data, changes):
    for old, new in changes:
        old, new = old.encode("utf-8"), new.encode("utf-8")
        if data.count(old) != 1:
            raise ValueError("nonunique source anchor")
        data = data.replace(old, new, 1)
    return data

def key(term, revision=1, attempt=0):
    return (revision, attempt, term.strip().encode("utf-8"))

def admit(captured, live, cancelled):
    return not cancelled and captured == live

if len(sys.argv) != 2:
    raise SystemExit("usage: verify.py PATH/TO/PassageSearchView.swift")
source = pathlib.Path(sys.argv[1]).read_bytes()
require(blob(source) == spec["stock_git_blob"], "exact stock source")
changes = spec["replacements"]
candidate = apply(source, changes)
require(blob(candidate) == spec["candidate_git_blob"], "exact candidate source")
require(apply(candidate, [(new, old) for old, new in reversed(changes)]) == source, "exact inverse")
boundary = b"\nprivate func highlighted("
require(candidate.split(boundary, 1)[1] == source.split(boundary, 1)[1], "highlight and original context unchanged")
a, b = "\u00e9", "e\u0301"
require(unicodedata.normalize("NFC", a) == unicodedata.normalize("NFC", b), "canonical equivalence model")
require(key(a) != key(b), "distinct UTF-8 requests")
with sqlite3.connect(":memory:") as db:
    db.execute("CREATE TABLE passages(pos INTEGER, body TEXT)")
    db.executemany("INSERT INTO passages VALUES (?, ?)", [(0, "caf"+a), (1, "caf"+b)])
    def find(term):
        return [row[0] for row in db.execute("SELECT pos FROM passages WHERE instr(CAST(body AS BLOB), CAST(? AS BLOB)) > 0 ORDER BY pos", (term,))]
    require(find(a) == [0], "SQLite exact composed bytes")
    require(find(b) == [1], "SQLite exact decomposed bytes")
require(key(" "+a+"\n") == key(a) and key(" \n") == key(""), "ASCII whitespace trim and empty")
require(key(a, attempt=1) != key(a), "retry generation")
require(key(a, revision=2) != key(a), "collection revision")
require(key("A") != key("a"), "case remains literal")
require(not admit(key(a), key(b), False), "stale success or failure ignored")
require(admit(key(b), key(b), False), "current completion accepted")
require(not admit(key(a), key(a), True), "cancelled A-B-A old task ignored")
require(not admit(key(a), key(a, revision=2), False), "revision change rejects old completion")
require(not admit(key(a), key(a, attempt=1), False), "retry rejects old completion")
require(candidate.count(b"guard self.request == request else { return }") == 2
        and candidate.count(b"guard !Task.isCancelled, self.request == request else { return }") == 2
        and candidate.count(b".task(id: request) { [request] in") == 1
        and candidate.count(b"completed = request") == 1, "captured request and guard anchors")
print("18 offline checks passed (source and models only)")
