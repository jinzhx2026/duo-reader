"""One XCTest. Capture only the actions selected by its exact case name."""
from pathlib import Path
import hashlib
import json
import os
import re
import signal
import subprocess as sp
import sys
import time

OUT = Path("citation-proof")
NAMES = ("01-enter", "02-book", "03-turn76")
RUNTIME = "com.apple.CoreSimulator.SimRuntime.iOS-27-3"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def event(name, phase, **fields):
    with (OUT / "clips.jsonl").open("a") as stream:
        print(json.dumps(dict(clip=name, phase=phase, epoch=time.time(), **fields)), file=stream)


def shell(*args):
    return sp.check_output(args, text=True, stderr=sp.STDOUT, timeout=25).strip()


def display(mapping, panel="LCD"):
    parts = re.split(r"(?m)^[ \t]*\((\d+)\) +([^\n:]+):[ \t]*$", mapping)
    lcd = [(n, body) for n, label, body in zip(parts[1::3], parts[2::3], parts[3::3])
           if label.strip() == panel]
    require(len(lcd) == 1, f"Missing or ambiguous Duo {panel}")
    n, body = lcd[0]
    pixels = {"LCD": (1398, 2034), "LCD-1": (2007, 2853)}[panel]
    size = re.search(r"Pixel Size:\s*\{(\d+),\s*(\d+)\}", body)
    require(re.search(r"(?m)^\s*Screen ID:\s*" + n + r"\s*$", body)
            and size and tuple(map(int, size.groups())) == pixels,
            f"Unexpected {panel} ID or dimensions")
    return n


def wait_for(test, directory, pattern, since):
    limit = time.monotonic() + 650
    while time.monotonic() < limit:
        paths = [p for p in directory.glob(pattern) if p.stat().st_mtime >= since]
        require(len(paths) <= 1, "Multiple active UI runners")
        if paths:
            return paths[0]
        require(test.poll() is None, f"XCTest exited before {pattern}")
        time.sleep(0.10)
    raise TimeoutError(pattern)


def ack(path):
    path.with_name(path.name + ".ack").touch(exist_ok=False)


def clip(name, io, screen, test, start):
    movie = OUT / (name + ".mp4")
    log = OUT / (name + ".log")
    require(not movie.exists(), "Use a fresh proof directory")
    event(name, "request", display=screen, runner=float(start.read_text()))
    with log.open("w") as stream:
        proc = sp.Popen([*io, "recordVideo", "--display=" + screen, "--codec=h264", str(movie)],
                        stdout=stream, stderr=sp.STDOUT, env=dict(os.environ, NSUnbufferedIO="YES"))
        try:
            deadline = time.monotonic() + 32
            while "Recording started" not in log.read_text(errors="replace"):
                require(proc.poll() is None and time.monotonic() < deadline, "Recorder not ready")
                time.sleep(0.1)
            event(name, "ready")
            time.sleep(0.8)  # camera lead-in, never used as a UI assertion
            require(proc.poll() is None and test.poll() is None, "Exited before action")
            ack(start)
            event(name, "released")
            try:
                end = wait_for(test, start.parent, name + ".end", start.stat().st_mtime)
            finally:
                # Preserve the request even when XCTest exits during the native tap.
                tap = start.with_suffix(".tap")
                if name == "13-inner-gate" and tap.exists():
                    event(name, "tap-command", runner=float(tap.read_text()))
            if name == "13-inner-book":
                event(name, "tap-command", runner=float(end.with_suffix(".tap").read_text()))
            event(name, "result", runner=float(end.read_text()))
            time.sleep(0.8)  # retain the resulting state before teardown
        finally:
            alive = proc.poll() is None
            if alive:
                try:
                    proc.send_signal(signal.SIGINT)
                except ProcessLookupError:
                    alive = False
            try:
                proc.wait(timeout=40)
            except sp.TimeoutExpired:
                proc.kill()
                proc.wait()
            event(name, "stop", alive=alive, exit=proc.returncode,
                  size=movie.stat().st_size if movie.exists() else 0)
    require(alive and proc.returncode == 0 and movie.is_file() and movie.stat().st_size > 0,
            f"Missing or interrupted {name}")
    ack(end)


def selected_clips(command):
    only = [arg for arg in command if arg.startswith("-only-testing:")]
    prefix = "-only-testing:DuoReaderUITests/ShelfAtlasTests/"
    if only == [prefix + "testShelfInnerFirstOpen"]:
        return ("13-inner-gate", "13-inner-book")
    if only == [prefix + "testShelfNaturalOpen"]:
        return ("02-book",)
    if only in ([prefix + "testShelfPaperLandings"], [prefix + "testShelfPaperStack"]):
        return ("03-turn76",)
    if only == [prefix + "testShelfInnerAtlasPage2"]:
        return ("12-atlas-inner",)
    if only == [prefix + "testShelfHalfFoldPage2"]:
        return ("09-inner",)
    if only == [prefix + "testShelfFoldPage2"]:
        return ("08-inner",)
    if only == [prefix + "testShelfUnfoldPage2"]:
        return ("07-inner",)
    if only in ([prefix + "testShelfRibbonCloseup"], [prefix + "testShelfRibbonMaterialAudit"]):
        return ("10-shelf-before", "11-shelf-after")
    if only in ([prefix + "testShelfReopenPage2"], [prefix + "testShelfColdReopenPage2"]):
        return ("05-return", "06-reopen")
    require(only == [prefix + "testShelfTurn76"], "Select exactly one supported shelf case")
    return NAMES


def prepare_pair(command, mapping, cover, udid, name):
    # One simctl recorder per device. XCTest must retain its own movie.
    from record_duo import keep_recordings
    inner = display(mapping, "LCD-1")
    require(cover != inner, "Display identifiers collide")
    for flag in ("-xctestrun", "-resultBundlePath", "-destination"):
        require(command.count(flag) == 1, f"Specify exactly one {flag}")
    require(command[command.index("-destination") + 1] == f"platform=iOS Simulator,id={udid}",
            "Test and recorder must target the same Duo")
    plans = list(Path("build/Build/Products").glob("*.xctestrun"))
    require(len(plans) == 1 and plans[0].resolve() == Path(command[command.index("-xctestrun") + 1]).resolve(),
            "Use the one freshly built test plan")
    bundle = Path(command[command.index("-resultBundlePath") + 1])
    require(not bundle.exists() and not (OUT / "clips.jsonl").exists(), "Stale unfold evidence")
    if name != "12-atlas-inner":
        keep_recordings()
    event(name, "mapping", udid=udid, cover=cover, inner=inner)
    return inner, bundle


def export_cover(bundle, case_name, cover_name):
    import shutil
    import tempfile
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory) / "attachments"
        sp.run(["xcrun", "xcresulttool", "export", "attachments", "--path", str(bundle),
                "--output-path", str(folder)], check=True, timeout=90)
        manifest = json.loads((folder / "manifest.json").read_text())
        items = [item for case in manifest
                 if case["testIdentifier"].split("/")[-1].split("(")[0] == case_name
                 for item in case["attachments"] if item["exportedFileName"].endswith(".mp4")]
        require(len(items) == 1, f"Expected one XCTest movie, got {len(items)}; preserve xcresult")
        item = items[0]
        movie = folder / item["exportedFileName"]
        require(movie.stat().st_size > 0, "Empty XCTest movie")
        shutil.copyfile(movie, OUT / (cover_name + ".mp4"))
        event(cover_name, "attachment", timestamp=item.get("timestamp"), file=movie.name)


def check_ribbon(raw, since):
    rows = [line.split("\t", 3) for line in raw.decode().splitlines()]
    require(rows and all(len(r) == 4 and float(r[2]) >= since for r in rows)
            and len({r[0] for r in rows}) == 1, "Stale, incomplete or mixed-process ribbon evidence")
    stages = [r[3] for r in rows]
    require("ribbon-material unlit spineTexture=true" in stages, "Missing unlit spine texture")
    require(all(s in stages for s in ("picked", "reading", "returning", "returned")),
            "Missing pickup, reading or return evidence")
    picked, reading, returning, returned = map(stages.index, ("picked", "reading", "returning", "returned"))
    require(picked < reading < returning < returned, "Unexpected return order")

    def seat(phase, window):
        matches = [s for s in window if s.startswith("ribbon-seat phase=" + phase + " ")]
        require(matches, f"No {phase} seat evidence")
        data = dict(item.split("=", 1) for item in matches[-1].split()[1:])
        after = phase == "after"
        expected = dict(key="reader.sample.mist", slot="book-slot", sameSlot="true", sameBook="true",
                        bookActive="true", seated="true", parts="5", mark=str(int(after)),
                        track=str(after).lower(), ribbonActive=str(after).lower())
        require(expected.items() <= data.items(), f"{phase} seat mismatch: {data}")
        # Page 2 of 12, 104 mm book, 14 mm silk, 34.5 mm usable half travel.
        target = 9/11 if after else 0
        for key, value in (("target", target), ("actual", target), ("x", target * .0345)):
            require(abs(float(data[key]) - value) < .0001, f"{phase}: invalid {key}")
        return data

    before = seat("before", stages[:picked])
    after = seat("after", stages[returning+1:])
    for key in ("lens", "front", "up", "fov"):
        a, b = (list(map(float, row[key].split(","))) for row in (before, after))
        require(len(a) == len(b) == (1 if key == "fov" else 3)
                and all(abs(x-y) <= .0001 for x, y in zip(a, b)), f"View changed: {key}")
    return dict(pid=rows[0][0], before=before, after=after)


def collect_ribbon(sim, udid, since):
    data = Path(shell(*sim, "get_app_container", udid, "com.jin.duoreader", "data"))
    source = data / "tmp/shelf-events.tsv"
    require(source.is_file() and source.stat().st_mtime >= since, "No current shelf-events.tsv")
    raw = source.read_bytes()
    (OUT / "ribbon-seat.tsv").write_bytes(raw)
    pair = check_ribbon(raw, since)
    clips = [json.loads(line) for line in (OUT / "clips.jsonl").read_text().splitlines()]
    times = {(c["clip"], c["phase"]): c["epoch"] for c in clips if c["epoch"] >= since}
    rows = [line.split("\t", 3) for line in raw.decode().splitlines()]
    marks = {r[3].split(" ", 2)[1]: float(r[2]) for r in rows if r[3].startswith("ribbon-seat phase=")}
    require(marks["phase=before"] <= times["10-shelf-before", "result"]
            < times["11-shelf-after", "released"] <= marks["phase=after"]
            <= times["11-shelf-after", "stop"], "Seat evidence outside the action windows")
    event("ribbon-seat", "comparable", sha256=hashlib.sha256(raw).hexdigest(), **pair)


def check_opening(raw, since, clips):
    phases = [c for c in clips if c["clip"] == "02-book" and c["epoch"] >= since]
    require([c["phase"] for c in phases] == ["request", "ready", "released", "result", "stop"],
            "Missing or repeated opening recording")
    expected = ["picked", "opening", "fold-back", "expanding", "reading"]
    rows = [line.split("\t", 3) for line in raw.splitlines() if line]
    seen = [(int(pid), float(uptime), float(epoch), tag) for pid, uptime, epoch, tag in rows
            if float(epoch) >= since and tag in expected + ["withdraw", "spread-fit", "returned"]]
    require([r[3] for r in seen] == expected and len({r[0] for r in seen}) == 1,
            f"Unexpected first-open sequence: {seen}")
    require(all(a[1] < b[1] and a[2] <= b[2] for a, b in zip(seen, seen[1:]))
            and phases[2]["epoch"] <= seen[0][2] <= seen[-1][2] <= phases[3]["epoch"],
            "Opening events out of order or outside recorder handshake")


def inner_window(name, since, clips):
    phases = [c for c in clips if c["clip"] == name and c["epoch"] >= since]
    require([c["phase"] for c in phases] ==
            ["mapping", "request", "ready", "released", "tap-command", "result", "stop"],
            f"Incomplete {name} handshake")
    mapping, request, ready, release, tap, result, stop = phases
    require(mapping["panel"] == "LCD-1" and mapping["inner"] == request["display"]
            and stop["alive"] and stop["exit"] == 0 and stop["size"] > 0, "Incorrect or interrupted inner recording")
    require(request["epoch"] <= ready["epoch"] <= release["epoch"] <= tap["runner"]
            < result["runner"] <= result["epoch"] < stop["epoch"],
            f"Action outside {name} recording window")
    return request["epoch"], tap["runner"], result["runner"], stop["epoch"]


def check_inner_opening(raw, since, clips):
    expected = ["picked", "opening", "spread-fit", "expanding", "reading"]
    rows = [line.split("\t", 3) for line in raw.splitlines() if line]
    gate_tags = ["threshold-shown", "threshold-tap", "threshold-ready", "threshold-dismissed"]
    gate = [(int(pid), float(epoch), tag) for pid, _, epoch, tag in rows
            if float(epoch) >= since and tag in gate_tags + ["entry-source-programmatic"]]
    require([r[2] for r in gate] == gate_tags and len({r[0] for r in gate}) == 1,
            f"Missing or repeated native entry: {gate}")
    _, gate_tap, gate_end, gate_stop = inner_window("13-inner-gate", since, clips)
    require(gate[0][1] <= gate_tap <= gate[1][1] <= gate[2][1] <= gate[3][1] <= gate_end,
            "Native entry outside gate recording")
    book_start, book_tap, book_end, _ = inner_window("13-inner-book", since, clips)
    require(gate_stop <= book_start, "Overlapping inner recordings")
    events = [(int(pid), float(uptime), float(epoch), tag)
              for pid, uptime, epoch, tag in rows if float(epoch) >= since
              and tag in expected + ["withdraw", "fold-back", "returned", "returning"]]
    require([r[3] for r in events] == expected and len({r[0] for r in events}) == 1,
            f"Expected one fresh spread, got {events}")
    require(all(a[1] < b[1] and a[2] <= b[2] for a, b in zip(events, events[1:])),
            "Reordered inner milestones")
    require(gate[0][0] == events[0][0] and book_tap <= events[0][2] < events[-1][2] <= book_end,
            "Changed app process or book opened outside recording")


def main(command):
    OUT.mkdir(exist_ok=True)
    udid = os.environ["DUO_UDID"]
    sim = ["xcrun", "simctl"]
    require(shell("xcodebuild", "-version").splitlines()[0] == "Xcode 27.3"
            and shell("xcrun", "--sdk", "iphonesimulator", "--show-sdk-version") == "27.3",
            "Xcode and simulator SDK 27.3 required")
    devices = json.loads(shell(*sim, "list", "devices", "-j"))["devices"].get(RUNTIME, [])
    device = next((d for d in devices if d["udid"] == udid and d["state"] == "Booted"), None)
    require(device and device.get("deviceTypeIdentifier") == "com.apple.CoreSimulator.SimDeviceType.iPhone-Duo"
            and shell(*sim, "getenv", udid, "SIMULATOR_RUNTIME_VERSION") == "27.3"
            and shell(*sim, "getenv", udid, "SIMULATOR_MODEL_IDENTIFIER") == "iPhone19,4",
            "Expected a booted iPhone Duo 27.3")
    root = Path(device["dataPath"]) / "Containers/Data/Application"
    require(Path(device["dataPath"]).is_dir(), "Simulator data directory inaccessible")
    require(not any(p.exists() for p in OUT.glob("*.mp4")), "Stale capture in proof directory")
    io = [*sim, "io", udid]
    mapping = shell(*io, "enumerate")
    (OUT / "displays.txt").write_text(mapping)
    names = selected_clips(command)
    inner_open = names == ("13-inner-gate", "13-inner-book")
    screen = None if inner_open else display(mapping)
    bundle = None
    pairs = {"07-inner": ("testShelfUnfoldPage2", "07-cover"),
             "08-inner": ("testShelfFoldPage2", "08-cover"),
             "09-inner": ("testShelfHalfFoldPage2", "09-cover")}
    if inner_open:
        for flag in ("-xctestrun", "-resultBundlePath", "-destination"):
            require(command.count(flag) == 1, f"Specify exactly one {flag}")
        plans = list(Path("build/Build/Products").glob("*.xctestrun"))
        require(len(plans) == 1 and plans[0].resolve() ==
                Path(command[command.index("-xctestrun") + 1]).resolve(), "Unexpected test plan")
        require(not Path(command[command.index("-resultBundlePath") + 1]).exists(), "Stale test bundle")
    if inner_open or names in (("02-book",), ("03-turn76",)):
        require(command.count("-destination") == 1 and
                command[command.index("-destination") + 1] == "platform=iOS Simulator,id=" + udid
                and not (OUT / "clips.jsonl").exists(), "Check Duo destination or stale clips")
        require(shell("xcodebuild", "-version").splitlines()[-1] == "Build version 27C47",
                "Expected Xcode 27.3 (27C47)")
        evidence = "opening-device.json" if inner_open or names == ("02-book",) else "paper-device.json"
        (OUT / evidence).write_text(json.dumps(device, indent=2))
    if names == ("12-atlas-inner",):
        screen, _ = prepare_pair(command, mapping, screen, udid, names[0])
    elif len(names) == 1 and names[0] in pairs:
        screen, bundle = prepare_pair(command, mapping, screen, udid, names[0])
    since = time.time()
    test = sp.Popen(command)
    try:
        first = wait_for(test, root, f"*/Documents/shelf76-*/{names[0]}.start", since)
        for name in names:
            start = wait_for(test, first.parent, name + ".start", since)
            if name == "06-reopen" and any(arg.endswith("/testShelfColdReopenPage2") for arg in command):
                app_data = Path(shell(*sim, "get_app_container", udid, "com.jin.duoreader", "data"))
                prior = (app_data / "tmp/shelf-events.tsv").read_bytes()
                require(b"\treturned" in prior and b"\treading" in prior, "First process did not finish reshelving")
                (OUT / "before-restart.tsv").write_bytes(prior)
            if inner_open:
                # Re-read the active panel for each independent take.
                live = shell(*io, "enumerate")
                target = "gate-displays.txt" if name == "13-inner-gate" else "inner-displays.txt"
                (OUT / target).write_text(live)
                screen = display(live, "LCD-1")
                if re.search(r"(?m)^\s*\(\d+\) +LCD:\s*$", live):
                    require(display(live) != screen, "LCD and LCD-1 IDs collide")
                event(name, "mapping", udid=udid, inner=screen, panel="LCD-1", cover="not recorded")
            clip(name, io, screen, test, start)
        require(test.wait(timeout=100) == 0, "XCTest failed; inspect xcresult")
    finally:
        if test.poll() is None:
            # Give the test time to fail its own handshake and finish the xcresult.
            try:
                test.wait(timeout=75)
            except sp.TimeoutExpired:
                test.terminate()
                test.wait(timeout=15)
        if inner_open or names == ("02-book",):
            failed = sys.exc_info()[0] is not None
            try:
                data = Path(shell(*sim, "get_app_container", udid, "com.jin.duoreader", "data"))
                raw = (data / "tmp/shelf-events.tsv").read_bytes()
                (OUT / "opening-events.tsv").write_bytes(raw)
                clips = [json.loads(line) for line in (OUT / "clips.jsonl").read_text().splitlines()]
                validator = check_inner_opening if inner_open else check_opening
                validator(raw.decode(), since, clips)
            except Exception as exc:
                event("inner-first-open" if inner_open else names[0], "unverified", reason=str(exc))
                if not failed:
                    raise
        if names == ("03-turn76",):
            if sys.exc_info()[0] is None:
                data = Path(shell(*sim, "get_app_container", udid, "com.jin.duoreader", "data"))
                (OUT / "turns.jsonl").write_bytes((data / "tmp/turns.jsonl").read_bytes())
        if "-only-testing:DuoReaderUITests/ShelfAtlasTests/testShelfRibbonMaterialAudit" in command:
            failed = sys.exc_info()[0] is not None
            try:
                collect_ribbon(sim, udid, since)
            except Exception as exc:
                event("ribbon-seat", "unverified", reason=str(exc))
                if not failed:
                    raise
        if bundle is not None:
            failed = sys.exc_info()[0] is not None
            try:
                export_cover(bundle, *pairs[names[0]])
            except Exception as exc:
                event(pairs[names[0]][1], "unavailable", reason=str(exc))
                if not failed:
                    raise
    print("Originals saved. Confirm panel content and timing by reviewing each video.")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    finally:
        for movie in sorted(OUT.glob("*.mp4")):
            digest = hashlib.sha256()
            with movie.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            event(movie.stem, "original", sha256=digest.hexdigest())
