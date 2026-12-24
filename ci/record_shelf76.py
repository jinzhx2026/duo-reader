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


def display(mapping):
    parts = re.split(r"(?m)^[ \t]*\((\d+)\) +([^\n:]+):[ \t]*$", mapping)
    lcd = [(n, body) for n, label, body in zip(parts[1::3], parts[2::3], parts[3::3])
           if label.strip() == "LCD"]
    require(len(lcd) == 1, "Missing or ambiguous Duo LCD")
    n, body = lcd[0]
    require(re.search(r"(?m)^\s*Screen ID:\s*" + n + r"\s*$", body)
            and re.search(r"Pixel Size:\s*\{1398,\s*2034\}", body),
            "Unexpected cover ID or dimensions")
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
            end = wait_for(test, start.parent, name + ".end", start.stat().st_mtime)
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
    if only == [prefix + "testShelfReopenPage2"]:
        return ("05-return", "06-reopen")
    require(only == [prefix + "testShelfTurn76"], "Select exactly one supported shelf case")
    return NAMES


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
    screen = display(mapping)
    since = time.time()
    names = selected_clips(command)
    test = sp.Popen(command)
    try:
        first = wait_for(test, root, f"*/Documents/shelf76-*/{names[0]}.start", since)
        for name in names:
            start = wait_for(test, first.parent, name + ".start", since)
            clip(name, io, screen, test, start)
        require(test.wait(timeout=100) == 0, "XCTest failed; inspect xcresult")
        print(f"{len(names)} original(s) saved. Inspect each action and outcome at 1x.")
    finally:
        if test.poll() is None:
            # Give the test time to fail its own handshake and finish the xcresult.
            try:
                test.wait(timeout=75)
            except sp.TimeoutExpired:
                test.terminate()
                test.wait(timeout=15)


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
