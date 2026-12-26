"""Prepare/collect one isolated, rebased PDF Files test (not a product seed)."""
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
FIXTURE = Path("ci/pdf-d09/HarborMixed.pdf")
DIGEST = "a6b1ee916155dfbda20ab44d0231ee914ce64377f6dc7ff68bd93aabece73cf5"
CASE = "DuoReaderUITests/PDFRootTests/testExportMixedAndReopen"
TITLE = "HarborMixed"
CLIPS = d09.CLIPS
POSTIMAGES = {
    "Config/Inbox.swift": "4891b7ece67e9aa9d17c432b6d1d3470fcbd34a5068ab9e86f09f2956f68fea2",
    "DuoReader/CollectionStore.swift": "9201640b7a86cecbe5f055d6b41d9635f3b681751ad8a26ed195e8377573676b",
    "DuoReader/PersonalShelf.swift": "489db905a9e1706acd64b0079d3a2fbe84e6f79a738e82959c8abc9dd940c600",
    "DuoReader/ShelfView.swift": "1c8fb9ea5d63ea7a702bafbbd38866579618d8de9e4b6c0d3a384ff5717b9cb8",
    "DuoReader/LibraryView.swift": "34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1",
    "DuoReader/PDFVolume.swift": "0c27b3bd9d767eece3c3d919b68e10d46c36ea4ee269105378a6fb6b623c0a0f",
}
MARKS = ("pdf-original-page1", "pdf-size-20", "pdf-size-22", "pdf-scan-page2",
         "pdf-reopened-page2", "pdf-page3-reflow-preserved", "pdf-explicit-original-preserved")


def require(ok, reason):
    d09.require(ok, reason)


def fixture(path=FIXTURE):
    data = d09.evidence_file(path, 1_000_000)
    require(hashlib.sha256(data).hexdigest() == DIGEST, "PDF input digest")
    return data


OLD_FONT = r"""                        Stepper("\(anchor.points) 磅", value: $anchor.points, in: 16...34, step: 2)
                            .fixedSize().accessibilityIdentifier("pdf-size")"""
NEW_FONT = r"""                        Text("\(anchor.points) 磅")
                            .font(.subheadline).monospacedDigit()
                            .accessibilityIdentifier("pdf-size")
                        HStack(spacing: 0) {
                            Button { anchor.points = max(16, anchor.points - 2) } label: {
                                Image(systemName: "minus").frame(minWidth: 44, minHeight: 44)
                            }
                            .accessibilityLabel("减小字号").accessibilityIdentifier("pdf-decrease")
                            .disabled(anchor.points <= 16)
                            Divider().frame(height: 20)
                            Button { anchor.points = min(34, anchor.points + 2) } label: {
                                Image(systemName: "plus").frame(minWidth: 44, minHeight: 44)
                            }
                            .accessibilityLabel("增大字号").accessibilityIdentifier("pdf-increase")
                            .disabled(anchor.points >= 34)
                        }
                        .buttonStyle(.plain)
                        .background(.quaternary, in: Capsule())"""


def font_controls(source):
    """Isolated candidate revision: explicit native buttons replace Stepper only."""
    require(source.count(OLD_FONT) == 1 and NEW_FONT not in source, "PDF font control drift")
    return source.replace(OLD_FONT, NEW_FONT)


def prepare(combined=False):
    fixture()
    if combined:
        d09.verify_combined()
    else:
        for path, sha in POSTIMAGES.items():
            require(hashlib.sha256(Path(path).read_bytes()).hexdigest() == sha, "PDF candidate source drift: " + path)
        # Candidate input hashes above preserve the exact historical rebase. This
        # explicit accessibility revision stays isolated until native acceptance.
        pdf = Path("DuoReader/PDFVolume.swift")
        revised = font_controls(pdf.read_text())
        require(hashlib.sha256(revised.encode()).hexdigest() ==
                "8c84c07f334dce8a4dc1eeb6c7649c3cce553dd68cb2c8f315308b96bef85fa3",
                "PDF accessible font revision drift")
        pdf.write_text(revised)
    test = Path("DuoReaderUITests/PDFRootTests.swift")
    require(not test.exists(), "test already present")
    shutil.copyfile("ci/pdf-d09/PDFRootTests.swift", test)
    # Adapt the donor only. Its separate sandbox exports through real system UI.
    donor = Path("ci/d09/Donor")
    for name in ("Courier.swift", "project.yml", "HarborMixed.pdf"):
        shutil.copyfile(Path("ci/pdf-d09") / name, donor / name)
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
                let matched = urls.count == 1 && urls[0].isFileURL && urls[0].lastPathComponent == "HarborMixed.pdf"
                let marker = FileManager.default.temporaryDirectory.appendingPathComponent("d09-selected")
                try? Data((matched ? "single-match" : "other").utf8).write(to: marker, options: .atomic)"""))
    decoder = Path("ci/phone_decode.swift")
    text = decoder.read_text()
    require(text.count('["01-categories", "02-tools"]') == 1, "decoder drift")
    decoder.write_text(text.replace('["01-categories", "02-tools"]', json.dumps(CLIPS)))


def library(data, expected):
    root = data / "Library/Application Support/Collection"
    marker = data / "tmp/d09-selected"
    file = root / (DIGEST + ".pdf")
    flags = dict(callback=False, byte_match=False, catalog=False, persisted_page_mode=False)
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
                and catalog.get("removed") in (None, []), "PDF fresh catalog")
        flags["catalog"] = all(rows[0].get(k) == v for k, v in
                               dict(id=DIGEST, title=TITLE, file=file.name, source=None).items())
    except (OSError, RuntimeError, ValueError, TypeError, KeyError):
        pass
    try:
        prefs = plistlib.loads(d09.evidence_file(data / "Library/Preferences/com.jin.duoreader.plist", 4 << 20))
        anchor = json.loads(prefs["owned." + DIGEST + ".pdf-v1"], object_pairs_hook=d09.unique_pairs)
        flags["persisted_page_mode"] = (isinstance(anchor, dict) and set(anchor) <= {"page","reflow","points","line"}
                                        and type(anchor.get("page")) is int and anchor["page"] == 0
                                        and anchor.get("reflow") is False and type(anchor.get("points")) is int
                                        and anchor["points"] == 22 and anchor.get("line") is None)
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, plistlib.InvalidFileException):
        pass
    return flags


def successful_checks(checks):
    expected = {"callback", "byte_match", "catalog", "persisted_page_mode", "lifecycle"}
    require(isinstance(checks, dict) and set(checks) == expected, "PDF checks schema")
    require(all(checks[k] is True for k in expected - {"lifecycle"}), "PDF preserved storage")
    d09.successful_checks({k: v for k, v in checks.items() if k != "persisted_page_mode"})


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
                failedTests=0, skippedTests=0).items()) and "failedTests" in summary, "PDF XCTest")
    phone = d09.read_json(OUT / "phone.json")
    require(all(phone.get(k) == v for k, v in dict(
        case=CASE, runtime="com.apple.CoreSimulator.SimRuntime.iOS-27-3",
        ios="27.3", model="iPhone18,3", kind="com.apple.CoreSimulator.SimDeviceType.iPhone-17",
        state="Booted").items()), "PDF wrong device or case")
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
                any(s.startswith("DECODED " + name + " ") for s in pts), "PDF decode or digest")
    logs = d09.evidence_file(OUT / "run.log", 8 << 20).decode(errors="replace")
    cursor = 0
    for mark in MARKS:
        pos = logs.find("D09 " + mark + " ", cursor)
        require(pos >= cursor, "PDF UI mark missing or out of order: " + mark)
        cursor = pos + len(mark)


if __name__ == "__main__":
    if sys.argv[1] == "record":
        # d09's recorder uses its module CASE; this isolated process sets
        # the explicit PDF case and keeps the original two encrypted clips.
        d09.CASE = CASE
        d09.record(sys.argv[2])
    else:
        {"prepare": prepare, "prepare-combined": lambda: prepare(combined=True),
         "collect": collect, "validate": validate}[sys.argv[1]]()
