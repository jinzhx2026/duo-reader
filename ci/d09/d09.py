"""Run only from a disposable, pinned checkout. No URL is sent to the reader."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess as sp
import sys

OUT = Path("citation-proof")
CASE = "DuoReaderUITests/FilesRootTests/testExportPickAndRead"
EXPECTED = "落潮时分，白鹭停在石桥尽头。\n木船绕过浅滩，驶向灯塔。\n".encode()
DIGEST = "6d97c23a7da31503ece1749e3d25700cfb6f2b945820502de4eda78330412e17"
CLIPS = ("01-export", "02-import")


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def prepare():
    require(hashlib.sha256(EXPECTED).hexdigest() == DIGEST, "fixture")
    test = Path("DuoReaderUITests/FilesRootTests.swift")
    require(not test.exists(), "test already present")
    shutil.copyfile("ci/d09/FilesRootTests.swift", test)
    # Only in this build directory. Observe the actual callback without reading,
    # substituting, granting access to or forwarding any additional URLs.
    shelf = Path("DuoReader/PersonalShelf.swift")
    require(hashlib.sha256(shelf.read_bytes()).hexdigest() ==
            "4ba0f5b5cbc71fb45d9baa3a9ec53b406e80820fdf35702603bbc33b0157ec9c", "picker drift")
    old = "case .success(let urls): store.receive(urls)"
    body = shelf.read_text()
    require(body.count(old) == 1, "picker callback")
    shelf.write_text(body.replace(old, '''case .success(let urls):
                    let matched = urls.count == 1 && urls[0].isFileURL && urls[0].lastPathComponent == "OrbitHarbor.txt"
                    store.receive(urls)
                    let marker = FileManager.default.temporaryDirectory.appendingPathComponent("d09-selected")
                    try? Data((matched ? "single-match" : "other").utf8).write(to: marker, options: .atomic)'''))
    decoder = Path("ci/phone_decode.swift")
    text = decoder.read_text()
    require(text.count('["01-categories", "02-tools"]') == 1, "decoder drift")
    decoder.write_text(text.replace('["01-categories", "02-tools"]', json.dumps(CLIPS)))


def record(bundle):
    sys.path.insert(0, str(Path("ci").resolve()))
    import record_phone_layout as phone
    import record_shelf76 as recorder
    # The existing recorder looks for the literal first start marker.
    original = phone.wait_for

    def wait(test, folder, pattern, since):
        if pattern == "*/Documents/phone-layout-*/01-categories.start":
            pattern = "*/Documents/phone-layout-*/01-export.start"
        return original(test, folder, pattern, since)

    phone.wait_for, phone.CASE, phone.NAMES = wait, CASE, CLIPS
    sys.argv = ["record_phone_layout.py", bundle]
    try:
        phone.main()
    finally:
        for stem in CLIPS:
            movie = OUT / (stem + ".mp4")
            if movie.is_file():
                recorder.event(stem, "original", sha256=hashlib.sha256(movie.read_bytes()).hexdigest())


def library(data):
    root = data / "Library/Application Support/Collection"
    marker = data / "tmp/d09-selected"
    file = root / (DIGEST + ".txt")
    flags = dict(callback=False, byte_match=False, catalog=False)
    if marker.is_file():
        flags["callback"] = marker.read_bytes() == b"single-match"
    if file.is_file() and not file.is_symlink() and file.stat().st_size == len(EXPECTED):
        flags["byte_match"] = file.read_bytes() == EXPECTED
    try:
        rows = json.loads((root / "index.json").read_bytes())["volumes"]
        matches = [r for r in rows if r["id"] == DIGEST or r["title"] == "OrbitHarbor"]
        flags["catalog"] = len(matches) == 1 and all(matches[0].get(k) == v for k, v in
            dict(id=DIGEST, title="OrbitHarbor", file=file.name, source=None).items())
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return flags


def collect():
    data = Path(sp.check_output(["xcrun", "simctl", "get_app_container", os.environ["PHONE_UDID"],
                               "com.jin.duoreader", "data"], text=True).strip())
    flags = library(data)
    (OUT / "checks.json").write_text(json.dumps(flags))
    require(all(flags.values()), "selection or stored book")


def validate():
    summary = json.loads((OUT / "summary.json").read_text())
    require(summary["result"] == "Passed" and summary["passedTests"] == 1
            and summary["failedTests"] == 0 and not summary.get("skippedTests", 0), "XCTest")
    require(json.loads((OUT / "phone.json").read_text())["case"] == CASE, "wrong case")
    events = [json.loads(row) for row in (OUT / "clips.jsonl").read_text().splitlines()]
    pts = (OUT / "pts.txt").read_text().splitlines()
    for name in CLIPS:
        rows = [e for e in events if e["clip"] == name]
        require([e["phase"] for e in rows] == ["request","ready","released","result","stop","original"],
                "incomplete clip")
        digest = hashlib.sha256((OUT / (name + ".mp4")).read_bytes()).hexdigest()
        require(digest == rows[-1]["sha256"] and any(s.startswith("DECODED " + name + " ") for s in pts),
                "decode or digest")


if __name__ == "__main__":
    if sys.argv[1] == "record":
        record(sys.argv[2])
    else:
        {"prepare": prepare, "collect": collect, "validate": validate}[sys.argv[1]]()
