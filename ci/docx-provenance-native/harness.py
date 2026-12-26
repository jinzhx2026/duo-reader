"""Isolated native DOCX Files/search provenance diagnostic. Never accepts a user library."""
import base64, hashlib, io, json, os, pathlib, plistlib, shutil, stat, subprocess as sp, sys, tempfile, time, uuid, zipfile
from pathlib import Path
DRAFT=Path("ci/docx-provenance-draft/provenance.patch")
FIXTURE=Path("ci/docx-sdk273/Harbor.b64")
ORIGINAL="8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2"
ALTERED="3c42f2bf40bb2ac9a4ebe61dde2357047538c8f7e728287d505e81b6a3bbfb6f"
PATCH="9d251c8ac7ae28e4ae95743e9431ddee8648162533ab45bcda7cc03420aa852c"
BUNDLE="com.jin.duoreader"
RUNNER=BUNDLE+".uitests.xctrunner"
CASE="DuoReaderUITests/DOCXProvenanceTests/testRealFilesSearchTamperRestore"
RUNTIME="com.apple.CoreSimulator.SimRuntime.iOS-27-3"
DEVICE_TYPE="com.apple.CoreSimulator.SimDeviceType.iPhone-17"
SIM=["xcrun","simctl"]
STAGES=("baseline","positive","tamper","rejected","restore","restored")
def need(ok, why):
    if not ok: raise RuntimeError(why)
def sha(x): return hashlib.sha256(x).hexdigest()
def safe(p, n):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        a=os.fstat(f.fileno())
        need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=n,"unsafe evidence")
        x=f.read(n+1); b=os.fstat(f.fileno())
        need(len(x)==a.st_size==b.st_size and (a.st_mtime_ns,a.st_ctime_ns)==(b.st_mtime_ns,b.st_ctime_ns),"evidence changed")
        return x
def fixture():
    b=base64.b64decode(b"".join(safe(FIXTURE,1000000).splitlines()),validate=True)
    x=bytearray(b); x[x.index(b"PK\x01\x02")+12]^=1; x=bytes(x)
    need(len(b)==len(x)==34090 and sha(b)==ORIGINAL and sha(x)==ALTERED,"fixture drift")
    with zipfile.ZipFile(io.BytesIO(b)) as z,zipfile.ZipFile(io.BytesIO(x)) as q:
        need(z.testzip() is None and q.testzip() is None,"invalid test ZIP")
        for n in ("word/document.xml","word/footnotes.xml"):
            need(z.read(n)==q.read(n),"source XML changed")
    return b,x
def confined(path, root):
    # Neither symlink nor escaping ancestor; compare resolved absolute names.
    need(path.is_absolute() and root.is_absolute() and path.is_relative_to(root)
        and path.resolve()==path and root.resolve()==root,"path escaped or symbolic")
def catalog(data):
    root=data/"Library/Application Support/Collection"
    confined(root,data)
    cat=json.loads(safe(root/"index.json",2<<20))
    need(isinstance(cat.get("volumes"),list) and len(cat["volumes"])==1 and cat.get("removed") in (None,[]),"not an isolated one-book catalog")
    row=cat["volumes"][0]
    need(all(row.get(k)==v for k,v in {"id":ORIGINAL,"file":ORIGINAL+".docx","title":"Harbor","source":None}.items()),"wrong catalog row")
    need(safe(data/"tmp/provenance-selected",32)==b"single-match","missing actual picker callback")
    return root/(ORIGINAL+".docx")
def record(data):
    p=data/"Library/Preferences"/(BUNDLE+".plist")
    confined(p,data)
    prefs=plistlib.loads(safe(p,4<<20)); key="owned."+ORIGINAL
    raw=prefs[key]; anchor=prefs[key+".paragraph"]; rec=json.loads(raw)
    need(type(anchor) is int and 0<=anchor<11 and rec.get("paragraphCount")==11
         and rec.get("page")==anchor and isinstance(rec.get("visited"),list) and rec["visited"],"no actual persisted real reader state")
    return raw,anchor
def replace(path,root,expected,value):
    confined(path,root)
    need(safe(path,len(expected))==expected,"refusing to replace unexpected original")
    fd,name=tempfile.mkstemp(prefix=".provenance-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(value); f.flush(); os.fsync(f.fileno())
        need(safe(path,len(expected))==expected and path.resolve()==path,"original moved")
        os.replace(name,path)
        need(safe(path,len(value))==value,"replacement mismatch")
    finally:
        if os.path.exists(name): os.unlink(name)
def sh(*cmd,timeout=120):
    return sp.check_output(cmd,text=True,timeout=timeout).strip()
def prepare():
    b,_=fixture(); need(sha(safe(DRAFT,1<<20))==PATCH,"patch drift")
    top=Path(sh("git","rev-parse","--show-toplevel")).resolve()
    need(Path.cwd()==top and os.environ.get("DOCX_PROVENANCE_DISPOSABLE_ROOT")==str(top)
         and any(top.is_relative_to(Path(t).resolve()) and top!=Path(t).resolve()
                 for t in (tempfile.gettempdir(),os.environ.get("RUNNER_TEMP",tempfile.gettempdir()))),
         "must explicitly identify a disposable checkout under the temporary root")
    need(not sh("git","status","--porcelain"),"must use clean disposable checkout")
    sp.run(["git","apply","--check","--whitespace=error",str(DRAFT)],check=True)
    sp.run(["git","apply","--whitespace=error",str(DRAFT)],check=True)
    original=Path("ci/docx-d09/DOCXRootTests.swift").read_text()
    need(sha(original.encode())=="f938effa40a17d603edebe943e67b91206dc1b62baaa42f47fe047063ae6063d","D09 UI base drift")
    # Preserve real donor/Files picker and real reader assertions. Substitute just
    # test name, handshake, and tail. Remove recording handshake; no seed args.
    original=original.replace("final class DOCXRootTests: XCTestCase", "final class DOCXProvenanceTests: XCTestCase")
    original=original.replace("func testExportDOCXAndReopen() throws", "func testRealFilesSearchTamperRestore() throws")
    original=original.replace('"phone-layout-"', '"docx-provenance-"')
    start=original.index("        func signal(_ clip:")
    end=original.index("        XCUIDevice.shared.orientation",start)
    signal='''        func signal(_ stage: String) throws {
            let file = dir.appendingPathComponent(stage + ".request")
            try Data(stage.utf8).write(to: file, options: .atomic)
            let limit = ProcessInfo.processInfo.systemUptime + 100
            while !FileManager.default.fileExists(atPath: file.appendingPathExtension("ack").path) {
                if ProcessInfo.processInfo.systemUptime > limit { throw NSError(domain: "DOCXProvenanceController", code: 1) }
                RunLoop.current.run(until: Date().addingTimeInterval(0.1))
            }
            XCTAssertEqual(try String(contentsOf: file.appendingPathExtension("ack"), encoding: .utf8), stage)
            mark("provenance-" + stage)
        }
'''
    original=original[:start]+signal+original[end:]
    for line in ('        try signal("01-export", "start")\n','        try signal("01-export", "end")\n','        try signal("02-import", "start")\n'):
        need(original.count(line)==1,"handshake drift"); original=original.replace(line,"")
    tail=original.index('        mark("docx-all-11")')
    original=original[:tail]+Path(__file__).with_name("UITail.swift").read_text()
    target=Path("DuoReaderUITests/DOCXProvenanceTests.swift")
    with target.open("x") as f: f.write(original)
    donor=Path("ci/d09/Donor")
    for n in ("Courier.swift","project.yml"):
        shutil.copyfile(Path("ci/docx-d09")/n,donor/n)
    with (donor/"Harbor.docx").open("xb") as f:f.write(b)
    p=Path("DuoReader/LibraryView.swift"); src=p.read_text(); stmt="                collection.receive(urls)"
    need(src.count(stmt)==1,"actual picker callback drift")
    # Passive flag records only exact actual callback; never imports, opens or changes source.
    p.write_text(src.replace(stmt,stmt+'''
                let exact = urls.count == 1 && urls[0].isFileURL && urls[0].lastPathComponent == "Harbor.docx"
                try? Data((exact ? "single-match" : "other").utf8).write(to: FileManager.default.temporaryDirectory.appendingPathComponent("provenance-selected"), options: .atomic)
'''))
def fresh_device():
    need(sh("xcodebuild","-version")=="Xcode 27.3\nBuild version 27C47","toolchain drift")
    name="DuoDOCXProvenance-"+str(uuid.uuid4())
    udid=sh(*SIM,"create",name,DEVICE_TYPE,RUNTIME)
    need(str(uuid.UUID(udid)).upper()==udid.upper(),"invalid created UDID")
    return udid,name
def validate_device(udid,name):
    need(name.startswith("DuoDOCXProvenance-") and str(uuid.UUID(name.removeprefix("DuoDOCXProvenance-")))==name.removeprefix("DuoDOCXProvenance-"),"not dedicated simulator name")
    devices=json.loads(sh(*SIM,"list","devices","-j"))["devices"]
    d=[d for d in devices.get(RUNTIME,[]) if d["udid"]==udid]
    need(len(d)==1 and d[0]["name"]==name and d[0]["deviceTypeIdentifier"]==DEVICE_TYPE and d[0]["state"]=="Booted","wrong simulator")
    root=Path(d[0]["dataPath"])
    need(root.parts[-2:]==(udid,"data") and root.resolve()==root,"unsafe device data root")
    return root
def app_data(udid,root,bundle):
    p=Path(sh(*SIM,"get_app_container",udid,bundle,"data"))
    confined(p,root)
    need(p.parent==root/"Containers/Data/Application","wrong app group")
    metadata=plistlib.loads(safe(p/".com.apple.mobile_container_manager.metadata.plist",1<<20))
    need(metadata.get("MCMMetadataIdentifier")==bundle,"app container identity mismatch")
    return p
def wait_request(proc,udid,root,stage,since,folder):
    until=time.monotonic()+400
    while time.monotonic()<until:
        need(proc.poll() is None,"XCTest exited before "+stage)
        try: runner=app_data(udid,root,RUNNER)
        except (sp.CalledProcessError,FileNotFoundError): time.sleep(.3);continue
        options=list((runner/"Documents").glob("docx-provenance-*/"+stage+".request"))
        if options:
            need(len(options)==1,"ambiguous request")
            p=options[0];confined(p,runner)
            need(p.stat().st_mtime>=since-1 and safe(p,64)==stage.encode(),"stale/malformed request")
            need(folder is None or p.parent==folder,"runner session changed")
            return p
        time.sleep(.25)
    raise RuntimeError("timeout: "+stage)
def stable_record(data):
    end=time.monotonic()+20; previous=None
    while time.monotonic()<end:
        try:
            current=record(data)
            if previous==current:return current
            previous=current
        except (OSError,KeyError,ValueError,RuntimeError):
            previous=None
        time.sleep(1)
    raise RuntimeError("record not settled")
def perform(udid,name,bundle,out):
    root=validate_device(udid,name)
    need(BUNDLE not in sh(*SIM,"listapps",udid) and RUNNER not in sh(*SIM,"listapps",udid),"reader or runner already installed")
    original,changed=fixture()
    cmd=["xcodebuild","test-without-building","-xctestrun",bundle,"-destination","platform=iOS Simulator,id="+udid,
         "-parallel-testing-enabled","NO","-resultBundlePath",str(out/"Phone.xcresult"),"-only-testing:"+CASE]
    since=time.time(); proc=sp.Popen(cmd)
    data=source=baseline=folder=None; mutated=False
    try:
        for stage in STAGES:
            req=wait_request(proc,udid,root,stage,since,folder);folder=req.parent
            if data is None:
                data=app_data(udid,root,BUNDLE);source=catalog(data)
            need(app_data(udid,root,BUNDLE)==data and catalog(data)==source,"source identity drift")
            need(safe(source,len(original))==(changed if mutated else original),"unexpected source bytes")
            current=stable_record(data)
            if baseline is None: baseline=current
            need(current==baseline,"read-only operation changed persisted progress")
            if stage=="tamper":
                replace(source,data,original,changed);mutated=True
            if stage=="restore":
                replace(source,data,changed,original);mutated=False
            report={"stage":stage,"digest":sha(safe(source,len(original))),"length":len(original),
                    "record_sha":sha(current[0]),"paragraph":current[1],"same_progress":True}
            print("PROVENANCE",json.dumps(report,sort_keys=True),flush=True)
            with (out/"stages.jsonl").open("a") as f:f.write(json.dumps(report)+"\n")
            with req.with_suffix(".request.ack").open("xb") as f:f.write(stage.encode())
        need(proc.wait(timeout=180)==0,"XCTest failed")
        need(stable_record(data)==baseline and safe(source,len(original))==original,"final state mismatch")
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=15)
            except sp.TimeoutExpired:proc.kill();proc.wait(timeout=15)
        if mutated:
            # Fail closed: restore only exact known changed disposable original.
            need(app_data(udid,root,BUNDLE)==data and catalog(data)==source,"restore identity drift")
            replace(source,data,changed,original)
if __name__=="__main__":
    if sys.argv[1:]==["prepare"]:prepare()
    elif sys.argv[1:]==["create"]: print(*fresh_device())
    elif len(sys.argv)==6 and sys.argv[1]=="perform":perform(sys.argv[2],sys.argv[3],sys.argv[4],Path(sys.argv[5]))
    else:raise SystemExit("prepare | create | perform UDID NAME XCTESTRUN OUT")
