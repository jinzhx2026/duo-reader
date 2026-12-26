"""Two-book combined-only PDF native regression, with distinct source and state checks."""
import base64
import hashlib
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess as sp
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pdf-d09"))
import pdf_d09 as p
d09 = p.d09
OUT = p.OUT
CASE = "DuoReaderUITests/PDFDualRootTests/testTwoBooksRemainIndependent"
B_DIGEST = "44d1d3e2d157d94b5040d0cee88837297365003f3de7ba65496946f0eff314b2"
MARKS = ("dual-export-HarborMixed", "dual-export-Harbor-text",
         "dual-import-HarborMixed", "dual-import-Harbor-text", "dual-a-3-reflow-22",
         "dual-b-1-original", "dual-b-2-default-20", "dual-b-2-reflow-26",
         "dual-a-reopened-22", "dual-a-3-original", "dual-b-reopened-26",
         "dual-a-reopened-original")


def fixtures():
    b = base64.b64decode(b"".join(d09.evidence_file(
        Path("ci/pdf-sdk273/Harbor-text.pdf.b64"), 1_000_000).splitlines()), validate=True)
    p.require(hashlib.sha256(b).hexdigest() == B_DIGEST, "second PDF digest")
    return ((p.DIGEST, p.TITLE, p.fixture()), (B_DIGEST, "Harbor-text", b))


def prepare():
    expected = fixtures()
    d09.verify_combined()
    test = Path("DuoReaderUITests/PDFDualRootTests.swift")
    p.require(not test.exists(), "test already present")
    shutil.copyfile("ci/pdf-dual-d09/PDFDualRootTests.swift", test)
    donor = Path("ci/d09/Donor")
    for name in ("Courier.swift", "project.yml"):
        shutil.copyfile(Path("ci/pdf-dual-d09") / name, donor / name)
    for _, title, raw in expected:
        with (donor / (title + ".pdf")).open("xb") as f:
            f.write(raw)
    shelf = Path("DuoReader/PersonalShelf.swift")
    library = Path("DuoReader/LibraryView.swift")

    def after(path, statement, name):
        body = path.read_text()
        p.require(body.count(statement) == 1, "observer drift")
        indent = statement[:len(statement)-len(statement.lstrip())]
        line = 'try? Data([1]).write(to: FileManager.default.temporaryDirectory.appendingPathComponent("d09-' + name + '"), options: .atomic)'
        path.write_text(body.replace(statement, statement + "\n" + indent + line))

    after(library, "                localPickerOpen = true", "handoff")
    after(shelf, "        picker.delegate = context.coordinator", "created")
    after(shelf, "            resolve(nil)", "cancelled")
    after(library, "            // Includes a swipe dismissal without a document-picker delegate call.", "dismissed")
    statement = "                collection.receive(urls)"
    body = library.read_text()
    p.require(body.count(statement) == 1, "picker callback drift")
    library.write_text(body.replace(statement, statement + """
                let marker = FileManager.default.temporaryDirectory.appendingPathComponent("d09-dual-selected")
                let previous = try? Data(contentsOf: marker)
                let absent = !FileManager.default.fileExists(atPath: marker.path)
                let isA = urls.count == 1 && urls[0].isFileURL && urls[0].lastPathComponent == "HarborMixed.pdf"
                let isB = urls.count == 1 && urls[0].isFileURL && urls[0].lastPathComponent == "Harbor-text.pdf"
                let result = previous == nil && absent && isA ? Data([1]) :
                    (previous == Data([1]) && isB ? Data([1, 2]) : Data([255]))
                try? result.write(to: marker, options: .atomic)"""))
    decoder = Path("ci/phone_decode.swift")
    text = decoder.read_text()
    p.require(text.count('["01-categories", "02-tools"]') == 1, "decoder drift")
    decoder.write_text(text.replace('["01-categories", "02-tools"]', json.dumps(p.CLIPS)))


def library(data, expected):
    root = data / "Library/Application Support/Collection"
    flags = dict(callback=False, byte_match=False, catalog=False, persisted_page_mode=False)
    try:
        flags["callback"] = d09.evidence_file(data / "tmp/d09-dual-selected", 2) == b"\x01\x02"
    except (OSError, RuntimeError):
        pass
    try:
        flags["byte_match"] = all(d09.evidence_file(root / (digest + ".pdf"), len(raw)) == raw
                                  for digest, _, raw in expected)
    except (OSError, RuntimeError):
        pass
    try:
        catalog = d09.read_json(root / "index.json")
        rows = catalog["volumes"]
        p.require(isinstance(rows, list) and len(rows) == 2 and all(isinstance(row, dict) for row in rows)
                  and catalog.get("removed") in (None, []), "dual fresh catalog")
        flags["catalog"] = all(sum(all(row.get(k) == v for k, v in
            dict(id=digest, title=title, file=digest + ".pdf", source=None).items()) for row in rows) == 1
            for digest, title, _ in expected)
    except (OSError, RuntimeError, ValueError, TypeError, KeyError):
        pass
    try:
        prefs = plistlib.loads(d09.evidence_file(data / "Library/Preferences/com.jin.duoreader.plist", 4 << 20))
        a, b = (json.loads(prefs["owned." + digest + ".pdf-v1"], object_pairs_hook=d09.unique_pairs)
                for digest, _, _ in expected)
        def anchor(v, page, reflow, points):
            return (isinstance(v, dict) and set(v) <= {"page", "reflow", "points", "line"}
                    and type(v.get("page")) is int and v["page"] == page
                    and v.get("reflow") is reflow and type(v.get("points")) is int and v["points"] == points
                    and (v.get("line") is None or (type(v["line"]) is int and v["line"] >= 0)))
        flags["persisted_page_mode"] = anchor(a, 2, False, 22) and anchor(b, 1, True, 26)
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, plistlib.InvalidFileException):
        pass
    return flags


def collect():
    data = Path(sp.check_output(["xcrun", "simctl", "get_app_container", os.environ["PHONE_UDID"],
                                 "com.jin.duoreader", "data"], text=True).strip())
    flags = library(data, fixtures())
    lifecycle = {name: d09.lifecycle_marker(data / "tmp" / ("d09-" + name))
                 for name in ("handoff", "created", "cancelled", "dismissed")}
    lifecycle["selected"] = flags["callback"]
    if not d09.absent(data / "tmp/d09-cancelled"):
        lifecycle["cancelled"] = True
    checks = dict(flags, lifecycle=lifecycle)
    (OUT / "checks.json").write_text(json.dumps(checks))
    p.successful_checks(checks)


def validate(hevc=False):
    p.CASE, p.MARKS = CASE, MARKS
    p.validate(hevc=hevc)


if __name__ == "__main__":
    if sys.argv[1] == "record":
        d09.CASE = CASE
        d09.record(sys.argv[2])
    else:
        {"prepare": prepare, "collect": collect, "validate": validate, "validate-hevc": lambda: validate(hevc=True)}[sys.argv[1]]()
