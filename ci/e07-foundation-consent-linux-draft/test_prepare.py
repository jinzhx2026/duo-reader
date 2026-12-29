#!/usr/bin/env python3
"""Source staging controls only; no Swift, Docker, fetch, or workflow execution."""
import shutil
import sys
import tempfile
from pathlib import Path

import prepare as P


def need(condition, message):
    if not condition:
        raise AssertionError(message)


def refuse(action, label):
    try:
        action()
    except ValueError:
        return
    raise AssertionError("unexpected acceptance: " + label)


def test(root, owner):
    entries = [*P.M["patches"], P.M["recipe"], P.M["composition"], *P.M["fixtures"]]
    with tempfile.TemporaryDirectory(prefix="e07-prep-check-") as temp:
        work = Path(temp).resolve()
        stripped = work / "inputs"
        stripped.mkdir()
        for entry in entries:
            data = P.pinned(root.resolve(), entry).encode("utf-8")
            path = stripped / entry["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        local_owner = work / "owner.yml"
        shutil.copyfile(owner, local_owner)
        out = work / "positive"
        P.stage(stripped, local_owner, out)
        need({p.name for p in out.iterdir()} == set(P.M["outputs"]), "positive inventory")
        need(all(P.blob((out / name).read_bytes()) == digest
                 for name, digest in P.M["outputs"].items()), "positive output hash")
        count = 0
        refuse(lambda: P.stage(stripped, local_owner, out), "existing output")
        count += 1
        refuse(lambda: P.stage(stripped, local_owner, stripped / "bad"), "inside inputs")
        need(not (stripped / "bad").exists(), "inside input created")
        count += 1

        def staged_refusal(label):
            blocked = work / "blocked"
            refuse(lambda: P.stage(stripped, local_owner, blocked), label)
            need(not blocked.exists(), "output emitted after " + label)

        for entry in entries:
            path = stripped / entry["path"]
            original = path.read_bytes()
            path.write_bytes(original + b"\n")
            try:
                staged_refusal("changed input " + entry["path"])
            finally:
                path.write_bytes(original)
            count += 1
        original_owner = local_owner.read_bytes()
        local_owner.write_bytes(original_owner + b"\n")
        try:
            staged_refusal("changed owner")
        finally:
            local_owner.write_bytes(original_owner)
        count += 1
        helper = stripped / P.M["helper"]
        helper.parent.mkdir()
        helper.write_text("import Foundation\n", encoding="utf-8")
        try:
            staged_refusal("active helper")
        finally:
            helper.unlink()
        count += 1
        first = stripped / entries[0]["path"]
        original = first.read_bytes()
        identical_external = work / "exact-patch"
        identical_external.write_bytes(original)
        first.unlink()
        first.symlink_to(identical_external)
        try:
            staged_refusal("symlink to exact patch")
        finally:
            first.unlink()
            first.write_bytes(original)
        count += 1
        refused_out = work / "symlink-output"
        refused_out.symlink_to(work / "nonexistent")
        refuse(lambda: P.stage(stripped, local_owner, refused_out), "dangling output symlink")
        need(not (work / "nonexistent").exists(), "symlink target created")
        count += 1
        # Real positive stage after every refusal, ensuring no stale mutation.
        P.stage(stripped, local_owner, work / "positive-final")
        need(count == 15, "refusal count")
    print("E07 source preparation: 2 exact positive stages + 15 refusals; Swift unexecuted.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: test_prepare.py frozen-inputs owner-workflow")
    test(Path(sys.argv[1]), Path(sys.argv[2]))
