#!/usr/bin/env python3
"""Exact in-memory A09 fixed trail ideal-fit draft; no checkout or compiler changes."""
import hashlib
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
R = json.loads((HERE / "recipe.json").read_text(encoding="utf-8"))

def assert_ok(ok, message):
    if not ok:
        raise ValueError(message)

def blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def one(source, before, after):
    assert_ok(bool(before) and source.count(before) == 1, "missing/nonunique hunk: " + before[:100])
    return source.replace(before, after, 1)

def replay(source, edits, reverse=False):
    if reverse:
        for item in reversed(edits):
            source = one(source, item["after"], item["before"])
    else:
        for item in edits:
            source = one(source, item["before"], item["after"])
    return source

def parse_caption_hunks(patch):
    # Exact pinned predecessor patch, retaining all unchanged context.
    items = []
    for section in re.split(r"^@@[^\n]*\n", patch, flags=re.M)[1:]:
        lines = section.splitlines(keepends=True)
        assert_ok(all(line[:1] in (" ", "+", "-") for line in lines), "unexpected hunk syntax")
        items.append({"before": "".join(line[1:] for line in lines if line[:1] in (" ", "-")),
                      "after": "".join(line[1:] for line in lines if line[:1] in (" ", "+"))})
    assert_ok(len(items) == 3, "prior caption hunk count")
    return items

def scopes(s):
    start = s.index("    private func readingTrail(")
    fixed = s.index("    private func fixedPage(", start)
    overlay = s.index("            Spacer(minLength: 0)\n                .frame(maxWidth: .infinity)\n                .overlay(alignment: .bottomLeading)", fixed)
    end = s.index("            HStack(spacing: 9)", overlay)
    return {"trail": s[start:fixed], "overlay": s[overlay:end]}

def canvas(s):
    t = scopes(s)["trail"]
    begin = t.index("            Canvas { ctx, size in")
    end = t.index("            Text(", begin)
    return t[begin:end]

def violations(s):
    out = []
    for scope, name, term, expected in R["controls"]:
        if s[scope].count(term) != expected:
            out.append(name)
    for scope, term in R["forbidden"]:
        if term in s[scope]:
            out.append(scope + "/" + term)
    return out

def run(root):
    stock = {}
    for name, sha in R["context_pins"].items():
        data = (root / name).read_bytes()
        assert_ok(blob(data) == sha, "context blob mismatch: " + name)
        stock[name] = data.decode("utf-8", "strict")
    old = stock[R["file"]]
    assert_ok(blob(old.encode()) == R["input_sha"], "wrong input")
    new = replay(old, R["edits"])
    assert_ok(blob(new.encode()) == R["output_sha"], "output blob mismatch")
    assert_ok(replay(new, R["edits"], reverse=True) == old, "inverse mismatch")
    assert_ok(new[:new.index("    private func readingTrail(")] == old[:old.index("    private func readingTrail(")], "continuous renderer or other prefix changed")
    assert_ok(canvas(new) == canvas(old), "Canvas path/track changed")
    cap_edits = parse_caption_hunks(stock[R["prior_caption_patch"]])
    previous = replay(old, cap_edits)
    assert_ok(blob(previous.encode()) == R["caption_on_stock_sha"], "prior caption replay mismatch")
    assert_ok(replay(previous, cap_edits, reverse=True) == old, "prior inverse mismatch")
    combined = replay(previous, R["edits"])
    assert_ok(blob(combined.encode()) == R["combined_caption_then_fit_sha"], "combined replay mismatch")
    assert_ok(replay(combined, R["edits"], reverse=True) == previous, "combined inverse mismatch")
    assert_ok(canvas(combined) == canvas(previous), "combined Canvas changed")
    assert_ok("FixedTrailCaption.value(page: page, count: book.pages.count, annotations: annotations)" in scopes(combined)["trail"], "count correction lost")
    s = scopes(new)
    assert_ok(not violations(s), "missing controls: " + str(violations(s)))
    killed = 0
    for scope, name, term, expected in R["controls"]:
        mutant = dict(s)
        mutant[scope] = mutant[scope].replace(term, "/* missing predicate */", 1)
        assert_ok(name in violations(mutant), "predicate mutant survived: " + name)
        killed += 1
    for scope, term in R["forbidden"]:
        mutant = dict(s)
        mutant[scope] += "\n" + term
        assert_ok(scope + "/" + term in violations(mutant), "forbidden mutant survived: " + term)
        killed += 1
    assert_ok(not violations(scopes(combined)), "combined controls changed")
    print(f"{len(stock)} exact context pins; stock and prior-caption combined forward/inverse source replay; "
          f"{len(R['controls'])} positive predicates; {killed} deliberate mutants rejected.")
    print("Source only. No SwiftUI measurement, rendering, AX, native or physical result.")

if __name__ == "__main__":
    assert_ok(len(sys.argv) == 2, "usage: verify.py <exact frozen checkout>")
    run(pathlib.Path(sys.argv[1]))
