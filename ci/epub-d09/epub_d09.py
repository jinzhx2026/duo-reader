"""Prepare/collect one integrated-copy EPUB Files regression (not a product seed)."""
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
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_fixture

OUT = Path("citation-proof")
DIGEST = "c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a"
CASE = "DuoReaderUITests/EPUBRootTests/testExportEPUBSpineAndReopen"
TITLE = "潮汐回声"
AUTHOR = "合成校验"
CLIPS = d09.CLIPS
POSTIMAGES = {
    "Config/Inbox.swift": "ed76eb40fbda000c4a19b5d47a756cde1eded075bf3d9b281c8d513a7f8914b0",
    "DuoReader/CollectionStore.swift": "a71644bf98e6f9e80f0f7f3c933a49a6c41f08c201edb37061ff515ef372874c",
    "DuoReader/PersonalShelf.swift": "1b9555becbbe838f5ccf274f44d3ba9f5723f8e8de6157dbc7f0ee904f08c6e5",
    "DuoReader/ImportedBook.swift": "d098731768523ace0776ff706931c3291a2692314e4bb73b551c1f503f2f2afa",
    "DuoReader/LibraryView.swift": "34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1",
    "DuoReader/ShelfView.swift": "d04bd137f36bbf3adeb0caef4c7a579ededb42aed054715a081eadb909aaf478",
}
MARKS = ("epub-ink-0", "epub-ink-7", "epub-ink-8", "epub-ink-15", "epub-spine-order",
         "epub-reopen", "epub-ink-15", "epub-nonzero-reopened")


def require(ok, reason):
    d09.require(ok, reason)


def fixture(raw=None):
    data = build_fixture.build() if raw is None else raw
    require(hashlib.sha256(data).hexdigest() == DIGEST, "EPUB input digest")
    return data


def prepare(combined=False):
    input_bytes = fixture()
    if combined:
        d09.verify_combined()
    else:
        for path, sha in POSTIMAGES.items():
            require(hashlib.sha256(Path(path).read_bytes()).hexdigest() == sha, "EPUB candidate source drift: " + path)
    test = Path("DuoReaderUITests/EPUBRootTests.swift")
    require(not test.exists(), "test already present")
    shutil.copyfile("ci/epub-d09/EPUBRootTests.swift", test)
    # Adapt the donor only. Its separate sandbox exports through real system UI.
    donor = Path("ci/d09/Donor")
    for name in ("Courier.swift", "project.yml"):
        shutil.copyfile(Path("ci/epub-d09") / name, donor / name)
    with (donor / "PocketOrbit.epub").open("xb") as f:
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
                let matched = urls.count == 1 && urls[0].isFileURL && urls[0].lastPathComponent == "PocketOrbit.epub"
                let marker = FileManager.default.temporaryDirectory.appendingPathComponent("d09-selected")
                try? Data((matched ? "single-match" : "other").utf8).write(to: marker, options: .atomic)"""))
    decoder = Path("ci/phone_decode.swift")
    text = decoder.read_text()
    require(text.count('["01-categories", "02-tools"]') == 1, "decoder drift")
    decoder.write_text(text.replace('["01-categories", "02-tools"]', json.dumps(CLIPS)))


def library(data, expected):
    root = data / "Library/Application Support/Collection"
    marker = data / "tmp/d09-selected"
    file = root / (DIGEST + ".epub")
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
                and catalog.get("removed") in (None, []), "EPUB fresh catalog")
        flags["catalog"] = all(rows[0].get(k) == v for k, v in
                               dict(id=DIGEST, title=TITLE, author=AUTHOR, file=file.name, source=None).items())
    except (OSError, RuntimeError, ValueError, TypeError, KeyError):
        pass
    try:
        prefs = plistlib.loads(d09.evidence_file(data / "Library/Preferences/com.jin.duoreader.plist", 4 << 20))
        anchor = prefs["owned." + DIGEST + ".paragraph"]
        flags["persisted_reading"] = type(anchor) is int and 8 <= anchor < 16
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, plistlib.InvalidFileException):
        pass
    return flags


def successful_checks(checks):
    expected = {"callback", "byte_match", "catalog", "persisted_reading", "lifecycle"}
    require(isinstance(checks, dict) and set(checks) == expected, "EPUB checks schema")
    require(all(checks[k] is True for k in expected - {"lifecycle"}), "EPUB preserved storage")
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


def validate():
    successful_checks(d09.read_json(OUT / "checks.json"))
    summary = d09.read_json(OUT / "summary.json")
    require(summary["result"] == "Passed" and all(type(summary.get(k, 0)) is int and
            summary.get(k, 0) == v for k, v in dict(totalTestCount=1, passedTests=1,
                failedTests=0, skippedTests=0).items()) and "failedTests" in summary, "EPUB XCTest")
    phone = d09.read_json(OUT / "phone.json")
    require(all(phone.get(k) == v for k, v in dict(
        case=CASE, runtime="com.apple.CoreSimulator.SimRuntime.iOS-27-3",
        ios="27.3", model="iPhone18,3", kind="com.apple.CoreSimulator.SimDeviceType.iPhone-17",
        state="Booted").items()), "EPUB wrong device or case")
    events = [json.loads(row,object_pairs_hook=d09.unique_pairs) for row in
              d09.evidence_file(OUT / "clips.jsonl", 128 << 10).decode().splitlines()]
    require(all(e.get("clip") in CLIPS for e in events), "unexpected clip")
    pts = d09.evidence_file(OUT / "pts.txt", 4 << 20).decode().splitlines()
    for name in CLIPS:
        rows = [e for e in events if e["clip"] == name]
        require([e["phase"] for e in rows] == ["request","ready","released","result","stop","original"],
                "incomplete clip")
        require(d09.movie_digest(OUT / (name + ".mp4")) == rows[-1]["sha256"] and
                any(s.startswith("DECODED " + name + " ") for s in pts), "EPUB decode or digest")
    logs = d09.evidence_file(OUT / "run.log", 8 << 20).decode(errors="replace")
    cursor = 0
    for mark in MARKS:
        pos = logs.find("D09 " + mark + " ", cursor)
        require(pos >= cursor, "EPUB UI mark missing or out of order: " + mark)
        cursor = pos + len(mark)


if __name__ == "__main__":
    if sys.argv[1] == "record":
        # d09's recorder uses its module CASE; this isolated process sets
        # the explicit EPUB case and keeps the original two encrypted clips.
        d09.CASE = CASE
        d09.record(sys.argv[2])
    else:
        {"prepare": prepare, "prepare-combined": lambda: prepare(combined=True),
         "collect": collect, "validate": validate}[sys.argv[1]]()
