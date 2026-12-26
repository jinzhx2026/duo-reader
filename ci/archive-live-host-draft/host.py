"""Dormant minimal real D10 host: independent read-only device/app evidence,
exact five nonce ACKs, private raw snapshots. No native CLI/receipt/activation.
"""
import datetime as dt,hashlib,json,os,platform,plistlib,re,stat,subprocess,tempfile,time,types,uuid
from pathlib import Path

BUNDLE="com.jin.duoreader"; RUNNER=BUNDLE+".uitests.xctrunner"; DONOR="com.jin.orbitcourier"
TYPE="com.apple.CoreSimulator.SimDeviceType.iPhone-17";RUNTIME="com.apple.CoreSimulator.SimRuntime.iOS-27-3"
CASE="DuoReaderUITests/ArchiveLiveRestoreTests/testArchiveRecoverRealTXT"
STAGES=("imported","baseline","archived","restored","reopened")
SUBSYSTEM="com.jin.archive.probe"
MAX_TOTAL=40<<20
PINS={
"ci/archive-live-native-draft/contract.py":"16c699c697993af9e28291d8185ac53737b38014779ae8f537d16e5dc62f16d9",
"ci/archive-live-native-draft/prepare_ui.py":"365e17da14beb57229fa9cdb301c70872730e11990fed9c444b5200ed6a4426a",
"ci/archive-live-native-draft/ArchiveRoute.swift.in":"4ac5f251fafc360a1a9e8d0af7f73f9e796717b90924554652b728c5a455883f",
"ci/knowledge-two-files-host-draft/host.py":"4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07"}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def uid(x):
    need(type(x) is str and str(uuid.UUID(x)).upper()==x.upper(),"bad UUID")
    return x.upper()
def digest(x):return type(x) is str and re.fullmatch(r"[0-9a-f]{64}",x) is not None
def exact_path(path,root):
    need(path.is_absolute() and path.is_relative_to(root) and path.resolve()==path and root.resolve()==root,"unsafe path")
def read(root,path,limit,empty=False):
    exact_path(path,root)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and (0 if empty else 1)<=a.st_size<=limit,"unsafe evidence")
        raw=f.read(limit+1);b=os.fstat(f.fileno())
    need(len(raw)==a.st_size==b.st_size and (a.st_dev,a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_mtime_ns,b.st_ctime_ns),"changed evidence")
    return raw
def unique(rows):
    out={}
    for k,v in rows:
        need(k not in out,"duplicate JSON key");out[k]=v
    return out
def canonical(value):return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def info(raw):return {"sha256":sha(raw),"size":len(raw)}
def private_dir(path):
    need(path.is_absolute() and path.resolve()==path and path.is_dir() and path.stat().st_mode&0o077==0,"private evidence directory required")
def store(root,path,raw,limit,empty=False):
    exact_path(path,root)
    need(type(raw) is bytes and (0 if empty else 1)<=len(raw)<=limit,"evidence size bound")
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
def source(repo,name):
    raw=read(repo,repo/name,2<<20)
    need(sha(raw)==PINS[name],"reviewed source drift "+name)
    return raw
def module(repo,name):
    m=types.ModuleType("d10_"+Path(name).stem);m.__file__=str(repo/name)
    exec(compile(source(repo,name),m.__file__,"exec"),m.__dict__)
    return m
def contract(repo):
    need(subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD:DuoReader"],text=True).strip()=="8ea0ffc25fa892ca1a5c6b058884e0c1a1123d77","formal tree drift")
    for p in PINS:source(repo,p)
    return module(repo,"ci/archive-live-native-draft/contract.py")

SIM=["xcrun","simctl"]
def command(args,timeout=60):
    return subprocess.check_output(args,text=True,stderr=subprocess.STDOUT,timeout=timeout).strip()
def inventory():
    rows=json.loads(command([*SIM,"list","devices","-j"]),object_pairs_hook=unique)["devices"]
    return [(runtime,r) for runtime,items in rows.items() for r in items]
def own_row(rows,name,udid=None):
    matches=[(runtime,row) for runtime,row in rows if row.get("name")==name or (udid is not None and row.get("udid")==udid)]
    if not matches:return None
    need(len(matches)==1,"ambiguous dedicated D10 simulator")
    runtime,row=matches[0]
    need(runtime==RUNTIME and row.get("name")==name and row.get("deviceTypeIdentifier")==TYPE and
         (udid is None or row.get("udid")==udid),"refuse unrelated simulator")
    uid(row["udid"]);return row
class DeviceLease:
    """Caller-owned, fresh dedicated simulator only; no automatic invocation."""
    def __init__(self):
        self.name="DuoArchive-"+str(uuid.uuid4());self.udid=None;self.issued=False
    def create(self):
        need(own_row(inventory(),self.name) is None,"device name collision")
        self.issued=True
        u=command([*SIM,"create",self.name,TYPE,RUNTIME],90)
        need(uid(u)==u,"noncanonical native UUID");self.udid=u
        need(own_row(inventory(),self.name,u) is not None,"created device not verified")
        return u
    def cleanup(self):
        if not self.issued:return {"cleanupConfirmed":True,"created":False}
        row=own_row(inventory(),self.name,self.udid)
        if row is None:
            need(self.udid is not None,"unknown create outcome; cleanup unconfirmed")
            return {"cleanupConfirmed":True,"created":True,"udid":self.udid}
        self.udid=row["udid"]
        if row["state"]!="Shutdown":command([*SIM,"shutdown",self.udid],90)
        need(own_row(inventory(),self.name,self.udid)["state"]=="Shutdown","shutdown unconfirmed")
        command([*SIM,"delete",self.udid],90)
        need(own_row(inventory(),self.name,self.udid) is None,"delete unconfirmed")
        return {"cleanupConfirmed":True,"created":True,"udid":self.udid}

def native_class(repo):
    # Reuse exact reviewed app/container/process binary identity implementation
    # from knowledge host, without changing its unrelated case constants or
    # rendering an unrelated test as D10.
    generic=module(repo,"ci/knowledge-two-files-host-draft/host.py")
    class ArchiveNative(generic.Native):
        def __init__(self,lease,since,binaries,plugin_sha):
            need(lease.issued and lease.udid is not None and lease.name.startswith("DuoArchive-"),"owned device lease required")
            uid(lease.name.removeprefix("DuoArchive-"));self.udid=uid(lease.udid);self.name=lease.name
            need(set(binaries)=={BUNDLE,RUNNER,DONOR} and all(digest(v) for v in binaries.values()) and digest(plugin_sha),"exact preinstall binary pins required")
            self.binaries=dict(binaries);self.plugin_sha=plugin_sha
            need(platform.system()=="Darwin" and platform.machine()=="arm64","Apple Silicon native Mac required")
            need(command(["xcodebuild","-version"])=="Xcode 27.3\nBuild version 27C47" and
                 command(["xcrun","--sdk","iphonesimulator","--show-sdk-version"])=="27.3","toolchain drift")
            self.since=since
            need(type(since) in (int,float) and time.time()-120<=since<=time.time(),"fresh session epoch required")
            self.root=self.device()
            need(self.command("getenv",self.udid,"SIMULATOR_RUNTIME_VERSION")=="27.3" and
                 self.command("getenv",self.udid,"SIMULATOR_MODEL_IDENTIFIER")=="iPhone18,3","actual device runtime/model")
            self.preflight_done=False
        def preflight(self):
            need(not self.preflight_done,"preflight already completed")
            for bundle in (BUNDLE,DONOR):self.app(bundle,"app");self.app(bundle,"data")
            p=self.app(BUNDLE,"data");root=p/"Library/Application Support/Collection";cat=root/"index.json"
            if cat.exists():
                obj=json.loads(read(p,cat,2<<20),object_pairs_hook=unique)
                need(obj.get("volumes")==[] and obj.get("removed") in (None,[]),"preexisting catalog")
            if root.exists():
                exact_path(root,p)
                need(not any(x.suffix.lower() in (".txt",".epub",".pdf",".docx") for x in root.iterdir()),"preexisting originals")
            prefs=p/"Library/Preferences"/(BUNDLE+".plist")
            if prefs.exists():need(not any(k.startswith("owned.") for k in plistlib.loads(read(p,prefs,4<<20))),"preexisting records")
            donor=self.app(DONOR,"data")
            path=donor/"tmp/OrbitHarbor.txt";exact_path(path,donor)
            need(not path.exists(),"preexisting donor payload")
            need(self.callbacks()==[],"preexisting callback")
            self.preflight_done=True
        def donor(self):
            p=self.app(DONOR,"data")
            return read(p,p/"tmp/OrbitHarbor.txt",1024)
        def snapshot(self,stage):
            p=self.app(BUNDLE,"data");root=p/"Library/Application Support/Collection";exact_path(root,p)
            cat=read(p,root/"index.json",2<<20)
            path=p/"Library/Preferences"/(BUNDLE+".plist")
            prefs=read(p,path,4<<20) if path.exists() else b""
            originals={x.name:read(p,x,8<<20) for x in root.iterdir() if x.suffix.lower() in (".txt",".epub",".pdf",".docx")}
            return dict(catalog=cat,prefs=prefs,originals=originals)
        def callbacks(self):
            paths={str(self.app(b,"app")):b for b in (BUNDLE,DONOR)}
            start=dt.datetime.fromtimestamp(self.since-1).strftime("%Y-%m-%d %H:%M:%S")
            raw=self.command("spawn",self.udid,"log","show","--style","json","--start",start,
                             "--predicate",'subsystem == "'+SUBSYSTEM+'" AND category == "callback"')
            records=json.loads(raw,object_pairs_hook=unique);need(type(records) is list,"native callback log schema")
            out=[]
            for row in records:
                path=row.get("processImagePath");msg=row.get("eventMessage")
                need(type(path) is str and path in paths and type(msg) is str and msg.startswith("D10|"),"wrong actual callback process")
                fields=msg.split("|");need(len(fields)==4,"callback field schema")
                stamp=dt.datetime.fromisoformat(row["timestamp"]).timestamp()
                need(stamp>=self.since,"stale native callback")
                out.append(dict(bundle=paths[path],event=fields[1],file=fields[2],digest=fields[3],time=stamp))
            return out
        def runner(self):
            exe=self.app(RUNNER,"app");root=exe.parent/"PlugIns/DuoReaderUITests.xctest"
            exact_path(root,self.root)
            meta=plistlib.loads(read(root,root/"Info.plist",1<<20))
            need(meta.get("CFBundleIdentifier")==BUNDLE+".uitests","wrong actual XCTest plugin")
            binary=meta["CFBundleExecutable"];need(type(binary) is str and Path(binary).name==binary,"invalid XCTest executable")
            need(sha(read(root,root/binary,256<<20))==self.plugin_sha,"installed exact XCTest plugin drift")
            return self.app(RUNNER,"data")
    return ArchiveNative

def limits(name):
    fixed={"catalog.bin":(2<<20,False),"prefs.bin":(4<<20,True),"donor.bin":(1024,False),
           "request.bin":(1024,False),"ack.bin":(128,False),"state.json":(64<<10,False),"ack.json":(4096,False),"session.json":(64<<10,False)}
    if name in fixed:return fixed[name]
    need(re.fullmatch(r"[0-9a-f]{64}\.txt",name) is not None,"unexpected original name")
    return 1024,False
def name_at(i,stage):return "%02d-"%(i+1)+stage

class Evidence:
    def __init__(self,out,native,repo):
        self.out=out;private_dir(out)
        for other in (native.root,repo):
            need(not out.is_relative_to(other) and not other.is_relative_to(out),"refuse repo/device evidence output")
        self.root=out/"archive-state";self.root.mkdir(mode=0o700,exist_ok=False);private_dir(self.root)
        self.total=0;self.count=0;self.pending=None;self.native=native
        self.put(self.root,"session.json",canonical(dict(case=CASE,udid=native.udid,name=native.name,since=native.since,
            binaries=native.binaries,pluginSHA256=native.plugin_sha,pins=PINS,hostSHA256=sha(Path(__file__).read_bytes()))))
    def put(self,folder,name,raw):
        limit,empty=limits(name);self.total+=len(raw);need(self.total<=MAX_TOTAL,"private evidence total bound")
        store(self.root,folder/name,raw,limit,empty);return info(raw)
    def before_ack(self,stage,request,snapshot,donor,callbacks):
        need(self.pending is None and STAGES[self.count]==stage,"evidence stage order")
        path,raw,nonce,t,mtime=request
        folder=self.root/name_at(self.count,stage);folder.mkdir(mode=0o700)
        rawfiles={"request.bin":raw,"donor.bin":donor,"catalog.bin":snapshot["catalog"],"prefs.bin":snapshot["prefs"],**snapshot["originals"]}
        files={n:self.put(folder,n,v) for n,v in rawfiles.items()}
        meta=canonical(dict(stage=stage,index=self.count+1,udid=self.native.udid,deviceName=self.native.name,
            runnerSession=path.parent.name,since=self.native.since,requestEpoch=t,requestMtime=mtime,
            capturedAt=time.time(),nonce=nonce,callbacks=callbacks,files=files))
        self.put(folder,"state.json",meta);self.pending=(stage,folder,meta,nonce,path)
    def after_ack(self,stage,ack):
        need(self.pending is not None,"no pending evidence")
        old,folder,meta,nonce,path=self.pending
        need(old==stage and ack==path.with_suffix(".ack"),"ACK path drift")
        raw=read(ack.parent,ack,128);need(raw==nonce.encode(),"actual runner ACK mismatch")
        self.put(folder,"ack.bin",raw)
        self.put(folder,"ack.json",canonical(dict(stage=stage,stateSHA256=sha(meta),ack=info(raw),
            ackMtime=ack.stat().st_mtime,observedAt=time.time())))
        self.pending=None;self.count+=1

class Host:
    """Only write authorized runner nonce ACK and private diagnostic evidence."""
    def __init__(self,repo,out,native,test,recorder,deadline):
        self.repo=Path(repo).resolve();self.out=Path(out).resolve();self.native=native
        need(native.preflight_done,"actual preflight required before native test")
        self.contract=contract(self.repo)
        self.test=test;self.recorder=recorder;self.deadline=deadline
        self.folder=None;self.prior={};self.requests={};self.snapshots={};self.acks={}
        self.callbacks=None;self.donor=None
        self.evidence=Evidence(self.out,native,self.repo)
    def guard(self,final=False):
        need((final or self.test.poll() is None) and self.recorder.poll() is None and
             time.monotonic()<self.deadline,"native test/recorder expired")
    def locate(self):
        runner=self.native.runner();docs=runner/"Documents";exact_path(docs,runner)
        dirs=list(docs.glob("archive-live-*"))
        need(len(dirs)<=1,"ambiguous actual runner sessions")
        if not dirs:return None
        f=dirs[0];exact_path(f,runner);need(f.is_dir(),"not runner directory")
        uid(f.name.removeprefix("archive-live-"))
        need(self.folder is None or self.folder==f,"runner session changed")
        self.folder=f;return f
    def inspect(self,stage):
        self.guard()
        folder=self.locate()
        if folder is None:return None
        previous={s+ext for s in self.prior for ext in (".request",".ack")}
        names={p.name for p in folder.iterdir()};current=stage+".request"
        need(previous<=names and names<=previous|{current},"unexpected stale/missing/future request or ACK")
        for s,(raw,nonce) in self.prior.items():
            need(read(folder,folder/(s+".request"),1024)==raw and read(folder,folder/(s+".ack"),128)==nonce.encode(),"prior actual request/ACK changed")
        if current not in names:return None
        p=folder/current;raw=read(folder,p,1024);mtime=p.stat().st_mtime
        obj=json.loads(raw,object_pairs_hook=unique)
        need(set(obj)=={"name","nonce","time","bookID"} and obj["name"]==stage and type(obj["time"]) is str,"bad request identity")
        nonce=obj["nonce"];token=uid(nonce)
        need(token not in {uid(v[1]) for v in self.prior.values()},"duplicate nonce")
        t=self.contract.number(float(obj["time"]));now=time.time()
        need(self.native.since<=t<=now+2 and now-t<=70 and abs(mtime-t)<=5,"stale/future request")
        return p,raw,nonce,t,mtime
    def capture(self,stage,request):
        self.guard()
        donor=self.native.donor();snapshot=self.native.snapshot(stage);callbacks=self.native.callbacks()
        time.sleep(.5)
        need((donor,snapshot,callbacks)==(self.native.donor(),self.native.snapshot(stage),self.native.callbacks()),"actual evidence unstable")
        if self.donor is not None:need(donor==self.donor and callbacks==self.callbacks,"donor/callback changed across checkpoints")
        snapshots=dict(self.snapshots,**{stage:snapshot});requests=dict(self.requests,**{stage:request[1]})
        result=self.contract.verify_prefix(snapshots,requests,callbacks,donor,since=self.native.since)
        need(result["nonces"][stage]==request[2],"contract nonce mismatch")
        self.evidence.before_ack(stage,request,snapshot,donor,callbacks)
        self.guard()
        need(self.inspect(stage)==request,"request changed during evidence storage")
        need((donor,snapshot,callbacks)==(self.native.donor(),self.native.snapshot(stage),self.native.callbacks()),"actual evidence changed before ACK")
        self.guard()
        need(time.time()-request[3]<75,"actual ACK deadline exceeded")
        need(self.contract.verify_prefix(snapshots,requests,callbacks,donor,since=self.native.since)==result,"contract changed before ACK")
        # No ACK before all real evidence is validated and retained.
        path,raw,nonce,t,mtime=request;ack=path.with_suffix(".ack");exact_path(ack,path.parent)
        fd,tmp=tempfile.mkstemp(prefix=".ack-",dir=path.parent)
        try:
            with os.fdopen(fd,"wb") as f:f.write(nonce.encode());f.flush();os.fsync(f.fileno())
            os.link(tmp,ack,follow_symlinks=False)
        finally:os.unlink(tmp)
        actual=read(path.parent,ack,128);need(actual==nonce.encode(),"actual ACK content")
        self.evidence.after_ack(stage,ack)
        self.requests=requests;self.snapshots=snapshots;self.acks[stage]=actual;self.prior[stage]=(raw,nonce)
        self.donor=donor;self.callbacks=callbacks
        self.guard(final=stage==STAGES[-1])
    def run(self,timeout=300):
        for stage in STAGES:
            end=time.monotonic()+timeout
            while time.monotonic()<end:
                try:request=self.inspect(stage)
                except (FileNotFoundError,subprocess.CalledProcessError):
                    if self.folder is not None:raise
                    request=None
                if request is not None:break
                time.sleep(.25)
            else:raise TimeoutError(stage)
            self.capture(stage,request)
        need(self.evidence.pending is None and self.evidence.count==len(STAGES),"incomplete private evidence")
        return self.contract.verify_sequence(self.snapshots,self.requests,self.acks,self.callbacks,self.donor,since=self.native.since)

def replay(repo,out,*,udid,name,binaries,plugin_sha):
    """Exact private state replay only, no native/optical/receipt acceptance."""
    repo=Path(repo).resolve();out=Path(out).resolve();private_dir(out)
    root=out/"archive-state";private_dir(root);c=contract(repo)
    expected={name_at(i,s) for i,s in enumerate(STAGES)}
    need({p.name for p in root.iterdir()}==expected|{"session.json"},"incomplete/extra checkpoint folders")
    taken={};total=0
    def get(folder,n):
        nonlocal total
        limit,empty=limits(n);p=folder/n;exact_path(p,root)
        need(p.stat().st_mode&0o077==0,"nonprivate raw file")
        raw=read(root,p,limit,empty);total+=len(raw);need(total<=MAX_TOTAL,"state evidence bound")
        taken[p]=info(raw);return raw
    session=json.loads(get(root,"session.json"),object_pairs_hook=unique)
    need(set(session)=={"case","udid","name","since","binaries","pluginSHA256","pins","hostSHA256"} and
         session["case"]==CASE and uid(session["udid"])==uid(udid) and session["name"]==name and
         session["binaries"]==binaries and session["pluginSHA256"]==plugin_sha and
         session["pins"]==PINS and session["hostSHA256"]==sha(Path(__file__).read_bytes()),"private state integration/session mismatch")
    since=c.number(session["since"])
    need(set(binaries)=={BUNDLE,DONOR,RUNNER} and all(digest(v) for v in binaries.values()) and digest(plugin_sha),"binary pin identity")
    need(name.startswith("DuoArchive-"),"wrong device name");uid(name.removeprefix("DuoArchive-"))
    snaps={};requests={};acks={};callbacks=None;donor=None;runner_session=None;times={}
    for i,stage in enumerate(STAGES):
        folder=root/name_at(i,stage);private_dir(folder)
        raw=get(folder,"state.json");meta=json.loads(raw,object_pairs_hook=unique)
        need(set(meta)=={"stage","index","udid","deviceName","runnerSession","since","requestEpoch","requestMtime","capturedAt","nonce","callbacks","files"} and
             meta["stage"]==stage and type(meta["index"]) is int and meta["index"]==i+1 and uid(meta["udid"])==uid(udid) and
             meta["deviceName"]==name and c.number(meta["since"])==since,"checkpoint identity mismatch")
        sid=meta["runnerSession"];need(type(sid) is str and sid.startswith("archive-live-"),"runner folder identity")
        uid(sid.removeprefix("archive-live-"))
        if runner_session is None:runner_session=sid
        need(sid==runner_session,"runner session drift")
        files=meta["files"];need(type(files) is dict and {"request.bin","catalog.bin","prefs.bin","donor.bin"}<=set(files) and len(files)==5,"snapshot inventory")
        need({p.name for p in folder.iterdir()}==set(files)|{"state.json","ack.bin","ack.json"},"unexpected raw evidence")
        blobs={}
        for n,descriptor in files.items():
            need(Path(n).name==n,"invalid snapshot filename")
            blobs[n]=get(folder,n);need(info(blobs[n])==descriptor,"snapshot changed")
        ack=get(folder,"ack.bin");a=json.loads(get(folder,"ack.json"),object_pairs_hook=unique)
        need(set(a)=={"stage","stateSHA256","ack","ackMtime","observedAt"} and a["stage"]==stage and
             a["stateSHA256"]==sha(raw) and a["ack"]==info(ack) and ack==meta["nonce"].encode(),"ACK-bound state identity")
        t=c.number(meta["requestEpoch"]);mt=c.number(meta["requestMtime"]);capture=c.number(meta["capturedAt"])
        observed=c.number(a["observedAt"]);amt=c.number(a["ackMtime"])
        need(since<=t<=capture<=observed and observed-t<=75 and abs(mt-t)<=5 and capture-2<=amt<=observed,"checkpoint evidence timing")
        q=json.loads(blobs["request.bin"],object_pairs_hook=unique)
        need(c.number(float(q["time"]))==t and q["nonce"]==meta["nonce"],"request evidence identity")
        if callbacks is None:callbacks=meta["callbacks"];donor=blobs["donor.bin"]
        need(callbacks==meta["callbacks"] and donor==blobs["donor.bin"],"callback/donor drift")
        snaps[stage]=dict(catalog=blobs["catalog.bin"],prefs=blobs["prefs.bin"],originals={n:v for n,v in blobs.items() if n.endswith(".txt")})
        requests[stage]=blobs["request.bin"];acks[stage]=ack;times[stage]=(t,capture,observed)
    result=c.verify_sequence(snaps,requests,acks,callbacks,donor,since=since)
    need({p.name for p in root.iterdir()}==expected|{"session.json"},"checkpoint inventory changed")
    for i,stage in enumerate(STAGES):
        folder=root/name_at(i,stage);private_dir(folder)
        need({p.name for p in folder.iterdir()}=={p.name for p in taken if p.parent==folder},"checkpoint inventory changed")
    for path,descriptor in taken.items():
        limit,empty=limits(path.name)
        need(path.stat().st_mode&0o077==0 and info(read(root,path,limit,empty))==descriptor,"evidence changed during replay")
    return dict(result,stateReplay="exact-read-only-state-contract",checkpointEpochs=times,bytes=total)
