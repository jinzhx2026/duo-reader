"""Run only from a disposable, pinned checkout. No URL is sent to the reader."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import stat
import subprocess as sp
import sys

OUT = Path("citation-proof")
CASE = "DuoReaderUITests/FilesRootTests/testExportPickAndRead"
CANCEL_CASE = "DuoReaderUITests/FilesRootTests/testExportCancelTwice"
EXPECTED = "落潮时分，白鹭停在石桥尽头。\n木船绕过浅滩，驶向灯塔。\n".encode()
DIGEST = "6d97c23a7da31503ece1749e3d25700cfb6f2b945820502de4eda78330412e17"
CLIPS = ("01-export", "02-import")


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def verify_combined(root=Path(".")):
    """Only accept the reviewed six-file combination and unchanged LibraryView."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "format-candidates"))
    from check_combined import POST
    expected = dict(POST, **{"DuoReader/LibraryView.swift":
        "34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1"})
    for name, sha in expected.items():
        path = root / name
        require(path.is_file() and not path.is_symlink() and
                hashlib.sha256(path.read_bytes()).hexdigest() == sha, "combined source drift: " + name)


def prepare(copy_mode=False, cancel_mode=False, combined=False):
    require(not (cancel_mode or combined) or copy_mode, "cancellation/combined requires copy mode")
    if combined:
        verify_combined()
    require(hashlib.sha256(EXPECTED).hexdigest() == DIGEST, "fixture")
    test = Path("DuoReaderUITests/FilesRootTests.swift")
    require(not test.exists(), "test already present")
    shutil.copyfile("ci/d09/FilesCancelTests.swift" if cancel_mode else "ci/d09/FilesRootTests.swift", test)
    # The isolated test build records only lifecycle flags and a selection match.
    # Do not open a file, request access or call receive from the observer.
    shelf = Path("DuoReader/PersonalShelf.swift")
    library = Path("DuoReader/LibraryView.swift")
    shelf_sha = ("1b9555becbbe838f5ccf274f44d3ba9f5723f8e8de6157dbc7f0ee904f08c6e5" if copy_mode else
                 "750178e55b4d931ca6598d8ea9b68a0996a214d7619df8d87c99f27d988c5871")
    if not combined:
        require(hashlib.sha256(shelf.read_bytes()).hexdigest() == shelf_sha and
                hashlib.sha256(library.read_bytes()).hexdigest() ==
                "34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1", "picker drift")

    def after(path, statement, name):
        body = path.read_text()
        require(body.count(statement) == 1, "observer drift")
        line = 'try? Data([1]).write(to: FileManager.default.temporaryDirectory.appendingPathComponent("d09-' + name + '"), options: .atomic)'
        indent = statement[:len(statement) - len(statement.lstrip())]
        path.write_text(body.replace(statement, statement + "\n" + indent + line))

    after(library, "                localPickerOpen = true", "handoff")
    after(shelf, "        picker.delegate = context.coordinator", "created")
    after(shelf, "            resolve(nil)", "cancelled")
    if cancel_mode:
        # Passive observer: count delegate cancellations, with malformed/extra
        # callbacks failing closed. No selection, receive, or UI manipulation.
        statement = "            resolve(nil)"
        body = shelf.read_text()
        require(body.count(statement) == 1, "cancel observer drift")
        shelf.write_text(body.replace(statement, statement + """
            let countFile = FileManager.default.temporaryDirectory.appendingPathComponent("d09-cancel-count")
            let previous = try? Data(contentsOf: countFile)
            let count: UInt8
            if let previous {
                count = previous.count == 1 && previous.first == 1 ? 2 : 255
            } else {
                count = FileManager.default.fileExists(atPath: countFile.path) ? 255 : 1
            }
            try? Data([count]).write(to: countFile, options: .atomic)"""))

    after(library, "            // Includes a swipe dismissal without a document-picker delegate call.", "dismissed")
    old = "                collection.receive(urls)"
    body = library.read_text()
    require(body.count(old) == 1, "picker callback")
    library.write_text(body.replace(old, old + """
                let matched = urls.count == 1 && urls[0].isFileURL && urls[0].lastPathComponent == "OrbitHarbor.txt"
                let marker = FileManager.default.temporaryDirectory.appendingPathComponent("d09-selected")
                try? Data((matched ? "single-match" : "other").utf8).write(to: marker, options: .atomic)"""))
    decoder = Path("ci/phone_decode.swift")
    text = decoder.read_text()
    require(text.count('["01-categories", "02-tools"]') == 1, "decoder drift")
    decoder.write_text(text.replace('["01-categories", "02-tools"]', json.dumps(CLIPS)))


def record(bundle, cancel_mode=False):
    sys.path.insert(0, str(Path("ci").resolve()))
    import record_phone_layout as phone
    import record_shelf76 as recorder
    # The existing recorder looks for the literal first start marker.
    original = phone.wait_for

    def wait(test, folder, pattern, since):
        if pattern == "*/Documents/phone-layout-*/01-categories.start":
            pattern = "*/Documents/phone-layout-*/01-export.start"
        return original(test, folder, pattern, since)

    phone.wait_for, phone.CASE, phone.NAMES = wait, CANCEL_CASE if cancel_mode else CASE, CLIPS
    sys.argv = ["record_phone_layout.py", bundle]
    try:
        phone.main()
    finally:
        for stem in CLIPS:
            movie = OUT / (stem + ".mp4")
            if movie.is_file():
                recorder.event(stem, "original", sha256=movie_digest(movie))


def evidence_file(path, limit):
    """Read a bounded regular evidence file, never a linked substitute."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and 0 < before.st_size <= limit, "unsafe evidence file")
        data = f.read(limit + 1)
        after = os.fstat(fd)
        require(len(data) == before.st_size == after.st_size and
                before.st_mtime_ns == after.st_mtime_ns, "evidence changed")
        return data


def movie_digest(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and 0 < before.st_size <= 1024 ** 3, "unsafe movie")
        digest = hashlib.sha256()
        count = 0
        for part in iter(lambda: f.read(1 << 20), b""):
            count += len(part)
            require(count <= before.st_size, "movie changed")
            digest.update(part)
        after = os.fstat(fd)
        require(count == before.st_size == after.st_size and
                before.st_mtime_ns == after.st_mtime_ns, "movie changed")
        return digest.hexdigest()


def unique_pairs(pairs):
    data = {}
    for key, value in pairs:
        require(key not in data, "duplicate JSON key")
        data[key] = value
    return data


def read_json(path, limit=2 << 20):
    return json.loads(evidence_file(path, limit), object_pairs_hook=unique_pairs)


def library(data):
    root = data / "Library/Application Support/Collection"
    marker = data / "tmp/d09-selected"
    file = root / (DIGEST + ".txt")
    flags = dict(callback=False, byte_match=False, catalog=False)
    try:
        flags["callback"] = evidence_file(marker, 64) == b"single-match"
    except (OSError, RuntimeError):
        pass
    try:
        flags["byte_match"] = evidence_file(file, len(EXPECTED)) == EXPECTED
    except (OSError, RuntimeError):
        pass
    try:
        rows = read_json(root / "index.json")["volumes"]
        require(isinstance(rows, list) and all(isinstance(r, dict) and isinstance(r.get("id"), str)
                                              and isinstance(r.get("title"), str) for r in rows), "catalog schema")
        matches = [r for r in rows if r.get("id") == DIGEST or r.get("title") == "OrbitHarbor"]
        flags["catalog"] = len(matches) == 1 and all(matches[0].get(k) == v for k, v in
            dict(id=DIGEST, title="OrbitHarbor", file=file.name, source=None).items())
    except (OSError, ValueError, RuntimeError, KeyError, TypeError):
        pass
    return flags


def lifecycle_marker(path, selected=False):
    try:
        data = evidence_file(path, 64)
        return data in (b"single-match", b"other") if selected else data == b"\x01"
    except (OSError, RuntimeError):
        return False


def successful_checks(checks):
    expected = {"callback", "byte_match", "catalog", "lifecycle"}
    lifecycle = {"handoff": True, "created": True, "cancelled": False,
                 "dismissed": True, "selected": True}
    require(isinstance(checks, dict) and set(checks) == expected, "checks schema")
    require(all(checks[k] is True for k in expected - {"lifecycle"}), "file acceptance")
    actual = checks["lifecycle"]
    require(isinstance(actual, dict) and set(actual) == set(lifecycle) and
            all(actual[k] is v for k, v in lifecycle.items()), "picker lifecycle")



def absent(path):
    try:
        path.lstat()
        return False
    except FileNotFoundError:
        return True


def cancel_library(data):
    root = data / "Library/Application Support/Collection"
    markers = data / "tmp"
    flags = dict(no_callback=False, no_books=False, no_pending=False,
                 empty_catalog=False, exactly_two_cancels=False)
    try:
        require(stat.S_ISDIR(root.lstat().st_mode) and stat.S_ISDIR(markers.lstat().st_mode), "container")
        flags["no_callback"] = absent(markers / "d09-selected")
        flags["exactly_two_cancels"] = evidence_file(markers / "d09-cancel-count", 1) == b"\x02"
    except (OSError, RuntimeError):
        pass
    try:
        require(stat.S_ISDIR(root.lstat().st_mode), "collection")
        flags["no_books"] = all(not f.is_symlink() and f.suffix.lower() not in (".txt", ".epub", ".pdf", ".docx")
                                for f in root.iterdir())
        incoming = root / "Incoming"
        flags["no_pending"] = absent(incoming) or (stat.S_ISDIR(incoming.lstat().st_mode)
                                                    and not any(incoming.iterdir()))
        index = root / "index.json"
        if absent(index):
            flags["empty_catalog"] = True
        else:
            rows = read_json(index)
            flags["empty_catalog"] = (isinstance(rows, dict) and rows.get("volumes") == []
                                       and rows.get("removed") in (None, []))
    except (OSError, RuntimeError, ValueError, TypeError, KeyError):
        pass
    return flags


def successful_cancel_checks(checks):
    expected = {"no_callback", "no_books", "no_pending", "empty_catalog", "exactly_two_cancels", "lifecycle"}
    lifecycle = {"handoff": True, "created": True, "cancelled": True,
                 "dismissed": True, "selected": False}
    require(isinstance(checks, dict) and set(checks) == expected, "cancel checks schema")
    require(all(checks[k] is True for k in expected - {"lifecycle"}), "cancel storage")
    actual = checks["lifecycle"]
    require(isinstance(actual, dict) and set(actual) == set(lifecycle) and
            all(actual[k] is v for k, v in lifecycle.items()), "cancel lifecycle")


def collect(cancel_mode=False):
    data = Path(sp.check_output(["xcrun", "simctl", "get_app_container", os.environ["PHONE_UDID"],
                               "com.jin.duoreader", "data"], text=True).strip())
    flags = cancel_library(data) if cancel_mode else library(data)
    lifecycle = {name: lifecycle_marker(data / "tmp" / ("d09-" + name), name == "selected")
                 for name in ("handoff", "created", "cancelled", "dismissed", "selected")}
    # Presence of a malformed cancellation marker is suspicious, never a pass.
    cancel = data / "tmp/d09-cancelled"
    if not cancel_mode and (cancel.exists() or cancel.is_symlink()):
        lifecycle["cancelled"] = True
    checks = dict(flags, lifecycle=lifecycle)
    (OUT / "checks.json").write_text(json.dumps(checks))
    (successful_cancel_checks if cancel_mode else successful_checks)(checks)


def validate(cancel_mode=False, hevc=False):
    (successful_cancel_checks if cancel_mode else successful_checks)(read_json(OUT / "checks.json"))
    summary = read_json(OUT / "summary.json")
    require(summary["result"] == "Passed" and all(type(summary.get(k, 0)) is int and
            summary.get(k, 0) == v for k, v in dict(totalTestCount=1, passedTests=1,
                failedTests=0, skippedTests=0).items()) and "failedTests" in summary, "XCTest")
    phone = read_json(OUT / "phone.json")
    require(all(phone.get(k) == v for k, v in dict(
        case=CANCEL_CASE if cancel_mode else CASE, runtime="com.apple.CoreSimulator.SimRuntime.iOS-27-3",
        ios="27.3", model="iPhone18,3", kind="com.apple.CoreSimulator.SimDeviceType.iPhone-17",
        state="Booted").items()), "wrong device or case")
    events = [json.loads(row, object_pairs_hook=unique_pairs) for row in
              evidence_file(OUT / "clips.jsonl", 128 << 10).decode().splitlines()]
    require(all(e.get("clip") in CLIPS for e in events), "unexpected clip")
    pts = evidence_file(OUT / "pts.txt", 4 << 20).decode().splitlines()
    if hevc:
        require(not any(row.startswith("Non-increasing PTS") for row in pts), "non-increasing PTS")
    for name in CLIPS:
        rows = [e for e in events if e["clip"] == name]
        require([e["phase"] for e in rows] == ["request","ready","released","result","stop","original"],
                "incomplete clip")
        if hevc:
            require(rows[0].get("codec") == "hevc", "HEVC recorder evidence missing")
        digest = movie_digest(OUT / (name + ".mp4"))
        require(digest == rows[-1]["sha256"] and any(s.startswith("DECODED " + name + " ") for s in pts),
                "decode or digest")


if __name__ == "__main__":
    if sys.argv[1] in ("record", "record-cancel"):
        record(sys.argv[2], cancel_mode=sys.argv[1] == "record-cancel")
    else:
        {"prepare": prepare, "prepare-copy": lambda: prepare(copy_mode=True),
         "prepare-cancel": lambda: prepare(copy_mode=True, cancel_mode=True),
         "prepare-combined": lambda: prepare(copy_mode=True, combined=True),
         "prepare-combined-cancel": lambda: prepare(copy_mode=True, cancel_mode=True, combined=True),
         "collect": collect, "validate": validate,
         "validate-hevc": lambda: validate(hevc=True),
         "collect-cancel": lambda: collect(cancel_mode=True),
         "validate-cancel": lambda: validate(cancel_mode=True),
         "validate-cancel-hevc": lambda: validate(cancel_mode=True, hevc=True)}[sys.argv[1]]()
