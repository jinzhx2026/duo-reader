"""Prepare the reviewed test-only Swift copies from the donor's reconstructed fixtures."""
import hashlib
import json
import os
from pathlib import Path
import sys


def check(ok):
    if not ok:
        raise ValueError("ABRUPT_PREPARE_BLOCKED")


def blob(b):
    return hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()


def edit(old, pairs, wanted, n):
    check(type(pairs) is list and len(pairs) == n)
    b = old
    for a, z in pairs:
        a, z = a.encode(), z.encode()
        check(a != z and a and z and b.count(a) == 1)
        b = b.replace(a, z, 1)
    check(blob(b) == wanted)
    reverse = b
    for a, z in reversed(pairs):
        a, z = a.encode(), z.encode()
        check(reverse.count(z) == 1)
        reverse = reverse.replace(z, a, 1)
    check(reverse == old)
    return b


def main():
    check(len(sys.argv) == 4)
    src, specpath, out = map(Path, sys.argv[1:])
    spec = json.loads(specpath.read_text())
    selected = {
        "ReadingRecord": "28a8c7d20c95ba40627394c6268f5e69f039d305",
        "StrictReadingRecordJSON": "3a2a54704be4f57a427b50cbc50f1a45dabf8464",
        "LibraryTexts": "a23da62f5e8fdc6b1e89899b8347fa7d6cf6dcd4",
        "ReadingWindow": "df8464470469fd4fa812c326450d657ce5c6f25c",
        "ReaderLayout": "4672ad29ff316274d0978520928bb2db875239a4",
    }
    origins = {
        "helper": "4baee7a7f29efee4e31ff955d580f441688fb272",
        "fixture": "469ca55783504bff905a2e788526e8f06391794f",
    }
    generated = {
        "helper": "ed4ff1221598ba49946d2c7f9480d296e99e88b1",
        "fixture": "c8ac0aad368b4e70916cc744e2c7c1ba46358f26",
    }
    check(set(spec) == {"scope","base_commit","donor_ci_commit","donor_ci_workflow_blob",
                        "source_pins_blob","selected_five","original","derived","edits"})
    check(spec["scope"] == "DORMANT_LINUX_COOPERATING_PRIVATE_FILE_ABRUPT_PROCESS_ONLY")
    check(spec["base_commit"] == "d47c8fd55d278680c34cc37ed590ad9e1f20786b")
    check(spec["donor_ci_commit"] == "5beee5355b5ffe85c6f8686aebf1faa7d0fb9656")
    check(spec["donor_ci_workflow_blob"] == "bde9ace01f856d391a34670ed78b541f97b9917d")
    check(spec["source_pins_blob"] == "c96c46fafc169a934ad53d3d34581d0117e579ac")
    check(spec["selected_five"] == selected and spec["original"] == origins and spec["derived"] == generated)
    check(set(spec["edits"]) == {"helper","fixture"})
    pins = {q+".swift": h for q,h in selected.items()}
    pins.update({"IsolatedRecordFile.swift": origins["helper"],
                 "FileRecordProcessReceiptChecks.swift": origins["fixture"]})
    base = {q:(src/q).read_bytes() for q in pins}
    check(all(blob(base[q]) == pins[q] for q in pins))
    new = dict(base)
    new["IsolatedRecordFile.swift"] = edit(base["IsolatedRecordFile.swift"], spec["edits"]["helper"], generated["helper"], 5)
    new["FileRecordProcessReceiptChecks.swift"] = edit(base["FileRecordProcessReceiptChecks.swift"], spec["edits"]["fixture"], generated["fixture"], 6)
    os.mkdir(out, 0o700)  # require new caller-owned scratch directory
    for q,b in new.items():
        with (out/q).open("xb") as f:
            f.write(b)
    check(all((src/q).read_bytes() == b for q,b in base.items()))
    check(all((out/q).read_bytes() == b for q,b in new.items()))
    print("ABRUPT_PREPARE_OK exact_reverse=11 source_originals=7")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("ABRUPT_PREPARE_BLOCKED")
        raise SystemExit(1)
