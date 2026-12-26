"""Actual Duo 27.3 paired Files proof. No independent display substitution."""
from datetime import datetime
import json
import math
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess as sp
import sys
import tempfile
import time

CI = Path("ci").resolve()
sys.path.insert(0, str(CI/"duo-files-d09"))
import duo_files as closed
import transition_prepare as source
import transition_validate as endpoint

d09, rec, ab = closed.d09, closed.rec, closed.ab
require = d09.require
num = closed.number
OUT = closed.OUT
CASE = "DuoReaderUITests/FilesRootTests/testDuoTXTTransition"
INNER = "03-transition-inner"
COVER = "03-transition-cover"
SIM_CLIPS = (*d09.CLIPS, INNER)
ALL = (*SIM_CLIPS, COVER)
INNER_PIXELS = [2007,2853]
ENDPOINTS = tuple("transition-"+p+".json" for p in endpoint.PHASES)
REQUESTS = ("transition-unfold-request.json", "transition-fold-request.json")
PAYLOAD = (*ENDPOINTS, *REQUESTS)
EVIDENCE = tuple(n+".mp4" for n in ALL) + ("run.log","toolchain.txt","phone.json",
    "displays.txt","clips.jsonl","checks.json","summary.json","pts.txt","cover-attachment.json",
    "media.json",*PAYLOAD)

def write(path,obj,exclusive=False):
    closed.write_json(path,obj,exclusive=exclusive)

def prepare():
    closed.prepare()
    source.prepare()

def enable_cover(plan):
    plans=list(Path("build/Build/Products").glob("*.xctestrun"))
    require(len(plans)==1 and plans[0].is_file() and not plans[0].is_symlink()
            and plans[0].resolve()==plan.resolve(),"expected one fresh test plan")
    obj=plistlib.loads(plan.read_bytes())
    if "TestConfigurations" in obj:
        configs=[c for c in obj["TestConfigurations"] if c.get("IsEnabled",True)]
        require(len(configs)==1,"ambiguous test configurations")
        candidates=configs[0]["TestTargets"]
    else:
        candidates=[v for k,v in obj.items() if not k.startswith("__") and isinstance(v,dict)]
    require(len(candidates)==1,"ambiguous UI test plan")
    target=candidates[0]
    path=target.get("TestBundlePath","")
    require(isinstance(path,str) and Path(path).name=="DuoReaderUITests.xctest","unexpected test bundle")
    target["SystemAttachmentLifetime"]="keepAlways"
    target["PreferredScreenCaptureFormat"]="screenRecording"
    plan.write_bytes(plistlib.dumps(obj))
    # Verify the on-disk plan before launching. This is intent, not proof of
    # a recording; export and native full decode are independently mandatory.
    require(plistlib.loads(plan.read_bytes())==obj,"test plan write mismatch")

def pair_mapping(udid):
    row=closed.mapping(udid)
    inner=rec.display(row["raw"],"LCD-1")
    require(inner!=row["display"],"Duo panels collide")
    row.update(inner=inner,innerPixels=INNER_PIXELS.copy())
    return row

def check_pair(row,outer,inner):
    stamp=closed.check_mapping(row,outer)
    require(rec.display(row["raw"],"LCD-1")==inner and row["inner"]==inner and inner!=outer
            and row["innerPixels"]==INNER_PIXELS,"Duo paired identity drift")
    return stamp

def timestamp(value):
    # xcresulttool has historically emitted numeric epoch; ISO with a
    # timezone is also unambiguous. Local timestamps are never accepted.
    if type(value) in (int,float):
        return num(value)
    if isinstance(value,str):
        if re.fullmatch(r"[0-9]+(?:\.[0-9]+)?",value):
            return num(float(value))
        result=datetime.fromisoformat(value.replace("Z","+00:00"))
        require(result.tzinfo is not None,"timezone missing")
        return num(result.timestamp())
    raise RuntimeError("missing attachment capture timestamp")

def attachment_record(manifest, udid):
    require(type(manifest)==list and len(manifest)>0,"invalid attachment manifest")
    entries=[]
    for case in manifest:
        identifier=case.get("testIdentifier","").removesuffix("()")
        for item in case.get("attachments",[]):
            name=item.get("exportedFileName","")
            if isinstance(name,str) and name.lower().endswith(".mp4"):
                entries.append((identifier,item))
    require(len(entries)==1,"need exactly one native XCTest MP4")
    identifier,item=entries[0]
    require(identifier in (CASE,"FilesRootTests/testDuoTXTTransition"),"unexpected attachment case")
    require(item.get("deviceName")=="iPhone Duo" and closed.checked_uuid(item.get("deviceId"))==udid,
            "attachment device mismatch")
    name=item["exportedFileName"]
    require(Path(name).name==name and name.endswith(".mp4") and len(name)<=255,
            "unsafe attachment name")
    epoch=timestamp(item.get("timestamp"))
    return dict(case=identifier,deviceName=item["deviceName"],deviceId=udid,
        exportedFileName=name,timestamp=item["timestamp"],epoch=epoch)

def export_cover(bundle, udid):
    with tempfile.TemporaryDirectory(prefix="duo-original-") as tmp:
        folder=Path(tmp)/"attachments"
        sp.run(["xcrun","xcresulttool","export","attachments","--path",str(bundle),
                "--output-path",str(folder)],check=True,timeout=120)
        manifest=d09.read_json(folder/"manifest.json",4<<20)
        row=attachment_record(manifest,udid)
        original=folder/row["exportedFileName"]
        digest=d09.movie_digest(original)
        dest=OUT/(COVER+".mp4")
        require(not dest.exists(),"stale XCTest cover")
        # A byte-for-byte copy from xcresulttool, no edit or transcode.
        with original.open("rb") as src, dest.open("xb") as dst:
            shutil.copyfileobj(src,dst,1<<20)
        require(d09.movie_digest(dest)==digest,"native attachment copy mismatch")
        row.update(bytes=dest.stat().st_size,sha256=digest,exportedAt=time.time())
        write(OUT/"cover-attachment.json",row,exclusive=True)
        rec.event(COVER,"attachment",deviceId=udid,case=row["case"],timestamp=row["timestamp"],
                  sha256=digest,size=row["bytes"])

def copy_endpoints(folder,since):
    for name in PAYLOAD:
        path=folder/name
        require(path.stat().st_mtime>=since,"stale endpoint evidence")
        data=d09.evidence_file(path,8192)
        with (OUT/name).open("xb") as stream:
            stream.write(data)

def record(bundle):
    closed.check_toolchain()
    udid=closed.checked_uuid(os.environ["PHONE_UDID"])
    data,root=closed.boot_record(udid)
    plan=Path(bundle)
    require(plan.is_file() and not plan.is_symlink() and plan.suffix==".xctestrun","need fresh compiled plan")
    require(root.is_dir() and not any(OUT.glob("*.mp4")) and
            not any((OUT/f).exists() for f in ("phone.json","clips.jsonl","displays.txt","Phone.xcresult","cover-attachment.json")),
            "need fresh native transition proof")
    enable_cover(plan)
    result=OUT/"Phone.xcresult"
    command=["xcodebuild","test-without-building","-xctestrun",str(plan),
        "-destination","platform=iOS Simulator,id="+udid,"-parallel-testing-enabled","NO",
        "-resultBundlePath",str(result),"-only-testing:"+CASE]
    since=time.time()
    test=sp.Popen(command)
    maps=dict(version="duo-transition-v1",clips=[])
    first=None
    try:
        first=rec.wait_for(test,root,"*/Documents/phone-layout-*/01-export.start",since)
        first_start=float(d09.evidence_file(first,128).decode())
        observed=closed.closed_marker(first.parent/closed.MARKER,since,first_start)
        outer=None
        io=[*ab.SIM,"io",udid]
        for name in SIM_CLIPS:
            start=rec.wait_for(test,first.parent,name+".start",since)
            # Both closed operations retain the hardened outer-only mapping.
            # Only the transition needs both mapped IDs before its ACK.
            row=pair_mapping(udid) if name==INNER else closed.mapping(udid)
            if outer is None:
                outer=row["display"]
                evidence={k:data[k] for k in ("udid","runtime","ios","model","kind","state")}
                evidence.update(display=outer,pixels=closed.PIXELS.copy(),case=CASE,
                    verifiedAt=data["verifiedAt"],testStarted=since,closed=observed,
                    coverRetention=True)
                write(OUT/"phone.json",evidence,exclusive=True)
            require(row["display"]==outer,"outer mapping drift")
            row["clip"]=name
            maps["clips"].append(row)
            write(OUT/"displays.txt",maps)
            screen=row["inner"] if name==INNER else outer
            rec.clip(name,io,screen,test,start)
        require(test.wait(timeout=100)==0,"XCTest transition failed")
        finished=time.time()
        maps["final"]=pair_mapping(udid)
        check_pair(maps["final"],outer,maps["clips"][-1]["inner"])
        maps["testFinished"]=finished
        write(OUT/"displays.txt",maps)
        copy_endpoints(first.parent,since)
    finally:
        if test.poll() is None:
            try: test.wait(timeout=75)
            except sp.TimeoutExpired:
                test.terminate()
                try: test.wait(timeout=15)
                except sp.TimeoutExpired:
                    test.kill();test.wait(timeout=15)
        # Preserve any genuine available originals on failure too.
        if first is not None:
            for name in PAYLOAD:
                target=OUT/name
                path=first.parent/name
                if not target.exists() and path.is_file() and path.stat().st_mtime>=since:
                    try:
                        with target.open("xb") as stream: stream.write(d09.evidence_file(path,8192))
                    except (OSError,RuntimeError): pass
        for name in SIM_CLIPS:
            movie=OUT/(name+".mp4")
            if movie.is_file():
                rec.event(name,"original",sha256=d09.movie_digest(movie))
        if result.is_dir():
            export_cover(result,udid)

def rows_by_clip(out):
    events=[json.loads(line,object_pairs_hook=d09.unique_pairs) for line in
        d09.evidence_file(out/"clips.jsonl",128<<10).decode().splitlines()]
    require(all(e.get("clip") in ALL for e in events),"unexpected clip")
    return {name:[e for e in events if e["clip"]==name] for name in ALL}

def sim_window(out,name,rows,mapped,screen,last_stop):
    require([e["phase"] for e in rows]==["request","ready","released","result","stop","original"],
            "incomplete original simctl capture")
    request,ready,release,result,stop,original=rows
    require(request.get("codec")=="hevc" and request.get("display")==screen,"wrong simctl screen/codec")
    start,end=num(request["runner"]),num(result["runner"])
    stamps=[num(r["epoch"]) for r in rows]
    require(last_stop<=start<=num(mapped["epoch"])<=stamps[0]<=stamps[1]<=stamps[2]<=end<=stamps[3]<=stamps[4]<=stamps[5],
            "Duo capture handshake mismatch")
    movie=out/(name+".mp4")
    require(stop.get("alive") is True and type(stop.get("exit")) is int and stop["exit"]==0
            and type(stop.get("size")) is int and stop["size"]==movie.lstat().st_size
            and d09.movie_digest(movie)==original.get("sha256"),"simctl original stop/digest mismatch")
    return dict(start=start,request=stamps[0],ready=stamps[1],released=stamps[2],end=end,stop=stamps[4])

def decode_spans(out):
    lines=d09.evidence_file(out/"pts.txt",16<<20).decode().splitlines()
    spans=closed.check_pts(lines,ALL)
    for name in ALL:
        require(-.01<=spans[name]["first"]<=1., "unknown video timescale/origin")
    media=d09.read_json(out/"media.json",32<<10)
    require(set(media)==set(ALL),"missing native decoder media provenance")
    for name in ALL:
        row=media[name]
        expected=INNER_PIXELS if name==INNER else closed.PIXELS
        require(set(row)=={"width","height","trackStart","trackDuration","assetDuration"}
                and [row["width"],row["height"]]==expected,"unexpected original screen size")
        require(abs(num(row["trackStart"]))<=1 and num(row["trackDuration"])>0
                and num(row["assetDuration"])>=num(row["trackDuration"])-0.1,"invalid original video timeline")
        # A decoded span, not a container duration alone, is the coverage bound.
        require(abs(spans[name]["span"]-num(row["trackDuration"]))<=1.0,"incomplete original decode/timeline")
    return spans

def overlap(cover_epoch,cover_span,inner_window,inner_span,first_export,test_started,test_finished,endpoint_times):
    # Historical xcresult attachment timestamp must behave as capture start.
    # If it's completion/untimed/unavailable, do not label as paired proof.
    require(test_started<=cover_epoch<=first_export["start"],"XCTest cover capture start not established")
    begin=endpoint_times["firstNativeRequest"]
    end=endpoint_times["lastStableRecordedEndpoint"]
    require(cover_epoch<=begin<=end<=cover_epoch+cover_span<=test_finished+2,
            "XCTest original does not span actual native transition")
    # Earliest launch is conservative lower bound for frame zero; even that
    # plus actual decoded span has to reach the final recorded endpoint.
    require(inner_window["ready"]<=begin<=end<=inner_window["request"]+inner_span
            and end<=inner_window["end"]<=inner_window["stop"],"inner original does not span actual native transition")
    return {"requested":begin,"stableRecorded":end,"coverStart":cover_epoch,
            "coverDecodedSpan":cover_span,"innerEarliestStart":inner_window["request"],
            "innerDecodedSpan":inner_span}

def active_samples(span, earliest, latest, start, end):
    # Two frames during each active stable-panel stage, not merely a file
    # with frames before and after a long gap. Static inactive screens may
    # legitimately have sparse VFR samples; no global FPS/gap threshold.
    count=sum(earliest+pts-span["first"]>=start and latest+pts-span["first"]<=end
              for pts in span["stamps"])
    require(count>=2,"missing recorded frames in actual active stable-panel interval")
    return count

def validate(out=OUT):
    closed.check_toolchain(out)
    d09.successful_checks(d09.read_json(out/"checks.json"))
    phone=d09.read_json(out/"phone.json")
    udid=closed.checked_uuid(phone.get("udid"))
    require(all(phone.get(k)==v for k,v in dict(case=CASE,runtime=closed.RUNTIME,ios="27.3",
        model=closed.MODEL,kind=closed.KIND,state="Booted",pixels=closed.PIXELS,coverRetention=True).items()),
        "unexpected actual native transition device")
    maps=d09.read_json(out/"displays.txt",256<<10)
    require(set(maps)=={"version","clips","final","testFinished"} and maps["version"]=="duo-transition-v1"
            and [r["clip"] for r in maps["clips"]]==list(SIM_CLIPS),"wrong original display receipts")
    outer=phone["display"];inner=maps["clips"][-1]["inner"]
    for row in maps["clips"][:2]: closed.check_mapping(row,outer)
    check_pair(maps["clips"][-1],outer,inner)
    finished=num(maps["testFinished"])
    events=rows_by_clip(out)
    windows=[]
    last=num(phone["testStarted"])
    for name,row in zip(SIM_CLIPS,maps["clips"]):
        window=sim_window(out,name,events[name],row,inner if name==INNER else outer,last)
        windows.append(window);last=window["stop"]
    require(last<=finished<=check_pair(maps["final"],outer,inner),"final paired device mapping stale")
    logs=d09.evidence_file(out/"run.log",8<<20).decode(errors="replace")
    closed.check_marks(logs,phone,[(w["start"],w["released"],w["end"]) for w in windows[:2]])
    closed.check_summary(d09.read_json(out/"summary.json"),udid,phone=phone,maps=maps,
                         logs=logs,last_stop=last,expected_case=CASE)
    endpoints=endpoint.verify(out,windows[-1]["released"],windows[-1]["end"],windows[-1]["stop"],logs)
    require(endpoints["lastPostRecordingEndpoint"]<=finished,"postcapture endpoint after test")
    attachment=d09.read_json(out/"cover-attachment.json",8192)
    item=dict(attachment)
    normalized=attachment_record([{"testIdentifier":item["case"],"attachments":[item]}],udid)
    require(all(attachment.get(k)==v for k,v in normalized.items()),"attachment metadata drift")
    rows=events[COVER]
    require(len(rows)==1 and rows[0]["phase"]=="attachment","missing exact cover attachment event")
    e=rows[0];movie=out/(COVER+".mp4")
    require(e.get("deviceId")==udid and e.get("case")==attachment["case"] and e.get("timestamp")==attachment["timestamp"]
            and e.get("sha256")==attachment["sha256"]==d09.movie_digest(movie)
            and e.get("size")==attachment["bytes"]==movie.lstat().st_size
            and finished<=num(attachment["exportedAt"])<=num(e["epoch"]),"cover original provenance mismatch")
    spans=decode_spans(out)
    for name in ALL:
        closed.raw_table.verify(out/(name+".mp4"),spans[name]["stamps"],
             INNER_PIXELS if name==INNER else closed.PIXELS,hevc=name!=COVER)
    coverage={n:closed.capture_span_review(spans[n],w["request"],w["released"],w["end"],w["stop"])
              for n,w in zip(SIM_CLIPS[:2],windows[:2])}
    print("D09_METADATA_COVERAGE_REVIEW",json.dumps(coverage,sort_keys=True),flush=True)
    evidence=overlap(attachment["epoch"],spans[COVER]["span"],windows[-1],spans[INNER]["span"],
        windows[0],num(phone["testStarted"]),finished,endpoints)
    # Require evidence from the expected active original panel on each
    # settled side. No samples can be manufactured from duration metadata.
    inner_start=endpoint.endpoints(out/"transition-inner.json",True)[-1]
    fold_at=endpoint.request(out/"transition-fold-request.json",False)
    outer_start=endpoint.endpoints(out/"transition-outer-after.json",False)[-1]
    evidence["innerStableSamples"]=active_samples(spans[INNER],windows[-1]["request"],
        windows[-1]["ready"],inner_start,fold_at)
    evidence["coverStableSamples"]=active_samples(spans[COVER],attachment["epoch"],
        attachment["epoch"],outer_start,endpoints["lastStableRecordedEndpoint"])
    print("D09_PAIRED_NATIVE_TEMPORAL_COVERAGE",json.dumps(evidence,sort_keys=True),flush=True)

def seal():
    import seal as base
    base.ALLOWED=EVIDENCE
    base.pack(OUT,sys.stdout.buffer,*sys.argv[2:])

if __name__=="__main__":
    cmd=sys.argv[1]
    if cmd=="record": record(sys.argv[2])
    elif cmd=="seal": seal()
    else: {"prepare":prepare,"create":closed.create,"boot":closed.boot,"collect":d09.collect,"validate":validate}[cmd]()
