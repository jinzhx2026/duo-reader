"""Dormant E01 actual Files/long-row native lifecycle and independent raw evidence gate."""
import argparse,hashlib,importlib.util,json,math,os,plistlib,re,stat,subprocess as sp,sys,time
from pathlib import Path
sys.dont_write_bytecode=True
DIR="ci/e01-imported-native-runner-draft"; UI_DIR="ci/e01-imported-ui-draft"
UI="DuoReaderUITests/E01ImportedAnnotationUITests.swift"
CASE="DuoReaderUITests/E01ImportedAnnotationUITests/testActualFilesLongParagraphExactDoubleTap"
EXPERIMENT="E01-actual-imported-long-row-v1"
MAP="2ffec88a492e333483dc1641157c0de3322478568c6206790367e9ac58740088"
MAP36="937767ef92eda580b85a4d20223908a761a27b4fdca38a7bc12a1e752eff761b"
CLIPS=("01-export","02-import")
OUT="citation-proof"; SCOPE=("DuoReader","Config","Share","DuoReaderUITests","project.yml")
FIXTURE=UI_DIR+"/E01HarborLong.txt"; FIX_SHA="25e87b878c2a87206fc5c27d4664045024deb091ae908033b3601b4531fcfdd7"; UI_SHA="98e80efbec8660813fdd2d140a143b677e1b1291a1d66905f27dc3d202ad1860"
DONOR_SHA="06012128aebac5dac51d983f8bfbbc08180c099b0fe9b3bbe0aa05720de3b188"; DONOR_PROJECT="eb5cb70cff8641a3cf0a106f1acd940ea0128990ed36f932211deaf00360d157"
RECORDER_FILE="ci/record_shelf76.py"; DECODER_FILE="ci/phone_decode.swift"
RECORDER_SHA="e0f4bbe1ef664220186fc9230064b0c28a8a5583eae68c045c45f6709a883a02"; DECODER_SHA="8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5"
CAPTURE="ci/d04-native-runner-draft/capture.py"; FILELIST="ci/strict-swift-filelist-draft/filelist.py"; AUDIT="ci/modular-compile-final-audit-draft/audit.py"; BUILD="ci/knowledge-two-files-lifecycle-draft/prepare_build.py"
ORIGINAL_GATE="ci/d09_original_gate.py"; DECODER="ci/cancel-decoder-preflight-draft/decoder.py"; CLEANUP="ci/exact-uuid-cleanup-v2-draft/cleanup.py"; STRUCTURAL="ci/archive-live-generated-v5-draft/structural.py"
PINS={
 UI_DIR+"/prepare.py":"a6971bae33de71541388a87682e519388b1b096be9173bdc9bdd1f602ee06b61",
 UI_DIR+"/replay.py":"675f384801232bee97097f66ae08217a345333a4ccae502deb9acf4cd0205e99",
 UI_DIR+"/test_native.py":"e3a87bf95b174a797a452d8240bb0d03ecee96932f6bb3ae53f51bfbb47715cc",
 UI_DIR+"/README.md":"a648f709173e6099d3726dd473891ced01463e7be1c96a52f91f3358f07e182e",
 FIXTURE:FIX_SHA, UI_DIR+"/E01ImportedAnnotationUITests.swift":UI_SHA,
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
SOURCE_FREEZE="11705eb4b2ad7476590a8fc5677d1610f3a3d493"; SOURCE_TREE="4d560f9a9f7a3d6979b5a66a47213ca4404ec6fb"
PLISTS={"Config/Reader.plist":"eb93629964ec94edc29b1df5ac8f8b66aa31548703eab5dc6b616599dd0fabb4","Config/Share.plist":"d467bbf928863876c990eb66d9fa4598846aad35137852ab3459ddd8e94e19a2"}
BUNDLE="com.jin.duoreader"; DONOR_BUNDLE="com.jin.orbitcourier"
BUNDLES={BUNDLE,BUNDLE+".uitests.xctrunner",BUNDLE+".uitests",BUNDLE+".share",DONOR_BUNDLE}
TOOLCHAIN=["Xcode 27.3","Build version 27C47","27.3"]
STATE_LIMITS={"source-original.txt":1878,"catalog.json":2<<20,"prefs.plist":4<<20}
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
    for k,v in pairs:need(k not in d,"duplicate E01 JSON key");d[k]=v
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
    need(git(root,"ls-tree","-r",ref,"--",UI_DIR)==git(root,"ls-tree","-r",SOURCE_FREEZE,"--",UI_DIR),"exact frozen E01 UI package")
    for n in PINS:
        raw=pin(root,ref,n,live=live)
        need(git(root,"show",SOURCE_FREEZE+":"+n)==raw,"exact frozen support "+n)
def module(root,ref,name,live=False):
    pin(root,ref,name,live=live);spec=importlib.util.spec_from_file_location("isolated_e01_"+Path(name).stem,root/name);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def write(root,name,data):
    p=root/name
    with p.open("xb") as f:f.write(data)
def source_manifest(ref,map37):
    need(type(map37) is dict and len(map37)==37 and mapsha(map37)==MAP and map37.get(UI)==UI_SHA and mapsha({n:h for n,h in map37.items() if n!=UI})==MAP36,"exact full37")
    need(sum(n.startswith("DuoReader/") and n.endswith(".swift") for n in map37)==35 and sum(n.startswith("DuoReaderUITests/") and n.endswith(".swift") for n in map37)==2,"35 App+2 XCTest")
    return dict(version="E01-SOURCE-1",case=CASE,experiment=EXPERIMENT,ref=ref,map37=map37,fixtureSHA256=FIX_SHA,donorSHA256=DONOR_SHA,donorProjectSHA256=DONOR_PROJECT,recorderSHA256=RECORDER_SHA,decoderSHA256=DECODER_SHA)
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
    need(b"E01ImportedAnnotationUITests.swift" in pbx,"exact new test in generated project")
    return dict(plists=PLISTS,pbxSHA256=sha(pbx))
def donor(root,ref,out):
    p=module(root,ref,UI_DIR+"/prepare.py");p.emit_donor(root,ref,out)
    need(sha(regular(out/"Courier.swift"))==DONOR_SHA and sha(regular(out/"project.yml"))==DONOR_PROJECT,"exact donor")
def build_artifacts(root,ref,donor_root):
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
    need(sha(regular(donor_root/"Courier.swift"))==DONOR_SHA and sha(regular(donor_root/"project.yml"))==DONOR_PROJECT,"exact compiled donor source")
    donor_app=donor_root/"donor-build/Build/Products/Debug-iphonesimulator/OrbitCourier.app"
    exe=module(root,ref,BUILD).bundle_executable(donor_app,DONOR_BUNDLE,donor_root)
    need(sp.check_output(["xcrun","lipo","-archs",str(exe)],text=True,timeout=30).strip()=="arm64","exact donor binary arch")
    return dict(version="E01-BUILD-1",case=CASE,sourceSHA256=base["sourceSHA256"],generated=g,binaries={**base["binaries"],DONOR_BUNDLE:sha(regular(exe))},planSHA256=base["planSHA256"],swiftFileLists=strict,checkoutPath=str(root)),plan,raw_lists
def native_modules(root,ref,live):
    pins(root,ref,live)
    sys.path[:0]=[str(root/"ci/d09"),str(root/"ci")]
    import d09,record_phone_layout as phone,record_shelf76 as recorder,d09_original_gate as gate
    return d09,phone,recorder,gate
def record(root,ref,donor_root):
    before,plan,raw_lists=build_artifacts(root,ref,donor_root)
    need(parse(regular(root/OUT/"build-pins.json",64<<10))==before and all(regular(root/OUT/n,LIMITS[n])==b for n,b in raw_lists.items()),"pre-record build/raw files drift")
    d09,phone,recorder,gate=native_modules(root,ref,True)
    original_confirm=phone.confirm
    def confirm(*a):
        row=original_confirm(*a);need(row.get("name")=="PhoneLayout","fresh phone name");return row
    phone.confirm=confirm;d09.CASE=CASE
    try:d09.record(str(plan))
    finally:phone.confirm=original_confirm
    after,_,again=build_artifacts(root,ref,donor_root)
    need(after==before and again==raw_lists and all(regular(root/OUT/n,LIMITS[n])==b for n,b in again.items()),"actual compiled binaries/raw inputs unchanged")
    print("E01_BUILD_UNCHANGED",mapsha(after),flush=True)
def created(root,ref,uid):
    c=module(root,ref,CLEANUP);print("E01_CREATED",canonical(dict(uuid=c.identity(uid),runtime=c.RUNTIME,experiment=EXPERIMENT)).decode(),flush=True)
def boot(root,ref,uid):
    _,phone,_,_=native_modules(root,ref,True);a=module(root,ref,"ci/start-ab/ab.py");old=phone.confirm
    def confirm(*args):
        row=old(*args);need(row.get("name")=="PhoneLayout","exact fresh device name");return row
    phone.confirm=confirm;r={}
    try:a.boot_device(uid,r,phone,retry_list=True)
    finally:print("E01_BOOT",canonical(r).decode(),flush=True)
def cleanup(root,ref,uid):
    c=module(root,ref,CLEANUP);ident=dict(uuid=c.identity(uid),runtime=c.RUNTIME,experiment=EXPERIMENT)
    line="E01_CREATED "+canonical(ident).decode()
    # Never clean an arbitrary external simulator; exact created ledger required.
    need(regular(root/OUT/"run.log",16<<20).decode().splitlines().count(line)==1,"exact fresh create binding")
    result=c.cleanup(uid);print("E01_CLEANUP",canonical(dict(ident,report=result)).decode(),flush=True)
    need(result.get("cleanupConfirmed") is True,"exact fresh cleanup")
def decoder(root,ref,action):
    d=module(root,ref,DECODER);d.SOURCE_SHA=DECODER_SHA
    if action=="compile":d.compile_decoder(root,d.folder_from_env())
    else:d.decode_originals(root,d.folder_from_env())
def container(uid):
    need(re.fullmatch("[0-9A-Fa-f-]{36}",uid),"exact device UUID")
    raw=sp.check_output(["xcrun","simctl","get_app_container",uid,BUNDLE,"data"],text=True,timeout=8).strip()
    p=Path(raw);expected=(Path.home()/"Library/Developer/CoreSimulator/Devices"/uid/"data/Containers/Data/Application").resolve()
    need(p.is_absolute() and p.resolve()==p and p.is_dir() and p.parent==expected,"actual same UUID container")
    return p
def read_state(data):
    collection=data/"Library/Application Support/Collection";need(collection.is_dir() and collection.resolve()==collection,"actual Collection scope")
    original=collection/(FIX_SHA+".txt")
    names=[p.name for p in collection.iterdir() if p.suffix.lower() in (".txt",".pdf",".epub",".docx")]
    need(names==[original.name],"one actual imported file")
    incoming=collection/"Incoming";need(not incoming.exists() and not incoming.is_symlink() or incoming.is_dir() and incoming.resolve()==incoming and not any(incoming.iterdir()),"no pending import")
    paths={"source-original.txt":original,"catalog.json":collection/"index.json","prefs.plist":data/"Library/Preferences"/(BUNDLE+".plist")}
    return {n:regular(p,STATE_LIMITS[n]) for n,p in paths.items()}
def collect(root,ref,uid):
    need(os.environ.get("PHONE_UDID")==uid,"same active UUID")
    phone=parse(regular(root/OUT/"phone.json",4096));need(phone.get("udid")==uid and phone.get("case")==CASE,"actual recording UUID")
    data=container(uid);r=module(root,ref,UI_DIR+"/replay.py");fixture=pin(root,ref,FIXTURE)
    deadline=time.monotonic()+25;last=None
    while time.monotonic()<deadline:
        try:
            rows=read_state(data);report=r.verify_state(fixture,rows["source-original.txt"],rows["catalog.json"],rows["prefs.plist"])
            time.sleep(.2)
            need(container(uid)==data and read_state(data)==rows,"stable actual state changed")
            break
        except (OSError,RuntimeError,ValueError,TypeError,KeyError,sp.SubprocessError) as exc:last=type(exc).__name__;time.sleep(.2)
    else:raise RuntimeError("actual E01 final state not acquired: "+str(last))
    for n,b in rows.items():write(root/OUT,n,b)
    print("E01_RAW_STATE",canonical(dict(uuid=uid.lower(),report=report,hashes={n:sha(b) for n,b in rows.items()})).decode(),flush=True)

def validate_build(m,b,generated_report,filelists=None,raw_lists=None):
    need(type(b) is dict and set(b)=={"version","case","sourceSHA256","generated","binaries","planSHA256","swiftFileLists","checkoutPath"} and b["version"]=="E01-BUILD-1" and b["case"]==CASE,"compiled build shape")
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
class UniquePlist(dict):
    def __setitem__(self,k,v):
        need(k not in self,"duplicate raw plist field")
        super().__setitem__(k,v)
def collect_verified(root,ref,proof,uid,r,fixture):
    rows={n:regular(proof/n,limit) for n,limit in STATE_LIMITS.items()}
    plistlib.loads(rows["prefs.plist"],dict_type=UniquePlist)
    return dict(uuid=uid,report=r.verify_state(fixture,rows["source-original.txt"],rows["catalog.json"],rows["prefs.plist"]),hashes={n:sha(b) for n,b in rows.items()})
def structural_span(r,log,events,decoded,summary):
    from collections import defaultdict
    stamps=[]
    for line in log.splitlines():
        if line.startswith("E01_GEOMETRY "):
            row=parse(line[len("E01_GEOMETRY "):]);stamps.append((("E01_GEOMETRY",row["stage"]),finite(row["epoch"])))
        else:
            match=re.fullmatch(r"D09 ([a-z0-9-]+) ([0-9]+(?:\.[0-9]+)?)",line)
            if match and ("D09",match[1]) in r.KEYS:stamps.append((("D09",match[1]),finite(float(match[2]))))
    need(tuple(key for key,_ in stamps)==r.SEQ,"exact timeline independent of replay")
    split=3;groups=(stamps[:split],stamps[split:])
    start,finish=finite(summary["startTime"]),finite(summary["finishTime"])
    need(start<=stamps[0][1]<stamps[-1][1]<=finish,"actual testcase time span")
    result={}
    for clip,items in zip(CLIPS,groups):
        phases=[e for e in events if e.get("clip")==clip]
        need([e.get("phase") for e in phases]==["request","ready","released","result","stop","original"],"exact capture events")
        req,ready,released,end,stop,original=phases
        begin=finite(ready["epoch"]);end_epoch=finite(end["runner"]);stop_epoch=finite(stop["epoch"])
        need(all(begin<=t<=end_epoch for _,t in items),"actual UI outside original recording span")
        pts=decoded[clip];duration=pts[-1]-pts[0]
        need(-.01<=pts[0]<=1 and max(0,end_epoch-finite(released["epoch"])-2)<=duration<=stop_epoch-begin+3,"original duration versus actual UI")
        result[clip]=dict(firstMarker=items[0][1],lastMarker=items[-1][1],duration=duration)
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
    source=one("E01_SOURCE_PREPARED ");begin=one("D09 DECODER_PREFLIGHT_BEGIN");compiledec=one("D09 DECODER_PREFLIGHT_OK ");create=one("E01_CREATED ");gb=one("E01_GENERATED_BEFORE ");ga=one("E01_GENERATED_AFTER ");built=one("E01_BUILD_PINS ");boot=one("E01_BOOT ");start=one("D09 export ");finish=one("D09 e01-note-returned ");unchanged=one("E01_BUILD_UNCHANGED ");raw_state=one("E01_RAW_STATE ");clean=one("E01_CLEANUP ");decoded=one("D09 PREFLIGHT_DECODER_EXECUTED ")
    order=[x[0] for x in (source,begin,compiledec,create,gb,ga,built,boot,start,finish,unchanged,raw_state,clean,decoded)]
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
    r=module(root,ref,UI_DIR+"/replay.py");ui=r.evaluate(log)
    fixture=pin(root,ref,FIXTURE);state=collect_verified(root,ref,proof,uid,r,fixture)
    need(parse(raw_state[1])==state,"actual raw independent state and marker")
    summary=obj("summary.json");st=module(root,ref,STRUCTURAL);st.CASE=CASE
    test=st.actual_tests(raw("native-tests.json"),summary,dict(p,name="PhoneLayout"))
    flags=dict(case=CASE,experiment=EXPERIMENT,sourceMap=MAP,actualFiles=True,annotationIndex=1,quoteLength=340,strictCleanup=True,rawStateSHA256=state["hashes"],visualReview="pending")
    if complete:need(obj("checks.json")==flags,"exact checks independent replay")
    else:write(proof,"checks.json",canonical(flags))
    gate.CASES={CASE};gate.CLIPS=CLIPS;gate.MEMBERS=REQUIRED
    originals=gate.verify(proof,case=CASE);need(originals["mode"]=="pre-seal","strict original gate")
    for clip in CLIPS:need(b"Recording started" in raw(clip+".log"),"actual recorder readiness log")
    events=[parse(row) for row in raw("clips.jsonl").splitlines()]
    span=structural_span(r,log,events,gate.decoder_rows(raw("pts.txt")),summary)
    detail=dict(case=CASE,experiment=EXPERIMENT,originals=originals["originals"],spans=span)
    marker="E01 ORIGINAL SAMPLE GATE OK "
    if complete:
        row=one(marker);need(row[0]>decoded[0] and parse(row[1])==detail,"actual original gate marker")
        need(lines.count("E01_IMPORTED_NATIVE_STRUCTURAL_PASS")==1 and lines.index("E01_IMPORTED_NATIVE_STRUCTURAL_PASS")>row[0],"actual terminal structural marker")
    else:
        need(not any(l.startswith(marker) for l in lines),"old original gate marker")
        print(marker+canonical(detail).decode(),flush=True)
        print("E01_IMPORTED_NATIVE_STRUCTURAL_PASS",flush=True)
    return dict(case=CASE,experiment=EXPERIMENT,uuid=uid,sourceSHA256=build["sourceSHA256"],buildSHA256=mapsha(build),
                test=test,annotation=state["report"],geometry=ui,originals=originals["originals"],spans=span,strictCleanup=True,visualReview="pending")
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=("prepare","donor","generated-before","generated-after","build-pins","record","created","boot","cleanup","decoder-compile","decoder-decode","collect","gate"))
    a.add_argument("--ref",required=True);a.add_argument("--uid");a.add_argument("--donor",type=Path);x=a.parse_args()
    root=Path.cwd().resolve();ref=x.ref
    if x.mode=="prepare":print(canonical(prepare(root,ref)).decode())
    elif x.mode=="donor":donor(root,ref,x.donor.resolve())
    elif x.mode.startswith("generated-"):
        g=generated(root,ref);write(root/OUT,x.mode+".json",canonical(g)); print("E01_GENERATED_"+x.mode.split("-")[-1].upper(),canonical(g).decode(),flush=True)
    elif x.mode in ("build-pins","record"):
        if x.mode=="record":record(root,ref,x.donor.resolve())
        else:
            b,_,raw_lists=build_artifacts(root,ref,x.donor.resolve())
            for n,raw in raw_lists.items():write(root/OUT,n,raw)
            write(root/OUT,"build-pins.json",canonical(b));print("E01_BUILD_PINS",mapsha(b),flush=True)
    elif x.mode in ("created","boot","cleanup","collect"):globals()[x.mode](root,ref,x.uid)
    elif x.mode.startswith("decoder-"):decoder(root,ref,x.mode.split("-")[-1])
    elif x.mode=="gate":binding(root,root/OUT,ref,complete=False,live=True)
if __name__=="__main__":main()
