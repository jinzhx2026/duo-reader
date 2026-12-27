"""Dormant A02MID actual first-hint midpoint native lifecycle and independent raw evidence gate."""
import base64,argparse,hashlib,importlib.util,json,math,os,plistlib,re,stat,subprocess as sp,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
DIR="ci/a02-midpoint-native-runner-draft"; UI_DIR="ci/a02-midpoint-ui-draft"
UI="DuoReaderUITests/A02MidpointHintUITests.swift"
CASE="DuoReaderUITests/A02MidpointHintUITests/testPhoneHintMidpointTerminateAndColdSeenSuppression"
EXPERIMENT="A02-actual-midpoint-terminate-v1"
MAP="01850105601c6eb6ab49f45fad0b51fdd12bfb6c1b6872d8553d9912cc69f3fc"
MAP36="cd3c8fb3484e096e80addd13103289b5bbcc73d54b1e420d736c4d55f809d5f7"
PAPER="DuoReader/PaperTools.swift"
PRODUCT_POST="eda15c4ff424950f7c1de4e32a7ba389d2ca416d7fafac31af51864be0be18a0"
OBS_POST="4a6a67c47ad84d75a57d464448f6abdc88a4d98a25bad9f316b619c494131c36"
CLIPS=('01-first-midpoint', '02-cold-suppression')
STAGES=("initial","midpoint","stopped","cold","final")
OUT="citation-proof"; SCOPE=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
UI_SHA="96e2c2f3af84fd80b4b7f66b3151d1bab97a0a539b8502061fc7df2abc5b843f"
RECORDER_FILE="ci/record_shelf76.py"; DECODER_FILE="ci/phone_decode.swift"
RECORDER_SHA="e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02"; DECODER_SHA="d62435dcdc563d198daf42ef13f1afc6d1cb50176b65f6ed482823096de1951b"
CAPTURE="ci/d04-native-runner-draft/capture.py"; FILELIST="ci/strict-swift-filelist-draft/filelist.py"; AUDIT="ci/modular-compile-final-audit-draft/audit.py"; BUILD="ci/knowledge-two-files-lifecycle-draft/prepare_build.py"
ORIGINAL_GATE="ci/d09_original_gate.py"; DECODER="ci/cancel-decoder-preflight-draft/decoder.py"; CLEANUP="ci/exact-uuid-cleanup-v2-draft/cleanup.py"; STRUCTURAL="ci/archive-live-generated-v5-draft/structural.py"
PINS={
 UI_DIR+"/A02MidpointHintUITests.swift":"96e2c2f3af84fd80b4b7f66b3151d1bab97a0a539b8502061fc7df2abc5b843f",
 UI_DIR+"/README.md":"1bc9cd207282af1bc90161bb02922be8ab128c936fa937e0742fc9e6b0183172",
 UI_DIR+"/host_observation.py":"e2b90f559000382bced7cb8a0a94966c2783900a712c02f1635ee4df19193e1d",
 UI_DIR+"/midpoint-observer.patch":"e393880112655a95b61a16419c7a98e47504b08e03adf365fdc506cee738cdae",
 UI_DIR+"/prepare.py":"eb7f4168d4165b26eb1389d5fad22713815202cc47ce7e2b8db420459851d8d5",
 UI_DIR+"/replay.py":"2ff24a03310c20b9fe15aed2dadec8f8f7d6763f7e55b609b94d920ee2b71022",
 UI_DIR+"/test_midpoint.py":"1df99375e7f9917eeeda1f137a21485886a7295cd32594d38f7aef7fabfd137f",
 CAPTURE:"3ec5a9e1d6a29f86d9ee73239db593279fca268c75e4c6b6eab2560b3ff4cb44",
 FILELIST:"920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d",
 AUDIT:"17362bc196027b81589c9a2b4d5172bccd5aaf890e4ef31614a8a64e6ed62927",
 BUILD:"4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7",
 STRUCTURAL:"a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317",
 "ci/record_phone_layout.py":"66a413d0e0b65a325de999fe0141ba2761f73b2ab6d2d779657913bb662b97d9",
 RECORDER_FILE:"ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c",
 DECODER_FILE:"b35af59ee2aabc401e0a6411dc37f030a0063ce882e384b503a05d4dd65e3fa5",
 ORIGINAL_GATE:"fe46b4bb5cb6c6f0e48ae839db4d9f5289086fc418ce992129eb6aa688b6e18a",
 "ci/original_sample_table.py":"85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5",
 "ci/d09/d09.py":"af19aa746d8e9db71c7a12eea32e8dd46b4ea115f5fc5856bba5cee8cb11ad22",
 "ci/start-ab/ab.py":"9ef230388f639d7848dc84549657d912d321436a3cb554b559e4aa3132c245a2",
 CLEANUP:"1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f",
 DECODER:"26c1b18067d9bb72f3fa4eaa1dc3d3bdd673bfe46a064f497d9d41b0d081c710",
 "ci/a06-owned-cold-native-draft/bound.py":"a70e2a320f55e7fce85b7f15d58e25b17b0544208e39b0e3bd8c29c1758072a3",
 "ci/modular-compile-gate-draft/gate.py":"032bb34a89ae82eb36dc8fd0c41c124e75e16ee6d52fd520f551a58c0e05cdb4",
}
# Official exact UI source freeze; fixed package hashes remain authoritative.
SOURCE_FREEZE="f37a9432078a6ac77e05f75cf5f9d5380f5e9a04"; SOURCE_TREE="efdfeda0ff7b8e5dbc6c93e4e1a07265dc808e40"
PLISTS={"Config/Reader.plist":"eb93629964ec94edc29b1df5ac8f8b66aa31548703eab5dc6b616599dd0fabb4","Config/Share.plist":"d467bbf928863876c990eb66d9fa4598846aad35137852ab3459ddd8e94e19a2"}
BUNDLE="com.jin.duoreader"
BUNDLES={BUNDLE,BUNDLE+".uitests.xctrunner",BUNDLE+".uitests",BUNDLE+".share"}
TOOLCHAIN=["Xcode 27.3","Build version 27C47","27.3"]
STATE_LIMITS={"state-"+n+".json":6<<20 for n in STAGES}
LIMITS={**{n+".mp4":1<<30 for n in CLIPS},**{n+".log":1<<20 for n in CLIPS},
 "run.log":16<<20,"toolchain.txt":1024,"phone.json":4096,"displays.txt":256<<10,"clips.jsonl":128<<10,
 "checks.json":16<<10,"summary.json":2<<20,"native-tests.json":2<<20,"pts.txt":4<<20,
 "source-manifest.json":64<<10,"generated-before.json":4096,"generated-after.json":4096,"build-pins.json":64<<10,
 "app.SwiftFileList":2<<20,"ui.SwiftFileList":2<<20,
 **STATE_LIMITS}
REQUIRED=set(LIMITS)
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(obj):return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def mapsha(m):return sha(canonical(m))
def unique(pairs):
    d={}
    for k,v in pairs:need(k not in d,"duplicate A02MID JSON key");d[k]=v
    return d
def parse(raw):return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite")))
def finite(v):need(type(v) in (int,float) and math.isfinite(v),"invalid epoch");return float(v)
def regular(p,limit=256<<20):
    p=Path(p);st=p.lstat();need(p.is_absolute() and p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<st.st_size<=limit,"unsafe stable file "+p.name)
    with p.open("rb") as f:
        data=f.read(limit+1);after=os.fstat(f.fileno())
    need(len(data)==st.st_size==after.st_size and (st.st_dev,st.st_ino,st.st_mtime_ns,st.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_mtime_ns,after.st_ctime_ns),"changed stable file")
    return data
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=90)
def pin(root,ref,name,*,live=False):
    raw=git(root,"show",ref+":"+name);need(sha(raw)==PINS[name] and git(root,"ls-tree",ref,"--",name).startswith(b"100644 blob "),"exact activation source "+name)
    post={RECORDER_FILE:RECORDER_SHA,DECODER_FILE:DECODER_SHA}.get(name,PINS[name])
    wants={PINS[name],post} if live is None else {post if live else PINS[name]}
    need(sha(regular(root/name)) in wants,"exact current input "+name)
    return raw
def pins(root,ref,live=False):
    need(re.fullmatch("[0-9a-f]{40}",ref),"exact ref")
    git(root,"merge-base","--is-ancestor",SOURCE_FREEZE,ref)
    need(git(root,"rev-parse",SOURCE_FREEZE+"^{tree}").decode().strip()==SOURCE_TREE,"source freeze")
    need(git(root,"ls-tree","-r",ref,"--",UI_DIR)==git(root,"ls-tree","-r",SOURCE_FREEZE,"--",UI_DIR),"exact frozen A02MID UI package")
    for n in PINS:
        raw=pin(root,ref,n,live=live)
        need(git(root,"show",SOURCE_FREEZE+":"+n)==raw,"exact frozen support "+n)
def module(root,ref,name,live=False):
    pin(root,ref,name,live=live);spec=importlib.util.spec_from_file_location("isolated_a02mid_"+Path(name).stem,root/name);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def write(root,name,data):
    p=root/name
    with p.open("xb") as f:f.write(data)
def source_manifest(ref,map37):
    need(type(map37) is dict and len(map37)==37 and mapsha(map37)==MAP and map37.get(UI)==UI_SHA and map37.get(PAPER)==OBS_POST and mapsha({n:(PRODUCT_POST if n==PAPER else h) for n,h in map37.items() if n!=UI})==MAP36,"exact full37")
    need(sum(n.startswith("DuoReader/") and n.endswith(".swift") for n in map37)==35 and sum(n.startswith("DuoReaderUITests/") and n.endswith(".swift") for n in map37)==2,"35 App+2 XCTest")
    return dict(version="A02MID-SOURCE-1",case=CASE,experiment=EXPERIMENT,ref=ref,map37=map37,productPaperSHA256=PRODUCT_POST,observerPaperSHA256=OBS_POST,recorderSHA256=RECORDER_SHA,decoderSHA256=DECODER_SHA)
def prepare(root,ref):
    pins(root,ref);p=module(root,ref,UI_DIR+"/prepare.py");old,follow,g,map37=p.load(root,ref)
    manifest=source_manifest(ref,map37);old.prepare(root,ref,follow,g)
    cap=module(root,ref,CAPTURE);cap.CLIPS=CLIPS
    for name,fn,want in ((RECORDER_FILE,cap.record_source,RECORDER_SHA),(DECODER_FILE,cap.decode_source,DECODER_SHA)):
        data=fn(regular(root/name));need(sha(data)==want,"exact capture transform")
        (root/name).write_bytes(data)
    pins(root,ref,True)
    return manifest
def validate_source(root,ref,proof,live=False):
    pins(root,ref,live)
    m=parse(regular(proof/"source-manifest.json",64<<10))
    need(m==source_manifest(ref,m["map37"]),"exact source identity")
    return m
def generated(root,ref):
    m=validate_source(root,ref,root/OUT,True)
    names=lambda raw:set(raw.decode().rstrip("\0").split("\0"))-{""}
    actual=names(git(root,"diff","--name-only","-z",ref,"--",*SCOPE));extra=names(git(root,"ls-files","--others","-z","--",*SCOPE))
    need(actual|extra==set(m["map37"])|set(PLISTS) and not actual&extra,"exact prepared generated scope")
    for n,h in m["map37"].items():need(sha(regular(root/n))==h and stat.S_IMODE((root/n).stat().st_mode)==0o644,"exact prepared bytes")
    sys.path.insert(0,str(root/"ci/modular-compile-gate-draft"))
    audit=module(root,ref,AUDIT);pbx=regular(root/"DuoReader.xcodeproj/project.pbxproj",8<<20)
    for name,h in PLISTS.items():
        raw=regular(root/name,32768);obj=plistlib.loads(raw,fmt=plistlib.FMT_XML,dict_type=audit.UniqueDict)
        need(sha(raw)==h and audit.canonical(obj)==audit.canonical(audit.EXPECTED[name]) and re.search(rb"\bINFOPLIST_FILE\s*=\s*\"?"+re.escape(name.encode())+rb"\"?\s*;",pbx),"exact generated plist")
    need(b"A02MidpointHintUITests.swift" in pbx,"exact new test in generated project")
    return dict(plists=PLISTS,pbxSHA256=sha(pbx))
def build_artifacts(root,ref):
    m=validate_source(root,ref,root/OUT,True);g=generated(root,ref)
    need(parse(regular(root/OUT/"generated-before.json",4096))==g==parse(regular(root/OUT/"generated-after.json",4096)),"generated raw before/after identity")
    cap=module(root,ref,CAPTURE)
    cap.CASE=CASE;cap.EXPERIMENT=EXPERIMENT
    cap.verify_scope=lambda r,rf,generated_:generated(r,rf)
    cap.expected_source=lambda r,rf:dict(combined35={n:h for n,h in m["map37"].items() if n!=UI},extra={UI:UI_SHA})
    base,plan=cap.build_artifacts(root,ref)
    filelists=module(root,ref,FILELIST);inter=root/"build/Build/Intermediates.noindex"
    strict=filelists.verify(root,set(m["map37"]),inter)
    raw_lists={}
    for target,name in (("DuoReader","app.SwiftFileList"),("DuoReaderUITests","ui.SwiftFileList")):
        choices=sorted(inter.rglob(target+".build/Objects-normal/arm64/*.SwiftFileList"))
        rows=[filelists.regular(q) for q in choices]
        valid=[raw for raw in rows if sha(raw) in strict[target]["matchingFileSHA256"]]
        need(valid,"actual raw matched compiler input file")
        raw_lists[name]=valid[0]
    need({k:v["required"] for k,v in strict.items()}=={"DuoReader":35,"DuoReaderUITests":2},"exact compiler-list counts")
    return dict(version="A02MID-BUILD-1",case=CASE,sourceSHA256=base["sourceSHA256"],generated=g,binaries=base["binaries"],planSHA256=base["planSHA256"],swiftFileLists=strict,checkoutPath=str(root)),plan,raw_lists
def native_modules(root,ref,live):
    pins(root,ref,live)
    sys.path[:0]=[str(root/"ci/d09"),str(root/"ci")]
    import d09,record_phone_layout as phone,record_shelf76 as recorder,d09_original_gate as gate
    return d09,phone,recorder,gate
def encode_state(row,raw,ack=None):
    return canonical(dict(row=row,raw={k:(base64.b64encode(v).decode("ascii") if v is not None else None) for k,v in raw.items()},ack=ack))
def decode_state(payload,stage):
    obj=parse(payload);need(type(obj) is dict and set(obj)=={"row","raw","ack"} and type(obj["raw"]) is dict and set(obj["raw"])=={"events","prefs"},"exact raw state envelope")
    need((obj["ack"] is not None)==(stage=="midpoint"),"exact structured ACK envelope")
    raw={k:(base64.b64decode(v,validate=True) if v is not None else None) for k,v in obj["raw"].items()}
    need(encode_state(obj["row"],raw,obj["ack"])==payload,"canonical unmodified raw bytes")
    return obj["row"],raw,obj["ack"]
def verify_state(root,ref,proof,uid,log):
    replay=module(root,ref,UI_DIR+"/replay.py")
    rows=[];snapshots={};ack=None;hashes={}
    for stage in STAGES:
        name="state-"+stage+".json";payload=regular(proof/name,STATE_LIMITS[name])
        row,raw,stored_ack=decode_state(payload,stage);rows.append(row);snapshots[stage]=raw;hashes[stage]=sha(payload)
        if stored_ack is not None:ack=stored_ack
    report=replay.verify(rows,snapshots,uid,log)
    need(replay.marks(log)[2]==ack,"actual ACK bytes/runner agreement")
    return rows,report,hashes
def record(root,ref):
    before,plan,raw_lists=build_artifacts(root,ref)
    need(parse(regular(root/OUT/"build-pins.json",64<<10))==before and all(regular(root/OUT/n,LIMITS[n])==b for n,b in raw_lists.items()),"pre-record build/raw files drift")
    d09,phone,recorder,_=native_modules(root,ref,True)
    # The pinned host observation adapter imports its exact sibling replay.
    sys.path.insert(0,str(root/UI_DIR));pin(root,ref,UI_DIR+"/replay.py")
    obs=module(root,ref,UI_DIR+"/host_observation.py")
    original_wait,original_confirm,original_clip,original_end_wait=phone.wait_for,phone.confirm,phone.clip,recorder.wait_for
    rows=[];context={};uid=os.environ["PHONE_UDID"]
    def save(stage,row,raw,ack=None):
        need(stage==STAGES[len(rows)],"exact checkpoint order")
        payload=encode_state(row,raw,ack)
        write(root/OUT,"state-"+stage+".json",payload);rows.append(row)
        print("A02MID_OBSERVED",stage,sha(payload),flush=True)
    def snapshot(stage,signal_path):
        row,raw=obs.capture(context["root"],uid,stage,signal_path,rows[-1] if rows else None)
        save(stage,row,raw)
    def confirm(*a):
        row=original_confirm(*a);need(row.get("name")=="PhoneLayout" and not context,"fresh dedicated phone")
        need(row.get("udid")==uid,"same actual recording UUID")
        context["root"]=Path(row["dataPath"]);return row
    def wait(test,folder,pattern,since):
        if pattern=="*/Documents/phone-layout-*/01-categories.start":pattern="*/Documents/phone-layout-*/"+CLIPS[0]+".start"
        return original_wait(test,folder,pattern,since)
    def observed_clip(name,io,screen,test,start):
        if name==CLIPS[0]:snapshot("initial",start)
        original_clip(name,io,screen,test,start)
    def state_wait(test,folder,pattern,since):
        if pattern==CLIPS[0]+".end":
            signal_path=original_end_wait(test,folder,CLIPS[0]+".midpoint",since)
            row,raw,ack=obs.watch_midpoint(context["root"],uid,signal_path,rows[0],lambda:test.poll() is None)
            save("midpoint",row,raw,ack)
            end=original_end_wait(test,folder,pattern,since);snapshot("stopped",end);return end
        if pattern==CLIPS[1]+".end":
            signal_path=original_end_wait(test,folder,CLIPS[1]+".cold-suppressed",since)
            snapshot("cold",signal_path);recorder.ack(signal_path)
            end=original_end_wait(test,folder,pattern,since);snapshot("final",end);return end
        return original_end_wait(test,folder,pattern,since)
    phone.wait_for,phone.confirm,phone.CASE,phone.NAMES,phone.clip=wait,confirm,CASE,CLIPS,observed_clip
    recorder.wait_for=state_wait
    sys.argv=["record_phone_layout.py",str(plan)]
    try:phone.main()
    finally:
        phone.wait_for,phone.confirm,phone.clip,recorder.wait_for=original_wait,original_confirm,original_clip,original_end_wait
        for stem in CLIPS:
            movie=root/OUT/(stem+".mp4")
            if movie.is_file():recorder.event(stem,"original",sha256=d09.movie_digest(movie))
    need(len(rows)==5,"all actual observations captured")
    after,_,again=build_artifacts(root,ref)
    need(after==before and again==raw_lists and all(regular(root/OUT/n,LIMITS[n])==b for n,b in again.items()),"actual compiled binaries/raw inputs unchanged")
    print("A02MID_BUILD_UNCHANGED",mapsha(after),flush=True)
def created(root,ref,uid):
    c=module(root,ref,CLEANUP);print("A02MID_CREATED",canonical(dict(uuid=c.identity(uid),runtime=c.RUNTIME,experiment=EXPERIMENT)).decode(),flush=True)
def boot(root,ref,uid):
    _,phone,_,_=native_modules(root,ref,True);a=module(root,ref,"ci/start-ab/ab.py");old=phone.confirm
    def confirm(*args):
        row=old(*args);need(row.get("name")=="PhoneLayout","exact fresh device name");return row
    phone.confirm=confirm;r={}
    try:a.boot_device(uid,r,phone,retry_list=True)
    finally:print("A02MID_BOOT",canonical(r).decode(),flush=True)
def cleanup(root,ref,uid):
    c=module(root,ref,CLEANUP);ident=dict(uuid=c.identity(uid),runtime=c.RUNTIME,experiment=EXPERIMENT)
    line="A02MID_CREATED "+canonical(ident).decode()
    # Never clean an arbitrary external simulator; exact created ledger required.
    need(regular(root/OUT/"run.log",16<<20).decode().splitlines().count(line)==1,"exact fresh create binding")
    result=c.cleanup(uid);print("A02MID_CLEANUP",canonical(dict(ident,report=result)).decode(),flush=True)
    need(result.get("cleanupConfirmed") is True,"exact fresh cleanup")
def decoder(root,ref,action):
    d=module(root,ref,DECODER);d.SOURCE_SHA=DECODER_SHA
    if action=="compile":d.compile_decoder(root,d.folder_from_env())
    else:d.decode_originals(root,d.folder_from_env())
def validate_build(m,b,generated_report,filelists=None,raw_lists=None):
    need(type(b) is dict and set(b)=={"version","case","sourceSHA256","generated","binaries","planSHA256","swiftFileLists","checkoutPath"} and b["version"]=="A02MID-BUILD-1" and b["case"]==CASE,"compiled build shape")
    need(b["sourceSHA256"]==sha(canonical(m)) and b["generated"]==generated_report,"build source/generated identity")
    h=lambda v:type(v) is str and re.fullmatch("[0-9a-f]{64}",v) is not None
    need(type(generated_report) is dict and set(generated_report)=={"plists","pbxSHA256"} and generated_report["plists"]==PLISTS and h(generated_report["pbxSHA256"]),"strict generated report")
    need(type(b["binaries"]) is dict and set(b["binaries"])==BUNDLES and all(h(x) for x in b["binaries"].values()) and h(b["planSHA256"]),"exact compiled binary pins")
    lists=b["swiftFileLists"];need(type(lists) is dict and set(lists)=={"DuoReader","DuoReaderUITests"},"strict compiler records")
    for target,count in (("DuoReader",35),("DuoReaderUITests",2)):
        row=lists[target];need(type(row) is dict and set(row)=={"required","matchingFileSHA256"} and type(row["required"]) is int and row["required"]==count,"strict exact compiler count")
        hashes=row["matchingFileSHA256"];need(type(hashes) is list and hashes and hashes==sorted(set(hashes)) and all(h(x) for x in hashes),"strict compiler-list identity")
    path=b["checkoutPath"]
    need(type(path) is str and path.startswith("/") and str(Path(path))==path and "\n" not in path and "\r" not in path and ".." not in Path(path).parts,"exact captured compiler root path")
    if filelists is not None or raw_lists is not None:
        need(filelists is not None and type(raw_lists) is dict and set(raw_lists)=={"app.SwiftFileList","ui.SwiftFileList"},"raw compiler-list coverage")
        for target,prefix,raw_name in (("DuoReader","DuoReader/","app.SwiftFileList"),("DuoReaderUITests","DuoReaderUITests/","ui.SwiftFileList")):
            raw=raw_lists[raw_name];wanted={os.fsencode(path+"/"+n) for n in m["map37"] if n.startswith(prefix)}
            need(len(wanted)==lists[target]["required"] and wanted<=filelists.records(raw) and sha(raw) in lists[target]["matchingFileSHA256"],"independent raw compiler-list membership")
    return True
def structural_span(replay,log,events,decoded,summary,rows):
    times,stable,ack=replay.marks(log)
    starts=[times["arm:"+n+":start"] for n in CLIPS];ends=[times["arm:"+n+":end"] for n in CLIPS]
    start,finish=finite(summary["startTime"]),finite(summary["finishTime"])
    need(start<=starts[0]<ends[0]<starts[1]<ends[1]<=finish,"actual testcase time span")
    groups=(("first-begin","arm:01-first-midpoint:midpoint","ack","terminate","stopped"),("relaunched","cold-begin","stable:cold-window-end","cold-window-end","arm:02-cold-suppression:cold-suppressed","long-press-begin","long-press-open","focus-hide","stable:final-window-end","final-window-end"))
    result={}
    for i,(clip,keys) in enumerate(zip(CLIPS,groups)):
        phases=[e for e in events if e.get("clip")==clip]
        need([e.get("phase") for e in phases]==["request","ready","released","result","stop","original"],"exact capture events")
        req,ready,released,end,stop,original=phases
        begin=finite(ready["epoch"]);release=finite(released["epoch"]);end_epoch=finite(end["runner"]);stop_epoch=finite(stop["epoch"])
        need(req["runner"]==starts[i] and end_epoch==ends[i],"actual UI arm/capture match")
        need(all(release<=times[k]<=end_epoch for k in keys),"actual UI outside original recording span")
        if i==0:
            need(rows[0]["readEnd"]<=req["epoch"] and release<=rows[1]["readStart"]<=rows[1]["readEnd"]<=times["ack"] and rows[2]["readEnd"]<=end["epoch"],"actual first capture/raw checkpoint timing")
        else:
            need(release<=rows[3]["readStart"]<=rows[3]["readEnd"]<=times["long-press-begin"] and rows[4]["readEnd"]<=end["epoch"],"actual cold capture/raw checkpoint timing")
        pts=decoded[clip];duration=pts[-1]-pts[0]
        need(-.01<=pts[0]<=1 and max(0,end_epoch-release-2)<=duration<=stop_epoch-begin+3,"original duration versus actual UI")
        result[clip]=dict(firstMarker=times[keys[0]],lastMarker=times[keys[-1]],duration=duration)
    return result
def binding(root,proof,ref,*,complete,live=False):
    proof=Path(proof).resolve();m=validate_source(root,ref,proof,live)
    d09,phone_mod,record_mod,gate=native_modules(root,ref,live)
    need(not (proof/"manifest.json").exists() and not (proof/"manifest.json").is_symlink(),"never relabel old receipt")
    def raw(n):return regular(proof/n,LIMITS[n])
    def obj(n):return parse(raw(n))
    log=raw("run.log").decode("utf8","strict");lines=log.splitlines()
    def one(prefix):
        rows=[(i,l[len(prefix):]) for i,l in enumerate(lines) if l.startswith(prefix)]
        need(len(rows)==1,"missing or duplicate actual marker "+prefix);return rows[0]
    source=one("A02MID_SOURCE_PREPARED ");begin=one("D09 DECODER_PREFLIGHT_BEGIN");compiledec=one("D09 DECODER_PREFLIGHT_OK ");create=one("A02MID_CREATED ");gb=one("A02MID_GENERATED_BEFORE ");ga=one("A02MID_GENERATED_AFTER ");built=one("A02MID_BUILD_PINS ");boot=one("A02MID_BOOT ");start=one("A02MID_UI first-begin ");finish=one("A02MID_UI final-window-end ");unchanged=one("A02MID_BUILD_UNCHANGED ");clean=one("A02MID_CLEANUP ");decoded=one("D09 PREFLIGHT_DECODER_EXECUTED ")
    order=[x[0] for x in (source,begin,compiledec,create,gb,ga,built,boot,start,finish,unchanged,clean,decoded)]
    need(order==sorted(set(order)) and source[1]==MAP and begin[1]=="","exact native marker chronology")
    t=raw("toolchain.txt");need(t.decode().splitlines()==TOOLCHAIN,"exact actual native toolchain")
    dec=parse(compiledec[1]);need(type(dec) is dict and set(dec)=={"source_sha256","toolchain_sha256","binary_sha256"} and dec["source_sha256"]==DECODER_SHA and dec["toolchain_sha256"]==sha(t) and re.fullmatch("[0-9a-f]{64}",dec["binary_sha256"]) and parse(decoded[1])==dec,"same exact precompiled decoder used")
    p=obj("phone.json");uid=p["udid"].lower();identity=dict(uuid=uid,runtime=p["runtime"],experiment=EXPERIMENT)
    need(parse(create[1])==identity,"fresh device binding")
    cleanup_report={"steps":{"shutdown":"ok","delete":"ok","cleanupVerify":"ok"},"observations":{"cleanupVerify":"absent"},"shutdownConfirmed":True,"deleteConfirmed":True,"shutdownStateObserved":False,"cleanupAbsenceConfirmed":True,"cleanupConfirmed":True}
    need(parse(clean[1])==dict(identity,report=cleanup_report),"strict same fresh UUID cleanup")
    b=parse(boot[1]);steps=b.get("bootSteps",[]);names=[s.get("step") for s in steps]
    need(b.get("stage")=="boot-freshness" and names in (["command","status","list","model","runtime","freshness"],["command","status","list","list-retry","model","runtime","freshness"]),"exact native boot/freshness")
    for step in steps:
        want="timeout" if step["step"]=="list" and "list-retry" in names else "ok"
        need(step.get("status")==want or step["step"]=="command" and step.get("status")=="nonzero","actual boot phase failure")
    before=obj("generated-before.json");after=obj("generated-after.json");build=obj("build-pins.json")
    need(before==after==parse(gb[1])==parse(ga[1]),"actual generated before/after logs")
    validate_build(m,build,before,module(root,ref,FILELIST),{n:raw(n) for n in ("app.SwiftFileList","ui.SwiftFileList")});need(built[1]==unchanged[1]==mapsha(build),"actual before/after compiled build identity")
    r=module(root,ref,UI_DIR+"/replay.py")
    rows,state,hashes=verify_state(root,ref,proof,uid,log)
    seen=[line.split()[1:] for line in lines if line.startswith("A02MID_OBSERVED ")]
    need(seen==[[stage,hashes[stage]] for stage in STAGES],"exact actual raw observation markers")
    summary=obj("summary.json");st=module(root,ref,STRUCTURAL);st.CASE=CASE
    test=st.actual_tests(raw("native-tests.json"),summary,dict(p,name="PhoneLayout"))
    flags=dict(case=CASE,experiment=EXPERIMENT,sourceMap=MAP,strictCleanup=True,rawStateSHA256=hashes,seenBeforeTerminate=True,legacyDismissalBeforeColdGesture=False,guaranteedHardKillFlush=False,visualReview="pending")
    if complete:need(obj("checks.json")==flags,"exact checks independent replay")
    else:write(proof,"checks.json",canonical(flags))
    gate.CASES={CASE};gate.CLIPS=CLIPS;gate.MEMBERS=REQUIRED
    originals=gate.verify(proof,case=CASE);need(originals["mode"]=="pre-seal","strict original gate")
    for clip in CLIPS:need(b"Recording started" in raw(clip+".log"),"actual recorder readiness log")
    events=[parse(row) for row in raw("clips.jsonl").splitlines()]
    span=structural_span(r,log,events,gate.decoder_rows(raw("pts.txt")),summary,rows)
    detail=dict(case=CASE,experiment=EXPERIMENT,originals=originals["originals"],spans=span)
    marker="A02MID ORIGINAL SAMPLE GATE OK "
    if complete:
        row=one(marker);need(row[0]>decoded[0] and parse(row[1])==detail,"actual original gate marker")
        need(lines.count("A02MID_NATIVE_STRUCTURAL_PASS")==1 and lines.index("A02MID_NATIVE_STRUCTURAL_PASS")>row[0],"actual terminal structural marker")
    else:
        need(not any(l.startswith(marker) for l in lines),"old original gate marker")
        print(marker+canonical(detail).decode(),flush=True)
        print("A02MID_NATIVE_STRUCTURAL_PASS",flush=True)
    return dict(case=CASE,experiment=EXPERIMENT,uuid=uid,sourceSHA256=build["sourceSHA256"],buildSHA256=mapsha(build),
                test=test,state=state,rawStateSHA256=hashes,originals=originals["originals"],spans=span,strictCleanup=True,visualReview="pending")
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=("prepare","generated-before","generated-after","build-pins","record","created","boot","cleanup","decoder-compile","decoder-decode","gate"))
    a.add_argument("--ref",required=True);a.add_argument("--uid");x=a.parse_args()
    root=Path.cwd().resolve();ref=x.ref
    if x.mode=="prepare":print(canonical(prepare(root,ref)).decode())
    elif x.mode.startswith("generated-"):
        g=generated(root,ref);write(root/OUT,x.mode+".json",canonical(g)); print("A02MID_GENERATED_"+x.mode.split("-")[-1].upper(),canonical(g).decode(),flush=True)
    elif x.mode in ("build-pins","record"):
        if x.mode=="record":record(root,ref)
        else:
            b,_,raw_lists=build_artifacts(root,ref)
            for n,raw in raw_lists.items():write(root/OUT,n,raw)
            write(root/OUT,"build-pins.json",canonical(b));print("A02MID_BUILD_PINS",mapsha(b),flush=True)
    elif x.mode in ("created","boot","cleanup"):globals()[x.mode](root,ref,x.uid)
    elif x.mode.startswith("decoder-"):decoder(root,ref,x.mode.split("-")[-1])
    elif x.mode=="gate":binding(root,root/OUT,ref,complete=False,live=True)
if __name__=="__main__":main()
