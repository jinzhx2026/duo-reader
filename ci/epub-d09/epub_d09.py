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


RESUME_PRE = "baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89"
RESUME_POST = "77956f1afeb934220c76ddc456588bddcc3b2fcfa77fd110cc7b2d9ac34e0dc7"
RESUME_PATCH = "63864743ce853e0ef4be88b8a41ef6b3e9998dbd519952cd49f1354a2a7c58c2"


def resume_candidate():
    shelf = Path("DuoReader/PersonalShelf.swift")
    patch = Path("ci/epub-resume/position.patch")
    require(hashlib.sha256(shelf.read_bytes()).hexdigest() == RESUME_PRE, "resume input drift")
    require(hashlib.sha256(patch.read_bytes()).hexdigest() == RESUME_PATCH, "resume patch drift")
    rows = sp.check_output(["git", "apply", "--numstat", "-z", str(patch)]).split(b"\0")
    require({row.split(b"\t", 2)[-1] for row in rows if row} == {b"DuoReader/PersonalShelf.swift"},
            "resume patch path drift")
    sp.run(["git", "apply", "--check", "--whitespace=error", str(patch)], check=True)
    sp.run(["git", "apply", "--whitespace=error", str(patch)], check=True)
    require(hashlib.sha256(shelf.read_bytes()).hexdigest() == RESUME_POST, "resume output drift")
    # Passive marker records the exact persisted close position and the
    # already-observed geometry of the subsequent actual restoration.
    body = shelf.read_text()
    old = "        keep(requestedParagraph ?? readingAnchor ?? reading.page)"
    require(body.count(old) == 1, "resume close marker drift")
    body = body.replace(old, old + """
        let savedAnchor = UserDefaults.standard.integer(forKey: key)
        if (0...255).contains(savedAnchor) {
            try? Data([UInt8(savedAnchor)]).write(to: FileManager.default.temporaryDirectory.appendingPathComponent("d09-epub-close-anchor"), options: .atomic)
        }""")
    old = "                                if readingAnchor == target {"
    require(body.count(old) == 1, "resume observed marker drift")
    body = body.replace(old, old + """
                                    let folder = FileManager.default.temporaryDirectory
                                    if FileManager.default.fileExists(atPath: folder.appendingPathComponent("d09-epub-close-anchor").path), (0...255).contains(target) {
                                        try? Data([UInt8(target)]).write(to: folder.appendingPathComponent("d09-epub-restored-anchor"), options: .atomic)
                                    }""")
    shelf.write_text(body)


def return_controls_candidate():
    library = Path("DuoReader/LibraryView.swift")
    patch = Path("ci/epub-return-controls/controls.patch")
    require(hashlib.sha256(library.read_bytes()).hexdigest() ==
            "34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1", "return controls input drift")
    require(hashlib.sha256(patch.read_bytes()).hexdigest() ==
            "040ed3d9f5c6410e41828ea06130a3d49d74daa1beb23c44e859d47c83a53d22", "return controls patch drift")
    rows = sp.check_output(["git", "apply", "--numstat", "-z", str(patch)]).split(b"\0")
    require({row.split(b"\t", 2)[-1] for row in rows if row} == {b"DuoReader/LibraryView.swift"},
            "return controls path drift")
    sp.run(["git", "apply", "--check", "--whitespace=error", str(patch)], check=True)
    sp.run(["git", "apply", "--whitespace=error", str(patch)], check=True)
    require(hashlib.sha256(library.read_bytes()).hexdigest() ==
            "a696137e51e3fff726e08b3d5614978c7fc79af8cc0f1efae6a63530176471ef", "return controls output drift")


def prepare(combined=False, resume=False, return_controls=False):
    input_bytes = fixture()
    require(not resume or combined, "resume requires combined source")
    require(not return_controls or resume, "return controls needs resume candidate")
    if combined:
        d09.verify_combined()
        if resume:
            resume_candidate()
        if return_controls:
            return_controls_candidate()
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


def prepare_hevc_capture(root=Path(".")):
    """Change only the disposable recorder/decoder, never the original movie."""
    recorder = root / "ci/record_shelf76.py"
    decoder = root / "ci/phone_decode.swift"
    before = "ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c"
    decode_before = "0d687f245762a62f8375b1603c233115eeb1a1e6c0bdaf36cb8db28e6e432d9c"
    require(hashlib.sha256(recorder.read_bytes()).hexdigest() == before, "recorder source drift")
    require(hashlib.sha256(decoder.read_bytes()).hexdigest() == decode_before, "decoder source drift")
    code = recorder.read_text()
    old = 'event(name, "request", display=screen, runner=float(start.read_text()))'
    require(code.count(old) == 1 and code.count('"--codec=h264"') == 1, "codec source drift")
    code = code.replace(old, 'event(name, "request", display=screen, codec="hevc", runner=float(start.read_text()))')
    decoder_code = decoder.read_text()
    require(decoder_code.count("kCVPixelFormatType_32BGRA") == 1, "pixel format drift")
    recorder.write_text(code.replace('"--codec=h264"', '"--codec=hevc"'))
    decoder.write_text(decoder_code.replace("kCVPixelFormatType_32BGRA", "kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange"))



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


def resume_evidence(data):
    try:
        a = d09.evidence_file(data / "tmp/d09-epub-close-anchor", 1)
        b = d09.evidence_file(data / "tmp/d09-epub-restored-anchor", 1)
        prefs = plistlib.loads(d09.evidence_file(data / "Library/Preferences/com.jin.duoreader.plist", 4 << 20))
        saved = prefs["owned." + DIGEST + ".paragraph"]
        return len(a) == len(b) == 1 and a == b and 8 <= a[0] < 16 and type(saved) is int and saved == a[0]
    except (OSError, RuntimeError, ValueError, TypeError, KeyError, plistlib.InvalidFileException):
        return False


def successful_checks(checks, resume=False):
    expected = {"callback", "byte_match", "catalog", "persisted_reading", "lifecycle"}
    if resume:
        expected.add("observed_restored_anchor")
    require(isinstance(checks, dict) and set(checks) == expected, "EPUB checks schema")
    require(all(checks[k] is True for k in expected - {"lifecycle"}), "EPUB preserved storage")
    d09.successful_checks({k: v for k, v in checks.items() if k not in {"persisted_reading", "observed_restored_anchor"}})


def collect(resume=False):
    data = Path(sp.check_output(["xcrun","simctl","get_app_container",os.environ["PHONE_UDID"],
                                 "com.jin.duoreader","data"],text=True).strip())
    flags = library(data, fixture())
    if resume:
        flags["observed_restored_anchor"] = resume_evidence(data)
    lifecycle = {name: d09.lifecycle_marker(data / "tmp" / ("d09-" + name), name == "selected")
                 for name in ("handoff", "created", "cancelled", "dismissed", "selected")}
    if not d09.absent(data / "tmp/d09-cancelled"):
        lifecycle["cancelled"] = True
    checks = dict(flags, lifecycle=lifecycle)
    (OUT / "checks.json").write_text(json.dumps(checks))
    successful_checks(checks, resume=resume)


def validate(resume=False, hevc=False):
    successful_checks(d09.read_json(OUT / "checks.json"), resume=resume)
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
    if resume:
        require(not any(row.startswith("Non-increasing PTS") for row in pts), "non-increasing PTS")
    for name in CLIPS:
        rows = [e for e in events if e["clip"] == name]
        require([e["phase"] for e in rows] == ["request","ready","released","result","stop","original"],
                "incomplete clip")
        if hevc:
            require(rows[0].get("codec") == "hevc", "HEVC recorder evidence missing")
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
         "prepare-resume": lambda: prepare(combined=True, resume=True),
         "prepare-return-controls": lambda: prepare(combined=True, resume=True, return_controls=True),
         "capture-hevc": prepare_hevc_capture,
         "collect": collect, "validate": validate,
         "collect-resume": lambda: collect(resume=True), "validate-resume": lambda: validate(resume=True),
         "validate-resume-hevc": lambda: validate(resume=True, hevc=True)}[sys.argv[1]]()
