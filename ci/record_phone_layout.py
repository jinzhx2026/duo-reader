"""One real single-display iPhone, two event-gated original recordings."""
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess as sp
import sys
import time

from record_shelf76 import OUT, RUNTIME, clip, event, require, shell, wait_for

CASE = "DuoReaderUITests/PhoneLayoutTests/testCategoriesAndPaper"
NAMES = ("01-categories", "02-tools")
SIM = ["xcrun", "simctl"]


def select(inventory, runtimes):
    matching = [r for r in runtimes if r["identifier"] == RUNTIME
                and r["version"] == "27.3" and r.get("isAvailable") is True]
    require(len(matching) == 1, "iOS 27.3 unavailable")
    types = [t["identifier"] for t in inventory if t["name"] == "iPhone 17"]
    require(len(types) == 1, "Need exactly one iPhone 17 device type")
    supported = matching[0].get("supportedDeviceTypes")
    if supported is not None:
        require(any(d["identifier"] == types[0] for d in supported), "Incompatible iPhone 17")
    return types[0]


def panel(mapping):
    sections = re.split(r"(?m)^[ \t]*\((\d+)\) +([^\n:]+):[ \t]*$", mapping)
    internal = [(n, name.strip(), body)
                for n, name, body in zip(sections[1::3], sections[2::3], sections[3::3])
                if re.search(r"(?m)^\s*Screen Type:\s*Integrated\s*$", body)]
    require(len(internal) == 1, "Expected exactly one integrated display")
    n, name, body = internal[0]
    size = re.search(r"Pixel Size:\s*\{(\d+),\s*(\d+)\}", body)
    require(re.fullmatch(r"LCD(?:-\d+)?", name) and re.search(r"(?m)^\s*Screen ID:\s*" + n + r"\s*$", body)
            and size and 0 < int(size[1]) < int(size[2]), "Invalid portrait LCD mapping")
    return n, [int(size[1]), int(size[2])]


def confirm(devices, udid, kind, model, ios):
    rows = [d for d in devices.get(RUNTIME, []) if d["udid"] == udid]
    require(len(rows) == 1 and rows[0]["state"] == "Booted" and rows[0]["isAvailable"]
            and rows[0]["deviceTypeIdentifier"] == kind and model == "iPhone18,3"
            and ios == "27.3", "Expected a booted iPhone 17 running iOS 27.3")
    return rows[0]


def main():
    OUT.mkdir(exist_ok=True)
    require(shell("xcodebuild", "-version").splitlines() == ["Xcode 27.3", "Build version 27C47"]
            and shell("xcrun", "--sdk", "iphonesimulator", "--show-sdk-version") == "27.3",
            "Xcode 27.3 / 27C47 and simulator SDK 27.3 required")
    inventory = json.loads(shell(*SIM, "list", "devicetypes", "-j"))["devicetypes"]
    runtimes = json.loads(shell(*SIM, "list", "runtimes", "-j"))["runtimes"]
    kind = select(inventory, runtimes)
    if sys.argv[1:] == ["create"]:
        print(sp.check_output([*SIM, "create", "PhoneLayout", kind, RUNTIME],
                              text=True, timeout=90).strip())
        return
    require(len(sys.argv) == 2 and Path(sys.argv[1]).is_file()
            and sys.argv[1].endswith(".xctestrun"), "Need one compiled test bundle")
    udid = os.environ["PHONE_UDID"]
    devices = json.loads(shell(*SIM, "list", "devices", "-j"))["devices"]
    model = shell(*SIM, "getenv", udid, "SIMULATOR_MODEL_IDENTIFIER")
    ios = shell(*SIM, "getenv", udid, "SIMULATOR_RUNTIME_VERSION")
    device = confirm(devices, udid, kind, model, ios)
    io = [*SIM, "io", udid]
    mapping = shell(*io, "enumerate")
    (OUT / "displays.txt").write_text(mapping)
    screen, pixels = panel(mapping)
    evidence = dict(udid=udid, runtime=RUNTIME, ios=ios, model=model, kind=kind,
                    state=device["state"], display=screen, pixels=pixels, case=CASE)
    (OUT / "phone.json").write_text(json.dumps(evidence, indent=2))
    print("PHONE", evidence, flush=True)
    root = Path(device["dataPath"]) / "Containers/Data/Application"
    require(Path(device["dataPath"]).is_dir() and not any(OUT.glob("*.mp4")), "Need fresh phone proof")
    command = ["xcodebuild", "test-without-building", "-xctestrun", sys.argv[1],
               "-destination", "platform=iOS Simulator,id=" + udid, "-parallel-testing-enabled", "NO",
               "-resultBundlePath", str(OUT / "Phone.xcresult"), "-only-testing:" + CASE]
    since = time.time()
    test = sp.Popen(command)
    try:
        first = wait_for(test, root, "*/Documents/phone-layout-*/01-categories.start", since)
        for name in NAMES:
            start = wait_for(test, first.parent, name + ".start", since)
            clip(name, io, screen, test, start)
        require(test.wait(timeout=100) == 0, "XCTest failed")
        require(panel(shell(*io, "enumerate")) == (screen, pixels), "LCD mapping changed")
    finally:
        if test.poll() is None:
            try:
                test.wait(timeout=75)
            except sp.TimeoutExpired:
                test.terminate()
                test.wait(timeout=15)


if __name__ == "__main__":
    try:
        main()
    finally:
        for movie in OUT.glob("*.mp4"):
            event(movie.stem, "original", sha256=hashlib.sha256(movie.read_bytes()).hexdigest())
