"""Actual closed iPhone Duo 27.3 Files test. No simulated-hinge substitutions."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess as sp
import sys
import time
import uuid

CI = Path("ci").resolve()
sys.path[:0] = [str(CI/"d09"), str(CI/"epub-d09"), str(CI/"start-ab"), str(CI)]
import d09
import epub_d09
import ab
import record_shelf76 as rec
import original_sample_table as raw_table

KIND = "com.apple.CoreSimulator.SimDeviceType.iPhone-Duo"
MODEL = "iPhone19,4"
DEVICE_NAME = "DuoClosedFiles"
OS_BUILD = "24C64"
ARCH = "arm64"
PIXELS = [1398, 2034]
RUNTIME = "com.apple.CoreSimulator.SimRuntime.iOS-27-3"
TEST_SHA = "e8ec9338c4c210fe47fe383afc921001230d986f7a991cbebb0354e1de0449f0"
OUT = Path("citation-proof")
BOOT = Path(".duo-boot.json")
TOOLCHAIN = ["Xcode 27.3", "Build version 27C47", "27.3"]
MARKER = "duo-hinge-closed.json"
MARKS = ("duo-hinge-closed", "duo-outer-frame", "original-text",
         "listen-enabled", "duo-hinge-remained-closed")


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
                and rows[0].get("name") == DEVICE_NAME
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


def check_toolchain(out=OUT):
    d09.require(d09.evidence_file(out/"toolchain.txt",1024).decode().splitlines()==TOOLCHAIN,
                "exact pinned toolchain required")


def checked_uuid(value):
    d09.require(isinstance(value,str) and re.fullmatch(
        r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}",value) is not None,
        "invalid simulator UDID")
    return str(uuid.UUID(value)).upper()


def query(*args, timeout=90):
    return sp.check_output([*ab.SIM,*args],text=True,timeout=timeout).strip()


def create():
    check_toolchain()
    # Each inventory is obtained once here. Unlike ph.main() the recorder
    # will not enumerate device inventories again on a hard 25s timeout.
    kind = select(json.loads(query("list","devicetypes","-j"))["devicetypes"],
                  json.loads(query("list","runtimes","-j"))["runtimes"])
    print(checked_uuid(query("create",DEVICE_NAME,kind,RUNTIME)),flush=True)


def write_json(path, obj, *, exclusive=False):
    with path.open("x" if exclusive else "w") as stream:
        json.dump(obj,stream,sort_keys=True,allow_nan=False)


def boot():
    r = {}
    udid = checked_uuid(os.environ["PHONE_UDID"])
    check_toolchain()
    d09.require(not BOOT.exists() and not BOOT.is_symlink(),"stale boot proof")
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
        device=confirm(devices,udid,KIND,model,runtime)
        data = Path(device["dataPath"])
        d09.require(data.is_dir() and "/Devices/"+udid+"/data" in str(data), "Duo data path")
        apps = ab.boot_step(r,"freshness",[*ab.SIM,"listapps",udid],60)
        d09.require(ab.BUNDLE not in apps, "existing reader on fresh Duo")
        # Local disposable boot evidence, never included in the public receipt.
        # Keep the path local; the receipt records only device identity.
        write_json(BOOT,dict(udid=udid,kind=KIND,model=model,ios=runtime,
                             state=device["state"],runtime=RUNTIME,dataPath=str(data),
                             verifiedAt=time.time()),exclusive=True)
    finally:
        print("D09_BOOT",json.dumps(r,sort_keys=True),flush=True)


def prepare():
    d09.prepare(copy_mode=True, combined=True)
    epub_d09.prepare_hevc_capture()
    test = Path("DuoReaderUITests/FilesRootTests.swift")
    d09.require(hashlib.sha256(test.read_bytes()).hexdigest() == TEST_SHA, "original test drift")
    body = test.read_text()
    old = "        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)"
    new = old + """
        #if targetEnvironment(simulator) && HAS_XCUI_HINGE
        let nativeHinge = try XCTUnwrap(XCUIDevice.shared.hinge, "Actual Duo hinge required")
        nativeHinge.angle = 0
        XCTAssertEqual(nativeHinge.angle, 0, accuracy: 0.05)
        mark("duo-hinge-closed")
        let closedEvidence = try JSONSerialization.data(withJSONObject: [
            "epoch": Date().timeIntervalSince1970, "angle": Double(nativeHinge.angle)
        ])
        try closedEvidence.write(to: dir.appendingPathComponent("duo-hinge-closed.json"), options: .atomic)
        #else
        XCTFail("Actual Duo hinge unavailable")
        return
        #endif"""
    d09.require(body.count(old) == 1, "Duo setup source drift")
    body = body.replace(old,new)
    # Only the recorder synchronization allowance grows; no product/UI
    # assertion or timeout is weakened. Mapping is now queried after start.
    old = "            let limit = ProcessInfo.processInfo.systemUptime + 55"
    d09.require(body.count(old) == 1,"recorder synchronization drift")
    body=body.replace(old,"            let limit = ProcessInfo.processInfo.systemUptime + 90")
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


def number(value):
    d09.require(type(value) in (int,float) and math.isfinite(value),"invalid numeric evidence")
    return float(value)


def closed_marker(path, since, first_start):
    value = d09.read_json(path,1024)
    d09.require(set(value)=={"epoch","angle"},"invalid closed marker")
    epoch,angle=number(value["epoch"]),number(value["angle"])
    d09.require(since<=epoch<=first_start and abs(angle)<=0.05,
                "missing fresh native closed marker before export")
    return dict(epoch=epoch,angle=angle)


def mapping(udid):
    # Two bounded read-only queries, not a device enumeration. The first
    # begins after the native hinge marker. 35s total + clip readiness
    # fits the 90s recorder synchronization budget.
    try:
        raw = query("io",udid,"enumerate",timeout=15)
    except sp.TimeoutExpired:
        raw = query("io",udid,"enumerate",timeout=20)
    screen,pixels=panel(raw)
    return dict(epoch=time.time(),raw=raw,display=screen,pixels=pixels)


def boot_record(udid, path=BOOT):
    data = d09.read_json(path,4096)
    expected=dict(udid=udid,kind=KIND,model=MODEL,ios="27.3",state="Booted",runtime=RUNTIME)
    d09.require(set(data)==set(expected)|{"dataPath","verifiedAt"} and
                all(data.get(k)==v for k,v in expected.items()),"mismatched boot evidence")
    d09.require(number(data["verifiedAt"]) <= time.time(),"future boot verification")
    root = Path(data["dataPath"])
    d09.require(root.is_dir() and "/Devices/"+udid+"/data" in str(root),"wrong boot data path")
    return data, root/"Containers/Data/Application"


def record(bundle):
    check_toolchain()
    udid=checked_uuid(os.environ["PHONE_UDID"])
    data,root=boot_record(udid)
    plan=Path(bundle)
    d09.require(plan.is_file() and not plan.is_symlink() and plan.suffix==".xctestrun",
                "Need exact fresh compiled test bundle")
    d09.require(root.is_dir() and not any(OUT.glob("*.mp4")) and
                not any((OUT/f).exists() for f in ("phone.json","clips.jsonl","displays.txt","Phone.xcresult")),
                "Need fresh Duo proof")
    command=["xcodebuild","test-without-building","-xctestrun",str(plan),
             "-destination","platform=iOS Simulator,id="+udid,"-parallel-testing-enabled","NO",
             "-resultBundlePath",str(OUT/"Phone.xcresult"),"-only-testing:"+d09.CASE]
    since=time.time()
    test=sp.Popen(command)
    maps=dict(version="duo-cover-v1",clips=[])
    try:
        first=rec.wait_for(test,root,"*/Documents/phone-layout-*/01-export.start",since)
        first_start=float(d09.evidence_file(first,128).decode())
        observed=closed_marker(first.parent/MARKER,since,first_start)
        # First display read is now after the actual angle=0 assertion.
        screen=None
        io=[*ab.SIM,"io",udid]
        for name in d09.CLIPS:
            start=rec.wait_for(test,first.parent,name+".start",since)
            row=mapping(udid)
            if screen is None:
                screen=row["display"]
                evidence={k:data[k] for k in ("udid","runtime","ios","model","kind","state")}
                evidence.update(display=screen,pixels=PIXELS.copy(),case=d09.CASE,
                                verifiedAt=data["verifiedAt"],testStarted=since,closed=observed)
                write_json(OUT/"phone.json",evidence,exclusive=True)
            d09.require(row["display"]==screen and row["pixels"]==PIXELS,"outer mapping changed")
            row["clip"]=name
            maps["clips"].append(row)
            write_json(OUT/"displays.txt",maps)
            rec.clip(name,io,screen,test,start)
        d09.require(test.wait(timeout=100)==0,"XCTest failed")
        maps["final"]=mapping(udid)
        d09.require(maps["final"]["display"]==screen and maps["final"]["pixels"]==PIXELS,
                    "outer mapping changed after test")
        write_json(OUT/"displays.txt",maps)
    finally:
        if test.poll() is None:
            try:
                test.wait(timeout=75)
            except sp.TimeoutExpired:
                test.terminate()
                test.wait(timeout=15)
        for name in d09.CLIPS:
            movie=OUT/(name+".mp4")
            if movie.is_file():
                rec.event(name,"original",sha256=d09.movie_digest(movie))


def check_summary(summary, udid, *, phone, maps, logs, last_stop, expected_case=d09.CASE):
    # Xcode 27.3/27C47 reported modelName="iPhone" for the verified native
    # Duo device in run 51913475462. ModelName is a presentation label, not
    # an independent hardware identity. Only this exact generic value is
    # allowed with the extra paired LCD and native invocation corroboration.
    d09.require(summary.get("result")=="Passed" and
        all(type(summary.get(k)) is int and summary.get(k)==v for k,v in
            dict(totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0).items()),
        "Duo XCTest")
    configurations=summary.get("devicesAndConfigurations")
    d09.require(isinstance(configurations,list) and len(configurations)==1,"unexpected XCTest devices")
    config=configurations[0];device=config.get("device",{})
    label=device.get("modelName")
    d09.require(checked_uuid(device.get("deviceId"))==udid and label in ("iPhone Duo","iPhone")
                and device.get("deviceName")==DEVICE_NAME and device.get("architecture")==ARCH
                and device.get("osBuildNumber")==OS_BUILD and device.get("osVersion")=="27.3"
                and device.get("platform")=="iOS Simulator","XCTest device identity mismatch")
    d09.require(all(type(config.get(k)) is int and config.get(k)==v for k,v in
        dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0).items()),
        "unexpected per-device test outcome")
    expected=dict(udid=udid,case=expected_case,kind=KIND,model=MODEL,runtime=RUNTIME,
        ios="27.3",state="Booted",pixels=PIXELS)
    d09.require(all(phone.get(k)==v for k,v in expected.items()),"wrong bound Duo boot identity")
    # Test summary window must bracket the real native marker and recorded
    # actions, and precede re-enumeration of the same display mapping.
    started,finished=number(summary.get("startTime")),number(summary.get("finishTime"))
    closed=phone.get("closed",{})
    d09.require(set(closed)=={"epoch","angle"} and abs(number(closed["angle"]))<=.05
        and number(phone["verifiedAt"])<=number(phone["testStarted"])<=started<=number(closed["epoch"])
        <=last_stop<=finished<=number(maps["final"]["epoch"]),"XCTest/native marker time binding")
    # The actual printed command selects the exact same UDID and case; no
    # generic destination, fixture test or another simulator can substitute.
    invocations=[]
    for line in logs.splitlines():
        if re.search(r"(?:^|/)xcodebuild test-without-building(?: |$)",line.strip()):
            args=shlex.split(line)
            if Path(args[0]).name=="xcodebuild" and args[1:2]==["test-without-building"]:
                invocations.append(args)
    d09.require(len(invocations)==1,"missing or ambiguous native XCTest invocation")
    args=invocations[0]
    for flag,value in (("-destination","platform=iOS Simulator,id="+udid),
                       ("-parallel-testing-enabled","NO"),
                       ("-resultBundlePath","citation-proof/Phone.xcresult")):
        d09.require(args.count(flag)==1 and args[args.index(flag)+1:args.index(flag)+2]==[value],
                    "native XCTest invocation mismatch")
    d09.require([x for x in args if x.startswith("-only-testing:")]==["-only-testing:"+expected_case],
                "wrong exact native XCTest case")
    d09.require(args.count("-xctestrun")==1 and args.index("-xctestrun")+1<len(args)
       and Path(args[args.index("-xctestrun")+1]).name=="DuoReader_iphonesimulator27.3-arm64.xctestrun",
       "unexpected native compiled plan")
    if label=="iPhone":
        # Generic label needs at least two separate, chronologically distinct
        # actual mapping observations of BOTH correctly sized panel IDs,
        # including the final mapping. These are identity evidence only,
        # never inner-screen UI/recording acceptance for the closed test.
        paired=[]
        for row in [*maps["clips"],maps["final"]]:
            screen=phone["display"]
            stamp=check_mapping(row,screen)
            if re.search(r"(?m)^\s*\(\d+\)\s+LCD-1:\s*$",row["raw"]):
                inner=rec.display(row["raw"],"LCD-1")
                d09.require(inner!=screen,"ambiguous generic Duo panel identity")
                paired.append((stamp,inner))
        d09.require(len(paired)>=2 and len({x[0] for x in paired})==len(paired)
          and paired==sorted(paired) and len({x[1] for x in paired})==1
          and paired[-1][0]==number(maps["final"]["epoch"]),"generic XCTest label lacks bound dual LCD corroboration")
    return label


def check_pts(rows, expected):
    # Decoder outputs every original sample followed by its exact count and
    # maximum measured gap; a complete marker alone is not sufficient.
    i=0
    spans={}
    for name in expected:
        stamps=[]
        while i<len(rows):
            words=rows[i].split()
            if words and words[0]=="DECODED":
                break
            d09.require(len(words)==3 and words[0]==name and words[1]==str(len(stamps)),
                        "PTS row sequence or clip mismatch")
            value=number(float(words[2]))
            d09.require(not stamps or value>stamps[-1],"non-increasing PTS")
            stamps.append(value)
            i+=1
        d09.require(i<len(rows) and len(stamps)>1,"missing completed PTS sequence")
        parts=rows[i].split()
        d09.require(len(parts)==5 and parts[:4]==["DECODED",name,str(len(stamps)),"maxGap"],
                    "decoder count mismatch")
        gap=max(b-a for a,b in zip(stamps,stamps[1:]))
        d09.require(math.isclose(number(float(parts[4])),gap,rel_tol=1e-7,abs_tol=1e-6),
                    "decoder maximum gap mismatch")
        spans[name]=dict(first=stamps[0],last=stamps[-1],span=stamps[-1]-stamps[0],
                         maxGap=gap,stamps=stamps)
        i+=1
    d09.require(i==len(rows),"unexpected extra decoder output")
    return spans


def capture_span_review(span, request, released, end, stop):
    """Metadata plausibility only; not proof of optical time registration."""
    # No FPS or max-gap threshold: genuine inactive-panel VFR and historical
    # recordings contain long gaps. First PTS and upper duration bound are
    # hard constraints; sparse terminal frames may affect the lower bound.
    d09.require(-.01<=span["first"]<=1., "unknown original video timescale/origin")
    d09.require(span["span"]<=stop-request+2., "decoded span exceeds recorder lifetime")
    operation=end-released
    d09.require(operation>=0, "invalid operation interval")
    allowance=max(2.,span["maxGap"])
    # A clip with <=1s of data cannot credibly span a >=10s action unless
    # original metadata establishes a long terminal sample. No such metadata
    # exists in the closed-only PTS gate; defer uncertain cases to review.
    review=span["span"]+allowance<operation
    return dict(decodedSpan=span["span"],operationSpan=operation,maxGap=span["maxGap"],
                reviewRequired=review)


def check_mapping(row, screen):
    raw=row.get("raw")
    d09.require(isinstance(raw,str) and len(raw)>0 and panel(raw)==(screen,PIXELS)
                and row.get("display")==screen and row.get("pixels")==PIXELS,
                "Duo outer display evidence")
    return number(row.get("epoch"))


def check_marks(logs, phone, windows):
    times=[]
    for stage in MARKS:
        matches=re.findall(r"(?m)^\s*D09 "+re.escape(stage)+r" ([0-9]+(?:\.[0-9]+)?)\s*$",logs)
        d09.require(len(matches)==1,"missing or duplicate Duo mark: "+stage)
        times.append(number(float(matches[0])))
    d09.require(times==sorted(times),"out-of-order Duo marks")
    observed=phone.get("closed",{})
    d09.require(set(observed)=={"epoch","angle"} and abs(number(observed["angle"]))<=0.05,
                "native hinge marker missing")
    d09.require(number(phone["verifiedAt"])<=number(phone["testStarted"])<=times[0]
                <=number(observed["epoch"])<=windows[0][0],
                "initial hinge evidence outside actual operation")
    d09.require(windows[1][1]<=times[1]<=times[2]<=times[3]<=times[4]<=windows[1][2],
                "closed reader marks outside actual second recording")


def validate(out=OUT):
    check_toolchain(out)
    d09.successful_checks(d09.read_json(out/"checks.json"))
    phone=d09.read_json(out/"phone.json")
    udid=checked_uuid(phone.get("udid"))
    expected = dict(case=d09.CASE,runtime=RUNTIME,ios="27.3",model=MODEL,
                    kind=KIND,state="Booted",pixels=PIXELS)
    d09.require(all(phone.get(k)==v for k,v in expected.items()), "wrong Duo device or case")
    screen=phone.get("display")
    maps=d09.read_json(out/"displays.txt",256<<10)
    d09.require(set(maps)=={"version","clips","final"} and maps.get("version")=="duo-cover-v1"
                and [x.get("clip") for x in maps["clips"]]==list(d09.CLIPS),
                "missing per-clip mapped Duo evidence")
    events=[json.loads(row,object_pairs_hook=d09.unique_pairs)
            for row in d09.evidence_file(out/"clips.jsonl",128<<10).decode().splitlines()]
    d09.require(all(e.get("clip") in d09.CLIPS for e in events),"unexpected clip")
    spans=check_pts(d09.evidence_file(out/"pts.txt",4<<20).decode().splitlines(),d09.CLIPS)
    coverage={}
    windows=[]
    last_stop=number(phone["testStarted"])
    for name,mapped in zip(d09.CLIPS,maps["clips"]):
        rows=[e for e in events if e["clip"]==name]
        d09.require([e["phase"] for e in rows]==["request","ready","released","result","stop","original"],
                    "incomplete Duo clip")
        request,ready,release,result,stop,original=rows
        d09.require(request.get("codec")=="hevc" and request.get("display")==screen,
                    "wrong Duo original capture")
        m=check_mapping(mapped,screen)
        start=number(request["runner"])
        end=number(result["runner"])
        stamps=[number(r["epoch"]) for r in rows]
        d09.require(last_stop<=start<=m<=stamps[0]<=stamps[1]<=stamps[2]<=end<=stamps[3]
                    <=stamps[4]<=stamps[5],"Duo clip/capture handshake times mismatch")
        movie=out/(name+".mp4")
        d09.require(stop.get("alive") is True and type(stop.get("exit")) is int and stop["exit"]==0
                    and type(stop.get("size")) is int and stop["size"]==movie.lstat().st_size
                    and stop["size"]>0 and stat.S_ISREG(movie.lstat().st_mode)
                    and d09.movie_digest(movie)==original.get("sha256"),"Duo recorder stop/digest mismatch")
        coverage[name]=capture_span_review(spans[name],stamps[0],stamps[2],end,stamps[4])
        windows.append((start,stamps[2],end))
        last_stop=stamps[4]
    d09.require(check_mapping(maps["final"],screen)>=last_stop,"stale final Duo mapping")
    logs=d09.evidence_file(out/"run.log",8<<20).decode(errors="replace")
    check_marks(logs,phone,windows)
    check_summary(d09.read_json(out/"summary.json"),udid,phone=phone,maps=maps,
                  logs=logs,last_stop=last_stop)
    # AVAssetReader decoded output may omit samples with duplicate raw
    # timestamps. Enforce the original container table plus full decoded
    # timeline before evidence is accepted; no edits or repaired PTS.
    for name in d09.CLIPS:
        raw_table.verify(out/(name+".mp4"),spans[name]["stamps"],PIXELS,hevc=True)
    print("D09_METADATA_COVERAGE_REVIEW",json.dumps(coverage,sort_keys=True),flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "record":
        record(sys.argv[2])
    else:
        {"create":create,"boot":boot,"prepare":prepare,"collect":d09.collect,"validate":validate}[sys.argv[1]]()
