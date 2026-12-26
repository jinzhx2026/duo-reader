"""Actual closed iPhone Duo 27.3 Files test. No simulated-hinge substitutions."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys

CI = Path("ci").resolve()
sys.path[:0] = [str(CI/"d09"), str(CI/"epub-d09"), str(CI/"start-ab"), str(CI)]
import d09
import epub_d09
import ab
import record_phone_layout as ph
import record_shelf76 as rec

KIND = "com.apple.CoreSimulator.SimDeviceType.iPhone-Duo"
MODEL = "iPhone19,4"
PIXELS = [1398, 2034]
RUNTIME = "com.apple.CoreSimulator.SimRuntime.iOS-27-3"
TEST_SHA = "e8ec9338c4c210fe47fe383afc921001230d986f7a991cbebb0354e1de0449f0"


def select(inventory, runtimes):
    matching = [r for r in runtimes if r.get("identifier") == RUNTIME and
                r.get("version") == "27.3" and r.get("isAvailable") is True]
    d09.require(len(matching) == 1, "exact Duo runtime required")
    types = [d for d in inventory if d.get("identifier") == KIND and d.get("name") == "iPhone Duo"]
    d09.require(len(types) == 1, "exact Duo device type required")
    supported = matching[0].get("supportedDeviceTypes")
    if supported is not None:
        d09.require(any(row.get("identifier") == KIND for row in supported), "Duo not supported")
    return KIND


def confirm(devices, udid, kind, model, ios):
    rows = [d for d in devices.get(RUNTIME, []) if d.get("udid") == udid]
    d09.require(len(rows) == 1 and rows[0].get("state") == "Booted"
                and rows[0].get("isAvailable") is True
                and rows[0].get("deviceTypeIdentifier") == KIND
                and kind == KIND and model == MODEL and ios == "27.3",
                "expected exact booted Duo 27.3")
    return rows[0]


def panel(mapping):
    # Record the known outer LCD only. The inner panel may be absent while
    # closed; its absence cannot establish any inner-screen behavior.
    outer = rec.display(mapping, "LCD")
    if re.search(r"(?m)^\s*\(\d+\)\s+LCD-1:\s*$", mapping):
        d09.require(rec.display(mapping, "LCD-1") != outer, "ambiguous Duo mapping")
    return outer, PIXELS.copy()


def adapt():
    ph.select, ph.confirm, ph.panel = select, confirm, panel


def create():
    adapt()
    sys.argv = ["record_phone_layout.py", "create"]
    ph.main()


def boot():
    r = {}
    udid = os.environ["PHONE_UDID"]
    try:
        ab.boot_step(r,"command",[*ab.SIM,"boot",udid],90,allow_nonzero=True)
        ab.boot_step(r,"status",[*ab.SIM,"bootstatus",udid,"-b"],240)
        try:
            raw = ab.boot_step(r,"list",[*ab.SIM,"list","devices","-j"],60)
        except sp.TimeoutExpired:
            raw = ab.boot_step(r,"list-retry",[*ab.SIM,"list","devices","-j"],120)
        devices = json.loads(raw)["devices"]
        model = ab.boot_step(r,"model",[*ab.SIM,"getenv",udid,"SIMULATOR_MODEL_IDENTIFIER"],45)
        runtime = ab.boot_step(r,"runtime",[*ab.SIM,"getenv",udid,"SIMULATOR_RUNTIME_VERSION"],45)
        data = Path(confirm(devices,udid,KIND,model,runtime)["dataPath"])
        d09.require(data.is_dir() and "/Devices/"+udid+"/data" in str(data), "Duo data path")
        apps = ab.boot_step(r,"freshness",[*ab.SIM,"listapps",udid],60)
        d09.require(ab.BUNDLE not in apps, "existing reader on fresh Duo")
    finally:
        print("D09_BOOT",json.dumps(r,sort_keys=True),flush=True)


def prepare():
    d09.prepare(copy_mode=True, combined=True)
    epub_d09.prepare_hevc_capture()
    test = Path("DuoReaderUITests/FilesRootTests.swift")
    d09.require(hashlib.sha256(test.read_bytes()).hexdigest() == TEST_SHA, "original test drift")
    body = test.read_text()
    old = "        continueAfterFailure = false"
    new = old + """
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        let nativeHinge = try XCTUnwrap(XCUIDevice.shared.hinge, "Actual Duo hinge required")
        nativeHinge.angle = 0
        XCTAssertEqual(nativeHinge.angle, 0, accuracy: 0.05)
        mark("duo-hinge-closed")
        #else
        XCTFail("Actual Duo hinge unavailable")
        return
        #endif"""
    d09.require(body.count(old) == 1, "Duo setup source drift")
    body = body.replace(old,new)
    old = "        XCTAssertEqual(reader.state, .runningForeground)"
    new = old + """
        XCTAssertEqual(reader.frame.width, 466, accuracy: 2)
        XCTAssertEqual(reader.frame.height, 678, accuracy: 2)
        mark("duo-outer-frame")"""
    d09.require(body.count(old) == 1, "Duo frame source drift")
    body = body.replace(old,new)
    old = '        mark("listen-enabled")'
    new = old + """
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        XCTAssertEqual(nativeHinge.angle, 0, accuracy: 0.05)
        mark("duo-hinge-remained-closed")
        #endif"""
    d09.require(body.count(old) == 1, "Duo final source drift")
    test.write_text(body.replace(old,new))


def record(bundle):
    adapt()
    d09.record(bundle)


def validate(out=Path("citation-proof")):
    d09.successful_checks(d09.read_json(out/"checks.json"))
    summary = d09.read_json(out/"summary.json")
    d09.require(summary.get("result") == "Passed" and
        all(type(summary.get(k, 0)) is int and summary.get(k, 0) == v for k,v in
            dict(totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0).items()) and
        "failedTests" in summary, "Duo XCTest")
    phone = d09.read_json(out/"phone.json")
    expected = dict(case=d09.CASE,runtime=RUNTIME,ios="27.3",model=MODEL,
                    kind=KIND,state="Booted",pixels=PIXELS)
    d09.require(all(phone.get(k)==v for k,v in expected.items()), "wrong Duo device or case")
    mapping = d09.evidence_file(out/"displays.txt",128<<10).decode()
    d09.require(panel(mapping)==(phone.get("display"),PIXELS), "Duo outer display evidence")
    events = [json.loads(row,object_pairs_hook=d09.unique_pairs)
              for row in d09.evidence_file(out/"clips.jsonl",128<<10).decode().splitlines()]
    d09.require(all(e.get("clip") in d09.CLIPS for e in events), "unexpected clip")
    pts = d09.evidence_file(out/"pts.txt",4<<20).decode().splitlines()
    d09.require(not any(row.startswith("Non-increasing PTS") for row in pts),"non-increasing PTS")
    for name in d09.CLIPS:
        rows=[e for e in events if e["clip"]==name]
        d09.require([e["phase"] for e in rows]==["request","ready","released","result","stop","original"],
                    "incomplete Duo clip")
        d09.require(rows[0].get("codec")=="hevc" and rows[0].get("display")==phone["display"],
                    "wrong Duo original capture")
        d09.require(d09.movie_digest(out/(name+".mp4")) == rows[-1]["sha256"] and
                    any(row.startswith("DECODED "+name+" ") for row in pts),"Duo decode or digest")
    logs = d09.evidence_file(out/"run.log",8<<20).decode(errors="replace")
    cursor = 0
    for mark in ("duo-hinge-closed","duo-outer-frame","original-text","listen-enabled","duo-hinge-remained-closed"):
        pos = logs.find("D09 "+mark+" ",cursor)
        d09.require(pos>=cursor,"missing or out-of-order Duo mark: "+mark)
        cursor=pos+len(mark)


if __name__ == "__main__":
    if sys.argv[1] == "record":
        record(sys.argv[2])
    else:
        {"create":create,"boot":boot,"prepare":prepare,"collect":d09.collect,"validate":validate}[sys.argv[1]]()
