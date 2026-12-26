"""Actual Files Share or OS Open smoke only; no direct product receive or fixture seed."""
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess as sp
import sys

CI = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(CI / "d09"), str(CI / "epub-d09"), str(CI)]
import d09
import check_route

OUT = Path("citation-proof")
BUNDLE = "com.jin.duoreader"
GROUP = "group.com.jin.duoreader"
CASES = {
    "share": "DuoReaderUITests/NativeShareTests/testFilesShareTXTAndRead",
    "open": "DuoReaderUITests/NativeShareTests/testFilesOpenTXTAndRead",
}
MARKS = {
    "share": ("export", "save", "files-root", "share-file", "share-sheet",
              "share-extension", "share-receipt", "share-complete", "enter",
              "inventory", "share-collected", "read", "original-text", "listen-enabled"),
    "open": ("export", "save", "open-files-root", "open-file", "open-with-menu",
             "open-reader", "open-reader-foreground", "enter", "inventory",
             "open-collected", "read", "original-text", "listen-enabled"),
}
SOURCE_TITLE = "OrbitHarbor"
DIGEST = d09.DIGEST
EXPECTED = d09.EXPECTED
OPEN_MARKER = "d09-os-open-observed"
CLIPS = d09.CLIPS


def require(ok, reason):
    d09.require(ok, reason)


def prepare(route):
    # Caller has already run combined + route patch checks and applied the
    # exact route.patch in a fresh disposable checkout. No app test seed.
    check_route.verify_paths(Path("."), check_route.POST)
    require(hashlib.sha256(EXPECTED).hexdigest() == DIGEST, "fixture bytes")
    test = Path("DuoReaderUITests/NativeShareTests.swift")
    require(d09.absent(test), "test path already exists")
    shutil.copyfile(CI / "share-route-draft/NativeShareTests.swift", test)
    # Only the Open route needs passive onOpenURL association proof. Observe
    # after the unchanged real callback, never call it from the harness.
    if route == "open":
        p = Path("DuoReader/DuoReaderApp.swift")
        t = p.read_text()
        old = "            .onOpenURL { collection.receive([$0]) }"
        new = """            .onOpenURL { url in
                collection.receive([url])
                let marker = FileManager.default.temporaryDirectory.appendingPathComponent("d09-os-open-observed")
                let exact = url.isFileURL && url.lastPathComponent == "OrbitHarbor.txt"
                let first = !FileManager.default.fileExists(atPath: marker.path)
                try? Data([exact && first ? 1 : 255]).write(to: marker, options: .atomic)
            }"""
        require(t.count(old) == 1, "OS route observer drift")
        p.write_text(t.replace(old, new))
    decoder = Path("ci/phone_decode.swift")
    text = decoder.read_text()
    require(text.count('["01-categories", "02-tools"]') == 1, "decoder drift")
    decoder.write_text(text.replace('["01-categories", "02-tools"]', json.dumps(CLIPS)))
    import epub_d09
    epub_d09.prepare_hevc_capture()


def container(kind):
    udid = os.environ["PHONE_UDID"]
    require(re.fullmatch(r"[0-9A-Fa-f-]{36}", udid), "unexpected device ID")
    # get_app_container returns a path for the exact installed bundle/group.
    raw = sp.check_output(
        ["xcrun", "simctl", "get_app_container", udid, BUNDLE, kind],
        text=True, timeout=25).strip()
    p = Path(raw)
    require(p.is_absolute() and p.is_dir(), "app container unavailable")
    resolved = p.resolve(strict=True)
    prefix = Path.home() / "Library/Developer/CoreSimulator/Devices" / udid / "data/Containers"
    expected = (prefix / ("Shared/AppGroup" if kind == GROUP else "Data/Application")).resolve()
    require(resolved.parent == expected, "wrong device/container identity")
    return resolved


def inbox_entries(group):
    inbox = group / "BookInbox"
    if d09.absent(inbox):
        return []
    require(stat.S_ISDIR(inbox.lstat().st_mode), "unsafe group inbox")
    return list(inbox.iterdir())


def pre_share(group):
    """Receipt snapshot before cold reader launch. Read only."""
    files = inbox_entries(group)
    require(len(files) == 1, "expected exactly one staged group book")
    item = files[0]
    require(item.suffix == ".txt", "staged extension disagrees")
    require(stat.S_ISREG(item.lstat().st_mode), "staging is not a regular file")
    match = d09.evidence_file(item, len(EXPECTED)) == EXPECTED
    require(match, "group staged byte mismatch")
    # Neutral receipt only: do not persist any path or raw source.
    return {"one_staged": True, "bytes_match": True}


def record(route, bundle):
    import record_phone_layout as phone
    d09.CASE = CASES[route]
    original = phone.clip

    def observed(name, *args):
        if name == "02-import":
            # Test is blocked at its 02 start marker; app hasn't launched.
            # This is the only pre-collect snapshot, not an app or fixture write.
            group = container(GROUP)
            if route == "share":
                pre = pre_share(group)
            else:
                require(not inbox_entries(group), "unexpected Share before OS-open")
                pre = {"group_initially_empty": True}
            (OUT / "share-pre.json").write_text(json.dumps(pre, sort_keys=True))
            print("SHARE_PRE", route, json.dumps(pre), flush=True)
        return original(name, *args)

    phone.clip = observed
    try:
        d09.record(bundle)
    finally:
        phone.clip = original


def flags(route, data, group, pre):
    root = data / "Library/Application Support/Collection"
    archive = root / (DIGEST + ".txt")
    result = dict(prelaunch=False, archive_bytes=False, catalog=False,
                  no_pending=False, group_drained=False, route_marker=False)
    result["prelaunch"] = (pre == {"one_staged": True, "bytes_match": True}
                           if route == "share" else pre == {"group_initially_empty": True})
    try:
        result["archive_bytes"] = d09.evidence_file(archive, len(EXPECTED)) == EXPECTED
    except (OSError, RuntimeError):
        pass
    try:
        catalog = d09.read_json(root / "index.json")
        rows = catalog["volumes"]
        result["catalog"] = (isinstance(rows, list) and len(rows) == 1 and
            isinstance(rows[0], dict) and catalog.get("removed") in (None, []) and
            all(rows[0].get(k) == v for k,v in dict(id=DIGEST, title=SOURCE_TITLE,
            file=archive.name, source=None).items()))
    except (OSError, RuntimeError, ValueError, KeyError, TypeError):
        pass
    try:
        incoming = root / "Incoming"
        result["no_pending"] = (stat.S_ISDIR(root.lstat().st_mode) and
            (d09.absent(incoming) or stat.S_ISDIR(incoming.lstat().st_mode)
             and not any(incoming.iterdir())))
        result["group_drained"] = not inbox_entries(group)
        marker = data / "tmp" / OPEN_MARKER
        # Share carries independent real shared-inbox evidence; the observer
        # is installed only in the separate Open association build.
        result["route_marker"] = (d09.absent(marker) if route == "share" else
                                  d09.evidence_file(marker,1) == b"\x01")
    except (OSError, RuntimeError):
        pass
    return result


def contract(result):
    expected = {"prelaunch","archive_bytes","catalog","no_pending","group_drained","route_marker"}
    require(isinstance(result,dict) and set(result) == expected and
            all(v is True for v in result.values()), "route storage acceptance")


def collect(route):
    pre = d09.read_json(OUT / "share-pre.json") if (OUT / "share-pre.json").is_file() else {}
    result = flags(route, container("data"), container(GROUP), pre)
    (OUT / "checks.json").write_text(json.dumps(result,sort_keys=True))
    contract(result)


def validate(route):
    # Reuse the original strict recorder/decoder/device/XCTest gate, replacing
    # only storage contract explicitly with the separate Share/Open contract.
    d09.CASE = CASES[route]
    original = d09.successful_checks
    d09.successful_checks = contract
    try:
        d09.validate(hevc=True)
    finally:
        d09.successful_checks = original
    logs = d09.evidence_file(OUT / "run.log",8 << 20).decode(errors="replace")
    cursor = 0
    for mark in MARKS[route]:
        pos = logs.find("D09 " + mark + " ", cursor)
        require(pos >= cursor, "missing route UI mark: " + mark)
        cursor = pos + len(mark)
    require("SHARE_ROUTE_HOST_MATRIX_OK" in logs and
            "SHARE_ROUTE_GENERATED_BUNDLES_OK" in logs, "missing native host/bundle gate")
    require("SHARE_PRE " + route + " " in logs, "missing isolated prelaunch receipt")


if __name__ == "__main__":
    mode, route, *rest = sys.argv[1:]
    require(route in CASES, "unknown route")
    if mode == "record":
        require(len(rest) == 1, "bundle")
        record(route, rest[0])
    else:
        require(not rest, "unexpected args")
        {"prepare":prepare, "collect":collect, "validate":validate}[mode](route)
