#!/usr/bin/env python3
"""A09 three existing candidates: exact in-memory composition only."""
import hashlib
import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
M = json.loads((HERE / "manifest.json").read_bytes())
SPREAD = "DuoReader/SpreadReader.swift"
CONTINUOUS = "DuoReader/ContinuousReader.swift"


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def blob(s):
    b = s.encode("utf-8", "strict")
    return hashlib.sha1(b"blob " + str(len(b)).encode("ascii") + b"\0" + b).hexdigest()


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


def edit(s, edits, reverse=False):
    for a, b in reversed(edits) if reverse else edits:
        if reverse:
            a, b = b, a
        need(a and s.count(a) == 1, "exact hunk anchor " + a[:50])
        s = s.replace(a, b, 1)
    return s


def verify(root):
    raw = {}
    for p, h in M["pins"].items():
        path = root / p
        need(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root),
             "unsafe input " + p)
        s = path.read_bytes().decode("utf-8", "strict")
        need(blob(s) == h, "source pin " + p)
        raw[p] = s
    dest = root / M["helper_destination"]
    need(not dest.exists() and not dest.is_symlink(), "helper already active")
    fit = json.loads(raw[M["steps"]["fit"]])
    es = {
        "caption": patch_edits(raw[M["steps"]["caption"]], SPREAD),
        "fit": [(e["before"], e["after"]) for e in fit["edits"]],
        "tail": patch_edits(raw[M["steps"]["tail"]], SPREAD),
    }
    need({k: len(v) for k, v in es.items()} == M["spread_hunks"], "hunk count")
    need(fit["input_sha"] == M["pins"][SPREAD] and
         blob(edit(raw[SPREAD], es["fit"])) == fit["output_sha"], "standalone fit pin")
    census = {tuple(row["order"]): row for row in M["spread_orders"]}
    need(set(census) == set(itertools.permutations(es)), "all six order census")
    accepted = []
    for order, row in census.items():
        s = raw[SPREAD]
        legal = order.index("caption") < order.index("fit")
        failure = None
        completed = []
        for step in order:
            try:
                nxt = edit(s, es[step])
            except ValueError as e:
                failure = (step, str(e))
                break
            need(edit(nxt, es[step], True) == s, "partial inverse")
            s = nxt
            completed.append(step)
            need(blob(s) == row["hashes"][len(completed)-1], "stage hash")
        need(len(completed) == len(row["hashes"]), "actual stage count")
        if legal:
            need(failure is None and row.get("inverse") is True and
                 blob(s) == M["outputs"][SPREAD], "legal order post")
            accepted.append(s)
        else:
            need(failure is not None and failure[0] == "caption" and failure[1] == row.get("rejected"),
                 "fit-before-caption must reject")
        back = s
        for step in reversed(completed):
            back = edit(back, es[step], True)
        need(back == raw[SPREAD], "full successful prefix inverse")
    need(len(accepted) == 3 and all(s == accepted[0] for s in accepted), "same three legal posts")
    ce = patch_edits(raw[M["steps"]["tail"]], CONTINUOUS)
    need(len(ce) == M["continuous_hunks"], "ContinuousReader two hunks")
    continuous = edit(raw[CONTINUOUS], ce)
    need(blob(continuous) == M["outputs"][CONTINUOUS] and
         edit(continuous, ce, True) == raw[CONTINUOUS], "continuous exact forward/inverse")
    helper = raw[M["helper_source"]]
    need(blob(helper) == M["outputs"][M["helper_destination"]], "unchanged helper hash")
    # Never emit these outputs. The future independent target filelist
    # must include the actual unchanged helper, not an omitted side file.
    print("A09 source-only: 3 legal orders, 3 rejected fit-before-caption orders;")
    print("SpreadReader, ContinuousReader, and exact dormant helper pins verified in memory.")
    print("No product writes, Swift, native, rendering, workflow or owner execution.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify.py <frozen-public-input-root>")
    verify(Path(sys.argv[1]).resolve())
