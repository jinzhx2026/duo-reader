"""Dormant native lifecycle source; no CLI, no invocation in offline tests.
Never publishes output. A completed diagnostic is NOT a native receipt.
"""
import contextlib,datetime,hashlib,json,os,platform,re,signal,subprocess as sp,time,uuid
from pathlib import Path
import prepare_build as prep

SIM=["xcrun","simctl"]
RUNTIME="com.apple.CoreSimulator.SimRuntime.iOS-27-3"
TYPE="com.apple.CoreSimulator.SimDeviceType.iPhone-17"

def cmd(args,timeout=60,cwd=None):
    return sp.check_output(args,text=True,timeout=timeout,cwd=cwd,stderr=sp.STDOUT).strip()
def device_rows():
    obj=json.loads(cmd([*SIM,"list","devices","-j"]))
    return [(runtime,r) for runtime,rows in obj["devices"].items() for r in rows]
def panel(mapping):
    split=re.split(r"(?m)^[ \t]*\((\d+)\) +([^\n:]+):[ \t]*$",mapping)
    found=[(n,name.strip(),body) for n,name,body in zip(split[1::3],split[2::3],split[3::3])
           if re.search(r"(?m)^\s*Screen Type:\s*Integrated\s*$",body)]
    prep.need(len(found)==1,"one integrated phone display required")
    n,name,body=found[0]; size=re.search(r"Pixel Size:\s*\{(\d+),\s*(\d+)\}",body)
    prep.need(re.fullmatch(r"LCD(?:-\d+)?",name) and re.search(r"(?m)^\s*Screen ID:\s*"+n+r"\s*$",body)
              and size and 0<int(size[1])<int(size[2]),"invalid native display")
    return n,(int(size[1]),int(size[2]))
def write_json(path,value):
    with path.open("x") as stream:json.dump(value,stream,sort_keys=True)
def event(out,name,**kw):
    row=dict(event=name,epoch=time.time(),**kw)
    with (out/"events.jsonl").open("a") as stream:stream.write(json.dumps(row,sort_keys=True)+"\n")
def own_row(rows,name,udid=None):
    matches=[(runtime,r) for runtime,r in rows if r.get("name")==name or (udid and r.get("udid")==udid)]
    if not matches:return None
    prep.need(len(matches)==1,"ambiguous dedicated simulator")
    runtime,row=matches[0]
    prep.need(runtime==RUNTIME and row["name"]==name and row["deviceTypeIdentifier"]==TYPE and
              (udid is None or row["udid"]==udid),"refuse unrelated simulator")
    prep.need(str(uuid.UUID(row["udid"])).upper()==row["udid"],"malformed native UDID")
    return row
class Device:
    def __init__(self):
        self.name="DuoKnowledge-"+str(uuid.uuid4()); self.udid=None; self.issued=False
    def create(self):
        prep.need(own_row(device_rows(),self.name) is None,"fresh simulator name collision")
        self.issued=True
        u=cmd([*SIM,"create",self.name,TYPE,RUNTIME],90)
        prep.need(str(uuid.UUID(u)).upper()==u,"invalid simulator UUID")
        self.udid=u
        prep.need(own_row(device_rows(),self.name,u) is not None,"created simulator not verified")
        return u
    def boot(self):
        prep.need(own_row(device_rows(),self.name,self.udid)["state"]=="Shutdown","new simulator not shut down")
        cmd([*SIM,"boot",self.udid],90)
        cmd([*SIM,"bootstatus",self.udid,"-b"],240)
        row=own_row(device_rows(),self.name,self.udid)
        prep.need(row and row["state"]=="Booted" and row.get("isAvailable") is True,"boot not confirmed")
        prep.need(cmd([*SIM,"getenv",self.udid,"SIMULATOR_RUNTIME_VERSION"])=="27.3" and
                  cmd([*SIM,"getenv",self.udid,"SIMULATOR_MODEL_IDENTIFIER"])=="iPhone18,3","runtime/model mismatch")
    def cleanup(self):
        if not self.issued:return {"cleanupConfirmed":True,"created":False}
        # Recover a create-time timeout only by the prechecked unique name and exact model/runtime.
        row=own_row(device_rows(),self.name,self.udid)
        if row is None:
            prep.need(self.udid is not None,"create outcome unknown; cleanup cannot be confirmed")
            return {"cleanupConfirmed":True,"created":True,"udid":self.udid}
        self.udid=row["udid"]
        if row["state"]!="Shutdown":cmd([*SIM,"shutdown",self.udid],90)
        prep.need(own_row(device_rows(),self.name,self.udid)["state"]=="Shutdown","shutdown unconfirmed")
        cmd([*SIM,"delete",self.udid],90)
        prep.need(own_row(device_rows(),self.name,self.udid) is None,"delete unconfirmed")
        return {"cleanupConfirmed":True,"created":True,"udid":self.udid}
def stop_process(proc,interrupt=False):
    if proc.poll() is None:
        # Process group belongs only to this controller's start_new_session child.
        try:os.killpg(proc.pid,signal.SIGINT if interrupt else signal.SIGTERM)
        except ProcessLookupError:pass
        try:proc.wait(timeout=40 if interrupt else 15)
        except sp.TimeoutExpired:
            os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=15)
    return proc.returncode
def movie_digest(path):
    prep.need(path.is_file() and path.resolve()==path and 0<path.stat().st_size<=4<<30,"missing/unsafe original movie")
    a=path.stat(); digest=hashlib.sha256(); count=0
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1<<20),b""):digest.update(chunk);count+=len(chunk)
    b=path.stat();prep.need(count==a.st_size==b.st_size and a.st_mtime_ns==b.st_mtime_ns and a.st_ino==b.st_ino,"movie changed")
    return dict(sha256=digest.hexdigest(),size=count)
def checked_native_class(host,plugin_sha):
    class CheckedNative(host.Native):
        def runner(self):
            runner_exe=self.app(host.RUNNER,"app")
            plugin=runner_exe.parent/"PlugIns/DuoReaderUITests.xctest"
            executable=prep.bundle_executable(plugin,host.BUNDLE+".uitests",self.root)
            prep.need(prep.sha(executable.read_bytes())==plugin_sha,"installed XCTest plugin drift")
            return self.app(host.RUNNER,"data")
    return CheckedNative
def guarded_class(host):
    class GuardedHost(host.Host):
        def __init__(self,native,state,test,recorder,out,deadline):
            super().__init__(native,state);self.test=test;self.recorder=recorder;self.out=out;self.deadline=deadline
        def guard(self):
            prep.need(self.test.poll() is None and self.recorder.poll() is None and time.monotonic()<self.deadline,"native test/recording exited or total deadline")
        def inspect(self,stage):
            self.guard();return super().inspect(stage)
        def acknowledge(self,stage,request,snapshot,plan,record):
            self.guard()
            # Hold original recording across the full request and ACK.
            event(self.out,"checkpoint",stage=stage,requestEpoch=request[3])
            self.guard()
            super().acknowledge(stage,request,snapshot,plan,record)
            if stage==host.STAGES[-1]:
                prep.need(self.recorder.poll() is None and time.monotonic()<self.deadline,"recording exited after final ACK")
            else:self.guard()
            event(self.out,"ack",stage=stage)
    return GuardedHost
def test_command(plan,udid,out):
    return ["xcodebuild","test-without-building","-xctestrun",str(plan),"-destination","platform=iOS Simulator,id="+udid,
            "-parallel-testing-enabled","NO","-resultBundlePath",str(out/"Phone.xcresult"),"-only-testing:"+prep.CASE]
def summary_ok(obj):
    return (obj.get("result")=="Passed" and type(obj.get("totalTestCount")) is int and obj["totalTestCount"]==1
            and type(obj.get("passedTests")) is int and obj["passedTests"]==1 and type(obj.get("failedTests")) is int
            and obj["failedTests"]==0 and type(obj.get("skippedTests",0)) is int and obj.get("skippedTests",0)==0)
def diagnostic(repo,build,out):
    """Explicit future activation only: no executable CLI or workflow here.
    Caller must use a private isolated Mac and authorize native run.
    """
    repo=Path(repo).resolve();build=Path(build).resolve();out=Path(out).resolve()
    prep.need(os.uname().sysname=="Darwin" and platform.machine()=="arm64","native Apple Silicon Mac required")
    prep.need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out)
              and not out.is_relative_to(build) and not build.is_relative_to(out),"fresh private disjoint output required")
    prep.need(cmd(["xcodebuild","-version"])=="Xcode 27.3\nBuild version 27C47" and
              cmd(["xcrun","--sdk","iphonesimulator","--show-sdk-version"])=="27.3","toolchain drift")
    manifest=prep.prepare(repo,build)
    out.mkdir(mode=0o700)
    write_json(out/"source-manifest.json",manifest)
    host=prep.module(repo,"ci/knowledge-two-files-host-draft/host.py")
    device=Device(); test=recorder=None
    try:
        udid=device.create();event(out,"device-created",udid=udid,name=device.name)
        # Xcodegen and all Xcode build output remain in the isolated build directory.
        with (out/"build.log").open("x") as log:
            for cwd,args in prep.build_commands(build,udid):
                sp.run(args,cwd=cwd,stdout=log,stderr=sp.STDOUT,check=True,timeout=720)
        prep.check_manifest(build,manifest)
        paths,exes,plan,pins=prep.artifacts(build)
        plugin,test_id=prep.test_identity(paths,plan,build)
        for exe in (*exes.values(),plugin):prep.need(cmd(["xcrun","lipo","-archs",str(exe)])=="arm64","binary architecture mismatch")
        write_json(out/"binary-pins.json",dict(apps=pins,**test_id))
        device.boot()
        inventory=cmd([*SIM,"listapps",udid])
        prep.need(all(bundle not in inventory for bundle in pins),"fresh device already contains diagnostic apps")
        # Preinstall only donors and product. Xcode owns installation of exact runner.
        for b in (*prep.DONORS,prep.BUNDLE):cmd([*SIM,"install",udid,str(paths[b])],120)
        since=time.time()
        native=checked_native_class(host,test_id["xctestPluginSHA256"])(udid,device.name,since,pins,"arm64")
        native.preflight()
        mapping=cmd([*SIM,"io",udid,"enumerate"]);display,pixels=panel(mapping)
        write_json(out/"phone.json",dict(udid=udid,name=device.name,ios="27.3",model="iPhone18,3",kind=TYPE,display=display,pixels=pixels,case=prep.CASE))
        (out/"displays.txt").write_text(mapping)
        movie=out/"01-knowledge.mp4"
        with (out/"record.log").open("x") as log:
            recorder=sp.Popen([*SIM,"io",udid,"recordVideo","--display="+display,"--codec=hevc",str(movie)],stdout=log,stderr=sp.STDOUT,start_new_session=True,env=dict(os.environ,NSUnbufferedIO="YES"))
        event(out,"record-request",codec="hevc",display=display)
        end=time.monotonic()+35
        while "Recording started" not in (out/"record.log").read_text(errors="replace"):
            prep.need(recorder.poll() is None and time.monotonic()<end,"original recorder not ready")
            time.sleep(.1)
        event(out,"record-ready")
        time.sleep(.8)
        prep.need(prep.test_identity(paths,plan,build)[1]==test_id,"test plan/plugin changed before launch")
        with (out/"xctest.log").open("x") as log:
            test=sp.Popen(test_command(plan,udid,out),cwd=build,stdout=log,stderr=sp.STDOUT,start_new_session=True)
        event(out,"test-start")
        guarded=guarded_class(host)(native,host.State(repo),test,recorder,out,time.monotonic()+1800)
        result=guarded.run(timeout=300)
        prep.need(guarded.state.step==13 and recorder.poll() is None,"checkpoint or recorder incomplete")
        prep.need(test.wait(timeout=150)==0,"XCTest process failed")
        prep.need(recorder.poll() is None,"recorder ended prematurely")
        time.sleep(.8)
        prep.need(panel(cmd([*SIM,"io",udid,"enumerate"]))==(display,pixels),"display identity drift")
        alive=recorder.poll() is None
        prep.need(stop_process(recorder,True)==0 and alive,"original recorder did not stop cleanly")
        recorder=None
        event(out,"record-stop",**movie_digest(movie))
        summary=json.loads(cmd(["xcrun","xcresulttool","get","test-results","summary","--path",str(out/"Phone.xcresult")],60))
        write_json(out/"summary.json",summary);prep.need(summary_ok(summary),"not one successful native case")
        # No receipt, no acceptance flag. Raw still requires sample/visual gate.
        event(out,"diagnostic-complete",state=result,acceptance="unverified-original-sample-and-visual-gates")
    finally:
        try:
            try:
                if test is not None and test.poll() is None:stop_process(test)
            finally:
                if recorder is not None and recorder.poll() is None:stop_process(recorder,True)
        finally:
            try:cleanup=device.cleanup()
            except BaseException as exc:
                write_json(out/"cleanup.json",{"cleanupConfirmed":False,"error":type(exc).__name__,"udid":device.udid,"name":device.name})
                raise
            else:write_json(out/"cleanup.json",cleanup)
