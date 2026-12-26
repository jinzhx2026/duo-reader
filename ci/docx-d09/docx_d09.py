"""Prepare/collect one isolated, rebased DOCX Files test (not a product seed)."""
import base64
import hashlib
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess as sp
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d09"))
import d09

OUT = Path("citation-proof")
FIXTURE = Path("ci/docx-sdk273/Harbor.b64")
DIGEST = "8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2"
CASE = "DuoReaderUITests/DOCXRootTests/testExportDOCXAndReopen"
TITLE = "Harbor"
CLIPS = d09.CLIPS
POSTIMAGES = {
    "Config/Inbox.swift": "ada33e6a1a08018b81f2d301195f745136e7956b1a38a8522a3e6487070dd872",
    "DuoReader/CollectionStore.swift": "ccc886bbd2344e6c34f1e99ab7f3831f902fad4c60b69d05cf8706e02fd833e4",
    "DuoReader/PersonalShelf.swift": "88de9b0e4f87fed9ceb558289cfb33c9dd864f24f5a7b01a253341c0270104ed",
    "DuoReader/ImportedBook.swift": "b5c0eb8dcead9bd572595e24e7f2949d9426da6d5403a87cd9fffdb5b00abd0f",
    "DuoReader/LibraryView.swift": "34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1",
}
MARKS = tuple("docx-ink-" + str(i) for i in range(11)) + ("docx-all-11", "docx-reopened-content")


def require(ok, reason):
    d09.require(ok, reason)


def fixture(path=FIXTURE):
    data = base64.b64decode(b"".join(d09.evidence_file(path, 1_000_000).splitlines()), validate=True)
    require(hashlib.sha256(data).hexdigest() == DIGEST, "DOCX input digest")
    return data


def prepare(combined=False):
    input_bytes = fixture()
    if combined:
        d09.verify_combined()
    else:
        for path, sha in POSTIMAGES.items():
            require(hashlib.sha256(Path(path).read_bytes()).hexdigest() == sha, "DOCX candidate source drift: " + path)
    test = Path("DuoReaderUITests/DOCXRootTests.swift")
    require(not test.exists(), "test already present")
    shutil.copyfile("ci/docx-d09/DOCXRootTests.swift", test)
    # Adapt the donor only. Its separate sandbox exports through real system UI.
    donor = Path("ci/d09/Donor")
    for name in ("Courier.swift", "project.yml"):
        shutil.copyfile(Path("ci/docx-d09") / name, donor / name)
    with (donor / "Harbor.docx").open("xb") as f:
        f.write(input_bytes)
    shelf = Path("DuoReader/PersonalShelf.swift")
    library = Path("DuoReader/LibraryView.swift")

    def after(path, statement, name):
        body = path.read_text()
        require(body.count(statement) == 1, "observer drift")
        indent = statement[:len(statement)-len(statement.lstrip())]
        line = 'try? Data([1]).write(to: FileManager.default.temporaryDirectory.appendingPathComponent("d09-' + name + '"), options: .atomic)'
        path.write_text(body.replace(statement, statement + "\n" + indent + line))

    after(library, "                localPickerOpen = true", "handoff")
    after(shelf, "        picker.delegate = context.coordinator", "created")
    after(shelf, "            resolve(nil)", "cancelled")
    after(library, "            // Includes a swipe dismissal without a document-picker delegate call.", "dismissed")
    statement = "                collection.receive(urls)"
    body = library.read_text()
    require(body.count(statement) == 1, "picker callback drift")
    library.write_text(body.replace(statement, statement + """
                let matched = urls.count == 1 && urls[0].isFileURL && urls[0].lastPathComponent == "Harbor.docx"
                let marker = FileManager.default.temporaryDirectory.appendingPathComponent("d09-selected")
                try? Data((matched ? "single-match" : "other").utf8).write(to: marker, options: .atomic)"""))
    decoder = Path("ci/phone_decode.swift")
    text = decoder.read_text()
    require(text.count('["01-categories", "02-tools"]') == 1, "decoder drift")
    decoder.write_text(text.replace('["01-categories", "02-tools"]', json.dumps(CLIPS)))


def library(data, expected):
    root = data / "Library/Application Support/Collection"
    marker = data / "tmp/d09-selected"
    file = root / (DIGEST + ".docx")
    flags = dict(callback=False, byte_match=False, catalog=False, persisted_reading=False)
    try:
        flags["callback"] = d09.evidence_file(marker, 64) == b"single-match"
    except (OSError, RuntimeError):
        pass
    try:
        flags["byte_match"] = d09.evidence_file(file, len(expected)) == expected
    except (OSError, RuntimeError):
        pass
    try:
        catalog = d09.read_json(root / "index.json")
        rows = catalog["volumes"]
        require(isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], dict)
                and catalog.get("removed") in (None, []), "DOCX fresh catalog")
        flags["catalog"] = all(rows[0].get(k) == v for k, v in
                               dict(id=DIGEST, title=TITLE, file=file.name, source=None).items())
    except (OSError, RuntimeError, ValueError, TypeError, KeyError):
        pass
    try:
        prefs = plistlib.loads(d09.evidence_file(data / "Library/Preferences/com.jin.duoreader.plist", 4 << 20))
        anchor = prefs["owned." + DIGEST + ".paragraph"]
        flags["persisted_reading"] = type(anchor) is int and 0 <= anchor < 11
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, plistlib.InvalidFileException):
        pass
    return flags


def successful_checks(checks):
    expected = {"callback", "byte_match", "catalog", "persisted_reading", "lifecycle"}
    require(isinstance(checks, dict) and set(checks) == expected, "DOCX checks schema")
    require(all(checks[k] is True for k in expected - {"lifecycle"}), "DOCX preserved storage")
    d09.successful_checks({k: v for k, v in checks.items() if k != "persisted_reading"})


def collect():
    data = Path(sp.check_output(["xcrun","simctl","get_app_container",os.environ["PHONE_UDID"],
                                 "com.jin.duoreader","data"],text=True).strip())
    flags = library(data, fixture())
    lifecycle = {name: d09.lifecycle_marker(data / "tmp" / ("d09-" + name), name == "selected")
                 for name in ("handoff", "created", "cancelled", "dismissed", "selected")}
    if not d09.absent(data / "tmp/d09-cancelled"):
        lifecycle["cancelled"] = True
    checks = dict(flags, lifecycle=lifecycle)
    (OUT / "checks.json").write_text(json.dumps(checks))
    successful_checks(checks)


def validate(hevc=False):
    successful_checks(d09.read_json(OUT / "checks.json"))
    summary = d09.read_json(OUT / "summary.json")
    require(summary["result"] == "Passed" and all(type(summary.get(k, 0)) is int and
            summary.get(k, 0) == v for k, v in dict(totalTestCount=1, passedTests=1,
                failedTests=0, skippedTests=0).items()) and "failedTests" in summary, "DOCX XCTest")
    phone = d09.read_json(OUT / "phone.json")
    require(all(phone.get(k) == v for k, v in dict(
        case=CASE, runtime="com.apple.CoreSimulator.SimRuntime.iOS-27-3",
        ios="27.3", model="iPhone18,3", kind="com.apple.CoreSimulator.SimDeviceType.iPhone-17",
        state="Booted").items()), "DOCX wrong device or case")
    events = [json.loads(row,object_pairs_hook=d09.unique_pairs) for row in
              d09.evidence_file(OUT / "clips.jsonl", 128 << 10).decode().splitlines()]
    require(all(e.get("clip") in CLIPS for e in events), "unexpected clip")
    pts = d09.evidence_file(OUT / "pts.txt", 4 << 20).decode().splitlines()
    if hevc:
        require(not any(row.startswith("Non-increasing PTS") for row in pts), "non-increasing PTS")
    for name in CLIPS:
        rows = [e for e in events if e["clip"] == name]
        require([e["phase"] for e in rows] == ["request","ready","released","result","stop","original"],
                "incomplete clip")
        if hevc:
            require(rows[0].get("codec") == "hevc", "HEVC recorder evidence missing")
        require(d09.movie_digest(OUT / (name + ".mp4")) == rows[-1]["sha256"] and
                any(s.startswith("DECODED " + name + " ") for s in pts), "DOCX decode or digest")
    logs = d09.evidence_file(OUT / "run.log", 8 << 20).decode(errors="replace")
    cursor = 0
    for mark in MARKS:
        pos = logs.find("D09 " + mark + " ", cursor)
        require(pos >= cursor, "DOCX UI mark missing or out of order: " + mark)
        cursor = pos + len(mark)


if __name__ == "__main__":
    if sys.argv[1] == "record":
        # d09's recorder uses its module CASE; this isolated process sets
        # the explicit DOCX case and keeps the original two encrypted clips.
        d09.CASE = CASE
        d09.record(sys.argv[2])
    else:
        {"prepare": prepare, "prepare-combined": lambda: prepare(combined=True),
         "collect": collect, "validate": validate, "validate-hevc": lambda: validate(hevc=True)}[sys.argv[1]]()
