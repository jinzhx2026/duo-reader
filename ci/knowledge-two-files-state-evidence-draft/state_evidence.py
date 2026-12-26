"""Private read-only checkpoint evidence writer and exact state replay.
Never seeds product, creates receipt, or proves optical correctness.
"""
import hashlib,json,math,os,stat,time,types,uuid
from pathlib import Path

HOST_PATH="ci/knowledge-two-files-host-draft/host.py"
HOST_SHA="4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07"
STAGES=("txt-export-confirmed","epub-export-confirmed","txt-import-returned","epub-import-returned",
        "txt-target-dwell","epub-target-dwell","before_atlas","epub_focus","child_focus","restored_focus",
        "epub_reader","txt_focus","txt_reader")
MAX_TOTAL=96<<20
MAX_META=64<<10
INTEGRATION={"schema":"K2-STATE-1","hostInputSHA256":HOST_SHA,"hostDiagnosticSHA256":"74a907cd8d17e91b30eda409de4520012e504a9a0b9afe51e787d9a00a409f29",
             "lifecycleInputSHA256":"ad9d7eb9df479987d7584d57fe740894fa56b46bf37ddd59b23b805423da8722","lifecycleDiagnosticSHA256":"4f2ed8012e086a893e6e4d889f816eb5c17dcbc33a6db7754d42612ca298fc71"}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def number(x):
    need(type(x) in (int,float) and math.isfinite(x),"bad timing")
    return float(x)
def uid(x):
    need(type(x) is str and str(uuid.UUID(x)).upper()==x.upper(),"bad UUID")
    return x.upper()
def unique(rows):
    out={}
    for k,v in rows:
        need(k not in out,"duplicate JSON key");out[k]=v
    return out
def canonical(obj):return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def info(raw):return dict(size=len(raw),sha256=sha(raw))
def private_dir(path):
    need(path.is_absolute() and path.resolve()==path and path.is_dir(),"unsafe evidence directory")
    a=path.stat();need(stat.S_ISDIR(a.st_mode) and a.st_mode&0o077==0,"evidence directory must be private")
def confined(path,root):
    need(path.is_absolute() and path.is_relative_to(root) and path.resolve()==path and root.resolve()==root,"unsafe evidence path")
def read(root,path,limit,empty=False):
    confined(path,root)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as stream:
        a=os.fstat(stream.fileno())
        need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and (0 if empty else 1)<=a.st_size<=limit,"unsafe/oversized evidence")
        raw=stream.read(limit+1);b=os.fstat(stream.fileno())
    need(len(raw)==a.st_size==b.st_size and (a.st_dev,a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_mtime_ns,b.st_ctime_ns),"evidence changed")
    return raw
def write(root,path,raw,limit,empty=False):
    confined(path,root)
    need(type(raw) is bytes and (0 if empty else 1)<=len(raw)<=limit,"oversized evidence")
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
def limits(name):
    if name=="catalog.bin":return 2<<20,False
    if name=="prefs.bin":return 4<<20,True
    if name=="request.bin":return 1024,False
    if name=="ack.bin":return 128,False
    if name in ("state.json","ack.json","integration.json"):return MAX_META,False
    stem=Path(name).stem;ext=Path(name).suffix
    need(len(stem)==64 and all(c in "0123456789abcdef" for c in stem) and ext in (".txt",".epub"),"unexpected original name")
    return 8<<20,False
def load_host(repo):
    raw=read(repo,repo/HOST_PATH,1<<20)
    need(sha(raw)==HOST_SHA,"exact host source drift")
    m=types.ModuleType("k2_original_host");m.__file__=str(repo/HOST_PATH)
    exec(compile(raw,m.__file__,"exec"),m.__dict__)
    return m
def integration_identity():
    # Bind the actual reviewed Python writer and composer source versions
    # across capture/replay without writing either source.
    root=Path(__file__).resolve().parent
    return dict(INTEGRATION,writerSHA256=sha(read(root,root/"state_evidence.py",1<<20)),
                composerSHA256=sha(read(root,root/"compose.py",1<<20)))
def stage_folder(root,i,stage):return root/("%02d-"%(i+1)+stage)

class EvidenceSink:
    def __init__(self,out,native,state):
        self.out=Path(out).resolve();private_dir(self.out)
        for other in (native.root,state.repo):
            other=Path(other).resolve()
            need(not self.out.is_relative_to(other) and not other.is_relative_to(self.out),"refuse product/device data output")
        self.root=self.out/"state-evidence"; self.root.mkdir(mode=0o700,exist_ok=False)
        private_dir(self.root)
        self.udid=uid(native.udid);self.name=native.name
        need(self.name.startswith("DuoKnowledge-"),"wrong device identity");uid(self.name.removeprefix("DuoKnowledge-"))
        self.since=number(native.since);self.step=0;self.pending=None;self.total=0
        self.store(self.root,"integration.json",canonical(integration_identity()))
    def store(self,folder,name,raw):
        self.total+=len(raw);need(self.total<=MAX_TOTAL,"checkpoint evidence total bound")
        limit,empty=limits(name);write(self.root,folder/name,raw,limit,empty)
        return info(raw)
    def before_ack(self,stage,request,snapshot,callbacks):
        need(self.pending is None and self.step<len(STAGES) and STAGES[self.step]==stage,"evidence order")
        request_path,raw,nonce,requested=request
        session=request_path.parent.name;need(session.startswith("knowledge-two-files-"),"wrong runner session")
        uid(session.removeprefix("knowledge-two-files-"));uid(nonce)
        need(request_path.name==stage+".request","wrong request file")
        # The live host has just validated exactly these immutable bytes.
        # Read again only to ensure request identity hasn't shifted.
        need(read(request_path.parent,request_path,1024)==raw,"request changed before evidence")
        mtime=request_path.stat().st_mtime
        folder=stage_folder(self.root,self.step,stage);folder.mkdir(mode=0o700,exist_ok=False)
        files={"request.bin":self.store(folder,"request.bin",raw)}
        if snapshot is not None:
            cat,prefs,originals=snapshot
            files.update({"catalog.bin":self.store(folder,"catalog.bin",cat),"prefs.bin":self.store(folder,"prefs.bin",prefs)})
            need(type(originals) is dict and 1<=len(originals)<=2,"unexpected source original count")
            for name,data in originals.items():
                need(Path(name).name==name and name not in files,"unsafe original name")
                files[name]=self.store(folder,name,data)
        meta=dict(stage=stage,index=self.step+1,udid=self.udid,deviceName=self.name,runnerSession=session,
                  since=self.since,requestEpoch=number(requested),requestMtime=number(mtime),
                  capturedAt=time.time(),nonce=nonce,callbacks=callbacks,files=files)
        # No substitute callback list is accepted: caller passes the same
        # normalized actual native callback rows used for state.validate.
        rawmeta=canonical(meta);self.store(folder,"state.json",rawmeta)
        self.pending=(stage,folder,rawmeta,nonce,request_path)
    def after_ack(self,stage,request,ack):
        need(self.pending is not None,"no evidence pending")
        old,folder,rawmeta,nonce,request_path=self.pending
        need(old==stage and request[0]==request_path and request[2]==nonce and ack==request_path.with_suffix(".ack"),"ACK evidence identity")
        actual=read(request_path.parent,ack,128)
        need(actual==nonce.encode(),"actual runner ACK mismatch")
        self.store(folder,"ack.bin",actual)
        meta=dict(stage=stage,stateSHA256=sha(rawmeta),ack=info(actual),ackMtime=ack.stat().st_mtime,observedAt=time.time())
        self.store(folder,"ack.json",canonical(meta))
        self.pending=None;self.step+=1
    def finish(self):
        need(self.pending is None and self.step==len(STAGES),"incomplete actual checkpoint evidence")

def replay(repo,out,phone,events,stages):
    """Exact state replay, bound to already-validated lifecycle event identities.
    No device reads or writes. No claim of visual proof or receipt authenticity.
    """
    repo=Path(repo).resolve();out=Path(out).resolve();root=out/"state-evidence"
    private_dir(out);private_dir(root)
    folders={stage_folder(root,i,s).name for i,s in enumerate(STAGES)}
    need({p.name for p in root.iterdir()}==folders|{"integration.json"},"missing/extra checkpoint folders")
    host=load_host(repo);state=host.State(repo)
    needed_files={}; total=0;seen=set();session=None;since=None
    def retrieve(folder,name):
        nonlocal total
        limit,empty=limits(name);p=folder/name
        confined(p,root)
        need(p.stat().st_mode&0o077==0,"checkpoint file not private")
        raw=read(root,p,limit,empty);total+=len(raw)
        need(total<=MAX_TOTAL,"checkpoint evidence total bound")
        needed_files[p]=info(raw)
        return raw
    need(retrieve(root,"integration.json")==canonical(integration_identity()),"wrong exact diagnostic integration identity")
    for i,stage in enumerate(STAGES):
        folder=stage_folder(root,i,stage);private_dir(folder)
        rawmeta=retrieve(folder,"state.json");meta=json.loads(rawmeta,object_pairs_hook=unique)
        need(type(meta) is dict and set(meta)=={"stage","index","udid","deviceName","runnerSession","since","requestEpoch","requestMtime","capturedAt","nonce","callbacks","files"},"checkpoint meta schema")
        need(meta["stage"]==stage and type(meta["index"]) is int and meta["index"]==i+1 and uid(meta["udid"])==uid(phone["udid"]) and meta["deviceName"]==phone["name"],"checkpoint identity")
        current=number(meta["since"])
        if since is None:
            since=current
            need(number(events[0]["epoch"])<=since<=number(events[1]["epoch"]),"callback session start outside lifecycle")
        need(current==since,"callback session changed")
        s=meta["runnerSession"]
        need(type(s) is str and s.startswith("knowledge-two-files-"),"bad runner identity")
        uid(s.removeprefix("knowledge-two-files-"))
        if session is None:session=s
        need(session==s,"runner identity changed")
        files=meta["files"]
        need(type(files) is dict and "request.bin" in files,"snapshot files schema")
        if stage.endswith("-export-confirmed"):need(set(files)=={"request.bin"},"unexpected export snapshot")
        else:
            need({"request.bin","catalog.bin","prefs.bin"}<=set(files) and 1<=len(files)-3<=2,"missing/extra snapshot files")
        need({p.name for p in folder.iterdir()}==set(files)|{"state.json","ack.bin","ack.json"},"unexpected checkpoint files")
        rawfiles={}
        for name,descriptor in files.items():
            need(type(name) is str and Path(name).name==name and name not in ("state.json","ack.bin","ack.json"),"unsafe checkpoint filename")
            x=retrieve(folder,name);need(descriptor==info(x),"snapshot bytes changed")
            rawfiles[name]=x
        ackraw=retrieve(folder,"ack.bin");ackmeta=json.loads(retrieve(folder,"ack.json"),object_pairs_hook=unique)
        need(type(ackmeta) is dict and set(ackmeta)=={"stage","stateSHA256","ack","ackMtime","observedAt"} and ackmeta["stage"]==stage
             and ackmeta["stateSHA256"]==sha(rawmeta) and ackmeta["ack"]==info(ackraw),"ACK state binding")
        req,host_begin,host_ack=stages[stage]
        req,host_begin,host_ack=map(number,(req,host_begin,host_ack))
        captured=number(meta["capturedAt"]);observed=number(ackmeta["observedAt"]);mtime=number(ackmeta["ackMtime"])
        need(number(meta["requestEpoch"])==req and req<=host_begin<=captured<=observed<=host_ack+2
             and captured-2<=mtime<=observed and observed-captured<=75 and host_ack-2<=observed,"ACK evidence timing mismatch")
        nonce,t=host.parse_request(rawfiles["request.bin"],stage,since,captured,number(meta["requestMtime"]),seen)
        need(nonce==meta["nonce"] and t==req and ackraw==nonce.encode(),"actual nonce/request/ACK bytes mismatch")
        seen.add(nonce.upper())
        if stage.endswith("-export-confirmed"):snapshot=None
        else:
            snapshot=(rawfiles["catalog.bin"],rawfiles["prefs.bin"],{n:data for n,data in rawfiles.items() if n not in ("request.bin","catalog.bin","prefs.bin")})
        plan,record=state.validate(stage,meta["callbacks"],snapshot,since,req)
        state.commit(stage,snapshot,plan,record,req)
    need(state.step==len(STAGES) and len(state.snapshots)==7,"incomplete exact state contract replay")
    # Re-read each exact file and directory inventory after replay, to catch
    # mutation while validating a later stage. No repair or replacement.
    need({p.name for p in root.iterdir()}==folders|{"integration.json"},"checkpoint folders changed")
    for i,stage in enumerate(STAGES):
        folder=stage_folder(root,i,stage);private_dir(folder)
        need({p.name for p in folder.iterdir()}=={p.name for p in needed_files if p.parent==folder},"checkpoint files changed")
    for p,descriptor in needed_files.items():
        limit,empty=limits(p.name)
        need(p.stat().st_mode&0o077==0 and info(read(root,p,limit,empty))==descriptor,"evidence changed during replay")
    return dict(scope="exact-read-only-state-contract-replay",checkpoints=state.step,stateSnapshots=len(state.snapshots),
                prerequisiteSnapshots=4,callbackEvents=len(state.expected),evidenceBytes=total,
                visual="not-evaluated",receipt="not-created")
