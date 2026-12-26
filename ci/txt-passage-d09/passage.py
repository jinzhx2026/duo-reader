"""Pinned real Files TXT → literal search → exact original → source note.
Only existing UI capabilities; no imported data, index or note is injected.
"""
from pathlib import Path
import json
import os
import plistlib
import shutil
import subprocess as sp
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d09"))
import d09

CASE = "DuoReaderUITests/FilesRootTests/testExportPickSearchAndRead"
OUT = d09.OUT
KEY = "owned." + d09.DIGEST
REVISION = "import-1:" + d09.DIGEST
QUOTE = "木船绕过浅滩，驶向灯塔。"
NOTE = "OrbitHarbor source note D09"
EXTRA = {"fresh_catalog", "source_position", "persisted_annotation"}
MARKS = ("save", "reader-select", "reader-returned", "inventory-restored",
         "search-open", "search-negative", "negative-verified", "search-positive",
         "unique-second-paragraph", "search-context", "context-verified",
         "source-navigate", "source-reader-verified", "note-type", "note-save",
         "note-close", "note-and-reader-verified")


def prepare():
    d09.prepare(copy_mode=True, combined=True)
    # d09's existing passive observers / exact donor and decoder setup stay
    # identical. Only replace the generated temporary UI test with this case.
    shutil.copyfile("ci/txt-passage-d09/FilesPassageTests.swift",
                    "DuoReaderUITests/FilesRootTests.swift")


def library(data):
    flags = d09.library(data)
    flags.update({k: False for k in EXTRA})
    try:
        root = data / "Library/Application Support/Collection"
        catalog = d09.read_json(root / "index.json")
        flags["fresh_catalog"] = (flags["catalog"] and len(catalog["volumes"]) == 1
                                  and catalog.get("removed") in (None, []))
    except (OSError, ValueError, TypeError, KeyError, RuntimeError):
        pass
    try:
        prefs = plistlib.loads(d09.evidence_file(
            data / "Library/Preferences/com.jin.duoreader.plist", 4 << 20))
        position = prefs[KEY + ".paragraph"]
        stored = prefs[KEY]
        d09.require(isinstance(stored, bytes), "reading record not Data")
        record = json.loads(stored, object_pairs_hook=d09.unique_pairs)
        flags["source_position"] = (type(position) is int and position == 1
                                    and type(record.get("page")) is int and record["page"] == 1
                                    and type(record.get("paragraphCount")) is int
                                    and record["paragraphCount"] == 2)
        notes = record["annotations"]
        flags["persisted_annotation"] = (
            isinstance(notes, dict) and set(notes) == {"1"} and
            isinstance(notes["1"], dict) and notes["1"].get("text") == NOTE and
            notes["1"].get("quote") == QUOTE and
            notes["1"].get("capturedRevision") == REVISION and
            notes["1"].get("important") is False)
    except (OSError, ValueError, TypeError, KeyError, RuntimeError,
            AttributeError, plistlib.InvalidFileException):
        pass
    return flags


def successful_checks(checks):
    d09.require(isinstance(checks, dict) and EXTRA <= checks.keys() and
                all(checks[k] is True for k in EXTRA), "TXT literal/source/note")
    d09.successful_checks({k: v for k, v in checks.items() if k not in EXTRA})


def collect():
    data = Path(sp.check_output(["xcrun", "simctl", "get_app_container",
                                os.environ["PHONE_UDID"], "com.jin.duoreader", "data"],
                               text=True).strip())
    flags = library(data)
    lifecycle = {name: d09.lifecycle_marker(data / "tmp" / ("d09-" + name), name == "selected")
                 for name in ("handoff", "created", "cancelled", "dismissed", "selected")}
    if not d09.absent(data / "tmp/d09-cancelled"):
        lifecycle["cancelled"] = True
    checks = dict(flags, lifecycle=lifecycle)
    (OUT / "checks.json").write_text(json.dumps(checks))
    successful_checks(checks)


def validate():
    # Reuse the existing exact phone/runtime/case, two original HEVC clips,
    # decode/digests, XCTest and real picker lifecycle checks, not a substitute.
    checks = d09.read_json(OUT / "checks.json")
    successful_checks(checks)
    old_case, old_checks = d09.CASE, d09.successful_checks
    def gate(value):
        old_checks({k: v for k, v in value.items() if k not in EXTRA})
        d09.require(EXTRA <= value.keys() and all(value[k] is True for k in EXTRA),
                    "TXT literal/source/note")
    try:
        d09.CASE, d09.successful_checks = CASE, gate
        d09.validate(hevc=True)
    finally:
        d09.CASE, d09.successful_checks = old_case, old_checks
    logs = d09.evidence_file(OUT / "run.log", 8 << 20).decode(errors="replace")
    cursor = 0
    for mark in MARKS:
        pos = logs.find("D09 " + mark + " ", cursor)
        d09.require(pos >= cursor, "missing or reordered TXT UI event: " + mark)
        cursor = pos + len(mark) + 5


if __name__ == "__main__":
    if sys.argv[1] == "record":
        d09.CASE = CASE
        d09.record(sys.argv[2])
    else:
        {"prepare": prepare, "collect": collect, "validate": validate}[sys.argv[1]]()
