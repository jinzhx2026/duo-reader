"""Dormant single-continuous-HEVC original sample/event contract.
Not a receipt, visual gate, state replay, or native acceptance.
"""
import hashlib,json,math,os,re,shlex,stat,types,uuid,subprocess,platform,tempfile
from pathlib import Path

CASE="DuoReaderUITests/KnowledgeTwoFilesTests/testTwoFilesKnowledgeReturn"
STEM="01-knowledge"
PIXELS=[1206,2622]
RUNTIME="com.apple.CoreSimulator.SimRuntime.iOS-27-3"
TYPE="com.apple.CoreSimulator.SimDeviceType.iPhone-17"
STAGES=("txt-export-confirmed","epub-export-confirmed","txt-import-returned","epub-import-returned",
        "txt-target-dwell","epub-target-dwell","before_atlas","epub_focus","child_focus","restored_focus",
        "epub_reader","txt_focus","txt_reader")
PINS={
"ci/knowledge-two-files-lifecycle-draft/lifecycle.py":"ad9d7eb9df479987d7584d57fe740894fa56b46bf37ddd59b23b805423da8722",
"ci/knowledge-two-files-lifecycle-draft/prepare_build.py":"4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7",
"ci/knowledge-two-files-host-draft/host.py":"4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07",
"ci/original_sample_table.py":"85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
"ci/docx-provenance-native/Decode.swift":"c8b5af3ebc4ca333004c11a453df09c0cbbd2bab950feb0ad80c646a438cc890"}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def h(value):return type(value) is str and re.fullmatch(r"[0-9a-f]{64}",value) is not None
def number(value):
    need(type(value) in (int,float) and math.isfinite(value),"invalid finite timing")
    return float(value)
def ident(value):
    need(type(value) is str and str(uuid.UUID(value)).upper()==value.upper(),"bad UUID")
    return value.upper()
def unique(rows):
    out={}
    for k,v in rows:
        need(k not in out,"duplicate JSON key")
        out[k]=v
    return out
def safe(root,name,maxsize):
    p=root/name
    need(p.is_relative_to(root) and p.resolve()==p,"evidence path escaped/symbolic")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as stream:
        a=os.fstat(stream.fileno())
        need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=maxsize,"unsafe evidence")
        data=stream.read(maxsize+1);b=os.fstat(stream.fileno())
    need(len(data)==a.st_size==b.st_size and (a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(b.st_ino,b.st_mtime_ns,b.st_ctime_ns),"evidence changed")
    return data
def object_at(out,name,maximum=4<<20):
    return json.loads(safe(out,name,maximum),object_pairs_hook=unique)
def source(repo,name):
    raw=safe(repo,name,4<<20)
    need(sha(raw)==PINS[name],"reviewed source drift: "+name)
    return raw
def module(repo,name):
    obj=types.ModuleType("k2_"+Path(name).stem);obj.__file__=str(repo/name)
    exec(compile(source(repo,name),obj.__file__,"exec"),obj.__dict__)
    return obj
def decoder_source(repo):
    # Reuse only existing generic continuous HEVC decoder; NOT the DOCX
    # case receipt or a two-clip D09 gate.
    raw=source(repo,"ci/docx-provenance-native/Decode.swift").decode()
    old='let directory = URL(fileURLWithPath: "docx-provenance-proof", isDirectory: true)'
    new='guard CommandLine.arguments.count == 2 else { fatalError("Expected exact evidence directory") }\nlet directory = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)'
    need(raw.count(old)==1 and raw.count('"01-provenance"')==1,"decoder source anchor")
    return raw.replace(old,new).replace('"01-provenance"','"01-knowledge"').encode()
def movie_identity(out):
    path=out/(STEM+".mp4")
    need(path.resolve()==path,"symbolic original")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as stream:
        a=os.fstat(stream.fileno())
        need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=1024**3,"unsafe original")
        d=hashlib.sha256();n=0
        for chunk in iter(lambda:stream.read(1<<20),b""):d.update(chunk);n+=len(chunk)
        b=os.fstat(stream.fileno())
    need(n==a.st_size==b.st_size and (a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(b.st_ino,b.st_mtime_ns,b.st_ctime_ns),"original changed during digest")
    return {"sha256":d.hexdigest(),"size":n}
def decode_rows(raw):
    lines=raw.decode("ascii").splitlines()
    need(len(lines)>=3,"incomplete native sample ledger")
    pts=[]
    for i,line in enumerate(lines[:-1]):
        words=line.split()
        need(len(words)==3 and words[:2]==[STEM,str(i)],"native sample row/sequence mismatch")
        t=number(float(words[2]))
        need(not pts or t>pts[-1],"non-increasing decoded native PTS")
        pts.append(t)
    words=lines[-1].split();gap=max(b-a for a,b in zip(pts,pts[1:]))
    need(len(words)==7 and words[:4]==["DECODED",STEM,str(len(pts)),"maxGap"] and words[-2:]==["codec","hevc"]
         and math.isclose(number(float(words[4])),gap,rel_tol=1e-7,abs_tol=1e-6),"native HEVC decoder summary mismatch")
    return pts,gap
def decode_original(repo,out):
    """Explicit future Mac-only decoder. Never record, launch or seal.
    No entry point invokes it. Native compilation/execution unverified here.
    """
    repo=Path(repo).resolve();out=Path(out).resolve()
    need(platform.system()=="Darwin" and platform.machine()=="arm64","native Apple Silicon decoder required")
    version=subprocess.check_output(["xcodebuild","-version"],text=True,timeout=30).strip()
    sdk=subprocess.check_output(["xcrun","--sdk","iphonesimulator","--show-sdk-version"],text=True,timeout=30).strip()
    need(version=="Xcode 27.3\nBuild version 27C47" and sdk=="27.3","decoder toolchain mismatch")
    before=movie_identity(out); swift=decoder_source(repo)
    need(not (out/"pts.txt").exists() and not (out/"decoder.json").exists(),"refuse stale decoder ledger")
    with tempfile.TemporaryDirectory(prefix="knowledge-native-decode-") as tmp:
        path=Path(tmp); src=path/"Decode.swift"; binary=path/"decode"
        src.write_bytes(swift)
        subprocess.run(["xcrun","swiftc","-O",str(src),"-o",str(binary)],check=True,timeout=120)
        with (out/"pts.txt").open("xb") as stream:
            subprocess.run([str(binary),str(out)],stdout=stream,check=True,timeout=900)
    ledger=safe(out,"pts.txt",64<<20)
    pts,gap=decode_rows(ledger)
    need(movie_identity(out)==before,"original changed during decode")
    report={"sourceSHA256":sha(swift),"original":before,"ledgerSHA256":sha(ledger),"toolchain":[*version.splitlines(),sdk],"architecture":"arm64"}
    with (out/"decoder.json").open("x") as stream:json.dump(report,stream,sort_keys=True)

def require_sources(repo,out,commit):
    need(type(commit) is str and re.fullmatch(r"[0-9a-f]{40}",commit),"exact expected source commit required")
    for name in PINS:source(repo,name)
    prep=module(repo,"ci/knowledge-two-files-lifecycle-draft/prepare_build.py")
    manifest=object_at(out,"source-manifest.json",2<<20)
    need(set(manifest)=={"sourceCommit","trees","sourceSHA256","case","scope"}
         and manifest["sourceCommit"]==commit and manifest["trees"]==prep.TREES and manifest["case"]==CASE
         and manifest["scope"]=="diagnostic source only","source manifest identity mismatch")
    # Recompute complete tracked input/delta exactly from explicit expected commit.
    rows=prep.source_rows(repo,commit)
    need(manifest["sourceSHA256"]=={name:sha(raw) for name,raw in rows.items()},"prepared source manifest mismatch")
    pins=object_at(out,"binary-pins.json")
    need(set(pins)=={"apps","xctestPluginSHA256","xctestrunSHA256"} and
         set(pins["apps"])=={prep.BUNDLE,prep.RUNNER,*prep.DONORS} and
         all(h(x) for x in [*pins["apps"].values(),pins["xctestPluginSHA256"],pins["xctestrunSHA256"]]),"binary pin schema")
    return prep
def panel(raw):
    chunks=re.split(r"(?m)^[ \t]*\((\d+)\) +([^\n:]+):[ \t]*$",raw)
    rows=[(n,name.strip(),body) for n,name,body in zip(chunks[1::3],chunks[2::3],chunks[3::3])
          if re.search(r"(?m)^\s*Screen Type:\s*Integrated\s*$",body)]
    need(len(rows)==1,"expected exactly one integrated LCD")
    n,name,body=rows[0];size=re.search(r"Pixel Size:\s*\{(\d+),\s*(\d+)\}",body)
    need(re.fullmatch(r"LCD(?:-\d+)?",name) and re.search(r"(?m)^\s*Screen ID:\s*"+n+r"\s*$",body) and size and [int(size[1]),int(size[2])]==PIXELS,"actual native LCD mapping mismatch")
    return n

def identity(out,expected_udid=None):
    phone=object_at(out,"phone.json")
    need(set(phone)=={"udid","name","ios","model","kind","display","pixels","case"}, "phone schema")
    need(phone["name"].startswith("DuoKnowledge-"),"wrong dedicated device name")
    ident(phone["name"].removeprefix("DuoKnowledge-"))
    udid=ident(phone["udid"])
    if expected_udid is not None:need(udid==ident(expected_udid),"expected device UUID mismatch")
    need(all(phone[k]==v for k,v in dict(ios="27.3",model="iPhone18,3",kind=TYPE,pixels=PIXELS,case=CASE).items()),"wrong actual phone identity")
    need(panel(safe(out,"displays.txt",256<<10).decode())==phone["display"],"LCD ID mismatch")
    summary=object_at(out,"summary.json")
    counts=dict(totalTestCount=1,passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
    need(summary.get("result")=="Passed" and all(type(summary.get(k)) is int and summary[k]==v for k,v in counts.items()),"XCTest result")
    c=summary.get("devicesAndConfigurations")
    need(type(c) is list and len(c)==1,"XCTest device ambiguity")
    d=c[0]["device"]
    need(ident(d["deviceId"])==udid and all(d.get(k)==v for k,v in dict(deviceName=phone["name"],modelName="iPhone 17",
         architecture="arm64",osVersion="27.3",osBuildNumber="24C64",platform="iOS Simulator").items()),"native XCTest device identity")
    need(all(type(c[0].get(k)) is int and c[0][k]==v for k,v in dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0).items()),"per-device XCTest outcome")
    cleanup=object_at(out,"cleanup.json")
    need(set(cleanup)=={"cleanupConfirmed","created","udid"} and cleanup["cleanupConfirmed"] is True and cleanup["created"] is True and ident(cleanup["udid"])==udid,"exact dedicated device cleanup missing")
    return phone,summary

def events(out,phone):
    rows=[json.loads(line,object_pairs_hook=unique) for line in safe(out,"events.jsonl",256<<10).decode().splitlines()]
    expected=["device-created","record-request","record-ready","test-start"]+["checkpoint","ack"]*13+["record-stop","diagnostic-complete"]
    need([row.get("event") for row in rows]==expected,"incomplete/duplicate lifecycle event")
    stamps=[number(r["epoch"]) for r in rows]
    need(stamps[0]>0 and all(a<b for a,b in zip(stamps,stamps[1:])),"native lifecycle event chronology")
    def schema(row,keys):need(set(row)=={"event","epoch",*keys},"unexpected event schema")
    schema(rows[0],("udid","name"))
    need(ident(rows[0]["udid"])==ident(phone["udid"]) and rows[0]["name"]==phone["name"],"device-create mismatch")
    schema(rows[1],("codec","display"));need(rows[1]["codec"]=="hevc" and rows[1]["display"]==phone["display"],"original recorder identity")
    schema(rows[2],());schema(rows[3],())
    stages={}
    previous=stamps[3]
    for i,name in enumerate(STAGES):
        request,ack=rows[4+2*i:6+2*i]
        schema(request,("stage","requestEpoch"));schema(ack,("stage",))
        need(request["stage"]==ack["stage"]==name,"checkpoint route order")
        t=number(request["requestEpoch"]);start=number(request["epoch"]);end=number(ack["epoch"])
        # Request is created by the XCTest before host validation. Host logs
        # ACK just after exclusive release; next request may race that log.
        need(previous-2<=t<=start<end and end-t<=75,"checkpoint request/ACK correlation")
        stages[name]=(t,start,end);previous=end
    stop,complete=rows[-2:]
    schema(stop,("sha256","size"))
    need(h(stop["sha256"]) and type(stop["size"]) is int and stop["size"]>0,"original stop identity")
    schema(complete,("state","acceptance"))
    need(complete["state"]=="state checkpoints only; native original recording and receipt still required" and
         complete["acceptance"]=="unverified-original-sample-and-visual-gates","unexpected lifecycle conclusion")
    recorder=safe(out,"record.log",4<<20).decode(errors="strict")
    need(recorder.count("Recording started")==1,"missing/ambiguous original recorder readiness")
    return rows,stages,{"sha256":stop["sha256"],"size":stop["size"]}

def xctest_log(out,phone,summary,rows,stages):
    log=safe(out,"xctest.log",32<<20).decode()
    commands=[]
    for line in log.splitlines():
        s=line.strip()
        if re.search(r"(?:^|/)xcodebuild test-without-building(?: |$)",s):
            argv=shlex.split(s)
            if Path(argv[0]).name=="xcodebuild" and argv[1:2]==["test-without-building"]:commands.append(argv)
    need(len(commands)==1,"missing/ambiguous actual native test invocation")
    args=commands[0]
    for flag,val in (("-destination","platform=iOS Simulator,id="+phone["udid"]),("-parallel-testing-enabled","NO")):
        need(args.count(flag)==1 and args[args.index(flag)+1:args.index(flag)+2]==[val],"native invocation identity")
    need([x for x in args if x.startswith("-only-testing:")]==["-only-testing:"+CASE],"wrong actual XCTest case")
    for flag,base in (("-xctestrun","DuoReader_iphonesimulator27.3-arm64.xctestrun"),("-resultBundlePath","Phone.xcresult")):
        need(args.count(flag)==1 and args.index(flag)+1<len(args) and Path(args[args.index(flag)+1]).name==base,"wrong native plan/result path")
    # Exactly one XCTest case start and pass, not another case's summary.
    cases=re.findall(r"(?m)^\s*Test Case '([^']+)' (started|passed|failed|skipped)[^\n]*$",log)
    case="-[DuoReaderUITests.KnowledgeTwoFilesTests testTwoFilesKnowledgeReturn]"
    need(cases==[(case,"started"),(case,"passed")],"exact native case lifecycle absent")
    marks=[]
    for row in log.splitlines():
        m=re.search(r"(?:^|\s)D09 (\S+) ([0-9]+(?:\.[0-9]+)?)\s*$",row)
        if m and m[1] in STAGES:marks.append((m[1],number(float(m[2]))))
    need([name for name,_ in marks]==list(STAGES),"missing/duplicate/out-of-order XCTest checkpoint marks")
    start=number(summary["startTime"]);finish=number(summary["finishTime"])
    ready=number(rows[2]["epoch"]);test=number(rows[3]["epoch"]);stop=number(rows[-2]["epoch"])
    need(ready<=test and test-2<=start<=stages[STAGES[0]][0] and marks[-1][1]<=finish<=stop and start<finish,"summary time not bound to native recording")
    for i,(name,t) in enumerate(marks):
        req,begin,ack=stages[name]
        need(req<=t and abs(t-ack)<=2 and start<=t<=finish,"XCTest mark does not match host ACK")
        if i:need(marks[i-1][1]<t and marks[i-1][1]<=req,"XCTest mark chronology")
    return start,finish,marks

def evaluate(repo,out,*,commit,expected_udid=None):
    """Strict source/identity/event/sample metadata evaluator only.
    No receipt, no native acceptance flag, no optical/visual equivalence.
    """
    repo=Path(repo).resolve(); out=Path(out).resolve()
    need(out.is_dir() and not out.is_relative_to(repo),"private isolated evidence directory required")
    need({p.name for p in out.iterdir() if p.suffix.lower() in (".mp4",".mov",".m4v")}=={STEM+".mp4"},"exact one continuous original movie required")
    require_sources(repo,out,commit)
    phone,summary=identity(out,expected_udid)
    rows,stages,bound=events(out,phone)
    start,finish,marks=xctest_log(out,phone,summary,rows,stages)
    before=movie_identity(out);need(before==bound,"original heap hash/size differs from recorder stop")
    ledger=safe(out,"pts.txt",64<<20)
    decoder=object_at(out,"decoder.json")
    expected={"sourceSHA256":sha(decoder_source(repo)),"original":before,"ledgerSHA256":sha(ledger),
              "toolchain":["Xcode 27.3","Build version 27C47","27.3"],"architecture":"arm64"}
    need(decoder==expected,"native decoder provenance mismatch")
    pts,gap=decode_rows(ledger)
    table=module(repo,"ci/original_sample_table.py")
    details=table.verify(out/(STEM+".mp4"),pts,PIXELS,hevc=True)
    need(movie_identity(out)==before,"original changed during exact sample verification")
    span=pts[-1]-pts[0]
    need(span>0 and span>=marks[-1][1]-rows[3]["epoch"]-2 and
         span<=rows[-2]["epoch"]-rows[1]["epoch"]+2,"original duration incompatible with checkpoint interval")
    # No attempt to map event epoch to a visual frame or infer optical
    # correctness from timing. Silent content/static frames require a separate
    # native visual gate and actual state evidence replay/authentication.
    return dict(scope="source-identity-event-and-original-sample-metadata-only",
                samples=details["count"],timescale=details["timescale"],codec=details["codec"],
                duration=span,maxGap=gap,checkpoints=len(stages),
                nativeVisualAcceptance="not-evaluated",stateSnapshotReplay="not-evaluated",receipt="not-created")
