"""Dormant read-only native checkpoint state protocol; no recorder/receipt.
Only writes nonce ACKs in the uniquely identified XCTest runner Documents.
Native log adapter and device registration are not validated on macOS here.
"""
import datetime as dt
import hashlib
import types
import json
import os
from pathlib import Path
import plistlib
import re
import platform
import stat
import subprocess
import tempfile
import time
import uuid

BUNDLE = "com.jin.duoreader"
RUNNER = BUNDLE + ".uitests.xctrunner"
DONORS = ("com.jin.knowledge.txtcourier", "com.jin.knowledge.epubcourier")
STAGES = ("txt-export-confirmed","epub-export-confirmed","txt-import-returned","epub-import-returned",
          "txt-target-dwell","epub-target-dwell","before_atlas","epub_focus","child_focus","restored_focus",
          "epub_reader","txt_focus","txt_reader")
ANCHORS = ((0,0),)*4 + ((0,8),(0,8),(1,8))
NAMES = ("OrbitHarbor.txt","PocketOrbit.epub")
SUBSYSTEM="com.jin.knowledge.probe"
CONTRACT_SHA="1b49c488103be794b3c559d0ebf300f6abe63b82ebc061f19203b27c2a98c91c"
PRODUCT_TREE="8ea0ffc25fa892ca1a5c6b058884e0c1a1123d77"

def need(ok, msg):
    if not ok: raise ValueError(msg)
def sha(raw): return hashlib.sha256(raw).hexdigest()
def uuid_exact(s):
    need(type(s) is str and str(uuid.UUID(s)).upper()==s.upper(),"invalid UUID")
    return s

def confined(p, root):
    need(p.is_absolute() and root.is_absolute() and p.is_relative_to(root) and p.resolve()==p and root.resolve()==root,"unsafe path")
def safe(p, limit, root):
    confined(p, root)
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        a=os.fstat(f.fileno())
        need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,"unsafe evidence")
        raw=f.read(limit+1); b=os.fstat(f.fileno())
    need(len(raw)==a.st_size==b.st_size and (a.st_dev,a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_mtime_ns,b.st_ctime_ns),"unstable read")
    return raw

def contract_at(repo):
    need(subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD:DuoReader"],text=True).strip()==PRODUCT_TREE,"product input tree drift")
    builder=repo/"ci/epub-d09/build_fixture.py"
    need(sha(safe(builder,1<<20,repo))=="dcdae80bf1058bdafcefed1f9888f700b6af956276eea5d04ec2cf30d9c39567","EPUB donor input drift")
    p=repo/"ci/knowledge-two-files-draft/contract.py"
    need(sha(safe(p,1<<20,repo))==CONTRACT_SHA,"contract drift")
    module=types.ModuleType("k2_contract"); module.__file__=str(p)
    exec(compile(safe(p,1<<20,repo),str(p),"exec"),module.__dict__)
    return module

def parse_request(raw, stage, since, now, mtime, seen):
    def unique(rows):
        out={}
        for k,v in rows:
            need(k not in out,"duplicate JSON key")
            out[k]=v
        return out
    r=json.loads(raw,object_pairs_hook=unique)
    need(type(r) is dict and set(r)=={"name","nonce","time"} and r["name"]==stage,"wrong request")
    nonce=uuid_exact(r["nonce"])
    need(nonce.upper() not in seen and type(r["time"]) is str,"duplicate nonce")
    t=float(r["time"])
    need(since<=t<=now+2 and now-t<=70 and abs(mtime-t)<=5,"stale/future request")
    return nonce,t

def check_events(rows, expected, since, requested):
    """Expected cumulative actual observer events in exact chronological order.
    Native adapter supplies independently verified process/bundle identity.
    """
    need(type(rows) is list and len(rows)==len(expected),"missing/extra callback")
    prev=since
    for r,e in zip(rows,expected):
        need(type(r) is dict and set(r)=={"bundle","event","file","digest","time"},"callback schema")
        need((r["bundle"],r["event"],r["file"],r["digest"])==e,"wrong callback identity/bytes")
        t=r["time"]
        need(type(t) in (int,float) and prev<=t<=requested+2,"stale/reordered callback")
        prev=t

class State:
    def __init__(self, repo):
        self.repo=repo; self.contract=contract_at(repo); self.specs=self.contract.inputs(repo)
        self.records=[]; self.snapshots={}; self.expected=[]; self.step=0; self.last_request=None
    def callback_plan(self, stage):
        events=list(self.expected)
        if stage.endswith("-export-confirmed"):
            i=0 if stage.startswith("txt") else 1
            digest=sha(self.specs[i][0])
            events.extend([(DONORS[i],"export",NAMES[i],digest),(DONORS[i],"reopen",NAMES[i],digest)])
        elif stage.endswith("-import-returned"):
            i=0 if stage.startswith("txt") else 1
            events.append((BUNDLE,"import",NAMES[i],"-"))
        return events
    def validate_snapshot(self, stage, snapshot):
        # Snapshot is produced exclusively by native adapter; no acceptance/receipt.
        if stage.endswith("-export-confirmed"):
            need(snapshot is None,"unexpected product snapshot")
            return None
        cat,prefs,files=snapshot
        n=1 if stage=="txt-import-returned" else 2
        rows=self.contract.load(cat)["volumes"]
        need(type(rows) is list and len(rows)==n and self.contract.load(cat).get("removed") in (None,[]),"wrong catalog count")
        expected={}
        for i,(raw,title,ext,paras) in enumerate(self.specs[:n]):
            digest=sha(raw); filename=digest+ext; expected[filename]=raw
            hits=[r for r in rows if r.get("id")==digest or r.get("title")==title]
            need(len(hits)==1 and all(hits[0].get(k)==v for k,v in
                dict(id=digest,title=title,file=filename,source=None).items()),"catalog identity")
        need(files==expected,"original identity/bytes")
        if stage.endswith("-import-returned"):
            if prefs:
                p=plistlib.loads(prefs)
                need(not any(k.startswith("owned.") for k in p),"preexisting reading state")
            return None
        if stage.endswith("-target-dwell"):
            i=0 if stage.startswith("txt") else 1
            raw,title,ext,paras=self.specs[i]
            key="owned."+sha(raw); rev="import-1:"+sha(raw); target=self.contract.TARGET[i]
            p=plistlib.loads(prefs); rec=self.contract.load(p[key])
            need(type(p[key+".paragraph"]) is int and p[key+".paragraph"]==target and rec["page"]==target
                and rec["paragraphCount"]==len(paras) and bool(rec.get("visited")),"target anchor/visit")
            e=[e for e in rec.get("extracts",[]) if e.get("index")==target]
            need(len(e)==1 and type(e[0]["index"]) is int and e[0]["text"]==paras[target] and
                e[0].get("capturedRevision")==rev and e[0].get("dwellRevision")==rev,"target dwell/revision")
            return None
        idx=self.contract.STAGES.index(stage)
        record=self.contract.check_snapshot(self.repo,*snapshot,ANCHORS[idx])
        if idx in (1,2,3): need(record==self.records[0],"Atlas changed records")
        elif idx==4: need(record[0]==self.records[3][0],"EPUB navigation wrote TXT")
        elif idx==5: need(record==self.records[4],"TXT focus changed records")
        elif idx==6: need(record[1]==self.records[5][1],"TXT navigation wrote EPUB")
        return record
    def validate(self, stage, callbacks, snapshot, since, requested):
        need(self.step<len(STAGES) and STAGES[self.step]==stage,"out of order")
        plan=self.callback_plan(stage)
        check_events(callbacks,plan,since,requested)
        if self.last_request is not None:
            need(requested>=self.last_request and all(r["time"]>=self.last_request for r in callbacks[len(self.expected):]),"callback preceded prior request")
        record=self.validate_snapshot(stage,snapshot)
        return plan,record
    def commit(self, stage, snapshot, plan, record, requested=None):
        need(STAGES[self.step]==stage,"state drift")
        if record is not None:
            self.records.append(record); self.snapshots[stage]=snapshot
        if stage==STAGES[-1]: self.contract.check_sequence(self.repo,self.snapshots)
        self.expected=plan; self.step+=1
        self.last_request=requested

class Native:
    """No launch/create/delete/install; caller must own fresh dedicated device."""
    def __init__(self,udid,name,since,expected_binaries,expected_arch):
        self.udid=uuid_exact(udid)
        need(name.startswith("DuoKnowledge-"),"dedicated simulator name required")
        uuid_exact(name.removeprefix("DuoKnowledge-"))
        self.name=name; self.since=since
        need(set(expected_binaries)=={BUNDLE,RUNNER,*DONORS} and all(type(v) is str and re.fullmatch(r"[0-9a-f]{64}",v) for v in expected_binaries.values()),"reviewed installed binary pins required")
        self.binaries=dict(expected_binaries)
        need(expected_arch in ("arm64","x86_64") and platform.machine()==expected_arch,"host architecture drift")
        need(subprocess.check_output(["xcodebuild","-version"],text=True,timeout=20).strip()=="Xcode 27.3\nBuild version 27C47","toolchain drift")
        need(time.time()-120<=since<=time.time(),"fresh run start required")
        self.root=self.device()
    def command(self,*args):
        return subprocess.check_output(["xcrun","simctl",*args],text=True,timeout=20).strip()
    def device(self):
        rows=json.loads(self.command("list","devices","-j"))["devices"]
        matches=[r for r in rows.get("com.apple.CoreSimulator.SimRuntime.iOS-27-3",[]) if r["udid"]==self.udid]
        need(len(matches)==1,"device identity")
        d=matches[0]
        need(d["name"]==self.name and d["deviceTypeIdentifier"]=="com.apple.CoreSimulator.SimDeviceType.iPhone-17"
             and d["state"]=="Booted","device identity/model/state")
        root=Path(d["dataPath"])
        need(root.parts[-2:]==(self.udid,"data") and root.resolve()==root,"device data root")
        return root
    def app(self,bundle,kind):
        need(self.device()==self.root,"device data moved")
        p=Path(self.command("get_app_container",self.udid,bundle,kind))
        confined(p,self.root)
        if kind=="data":
            need(p.parent==self.root/"Containers/Data/Application","wrong data container")
            uuid_exact(p.name)
            meta=plistlib.loads(safe(p/".com.apple.mobile_container_manager.metadata.plist",1<<20,p))
            need(meta.get("MCMMetadataIdentifier")==bundle,"wrong app data metadata")
        else:
            need(p.parent.parent==self.root/"Containers/Bundle/Application","wrong bundle container")
            uuid_exact(p.parent.name)
            meta=plistlib.loads(safe(p/"Info.plist",1<<20,p))
            need(meta.get("CFBundleIdentifier")==bundle,"wrong bundle identity")
            exe=meta["CFBundleExecutable"]
            need(type(exe) is str and Path(exe).name==exe,"unsafe executable")
            p=p/exe; confined(p,self.root)
            need(p.is_file() and sha(safe(p,256<<20,self.root))==self.binaries[bundle],"installed binary identity drift")
        return p
    def preflight(self):
        for b in (BUNDLE,*DONORS):
            self.app(b,"app"); self.app(b,"data")
        p=self.app(BUNDLE,"data")
        folder=p/"Library/Application Support/Collection"
        cat=folder/"index.json"
        if cat.exists():
            rows=json.loads(safe(cat,2<<20,p))
            need(rows.get("volumes")==[] and rows.get("removed") in (None,[]),"not fresh catalog")
        if folder.exists():
            need(not any(x.suffix in (".txt",".epub",".docx",".pdf") for x in folder.iterdir()),"preexisting originals")
        prefs=p/"Library/Preferences"/(BUNDLE+".plist")
        if prefs.exists():
            need(not any(k.startswith("owned.") for k in plistlib.loads(safe(prefs,4<<20,p))),"preexisting reads")
    def snapshot(self,stage):
        if stage.endswith("-export-confirmed"): return None
        p=self.app(BUNDLE,"data")
        root=p/"Library/Application Support/Collection"; confined(root,p)
        cat=safe(root/"index.json",2<<20,p)
        prefs=p/"Library/Preferences"/(BUNDLE+".plist")
        pref=safe(prefs,4<<20,p) if prefs.exists() else b""
        paths=[x for x in root.iterdir() if x.suffix.lower() in (".txt",".epub",".docx",".pdf")]
        originals={x.name:safe(x,8<<20,p) for x in paths}
        return cat,pref,originals
    def callbacks(self):
        processes={str(self.app(b,"app")):b for b in (BUNDLE,*DONORS)}
        start=dt.datetime.fromtimestamp(self.since-1).strftime("%Y-%m-%d %H:%M:%S")
        # Exact structured observer; never accept XCTest print or marker in place of a real callback.
        raw=self.command("spawn",self.udid,"log","show","--style","json","--start",start,
                         "--predicate",'subsystem == "'+SUBSYSTEM+'" AND category == "callback"')
        rows=json.loads(raw)
        need(type(rows) is list,"native log schema")
        out=[]
        for row in rows:
            msg=row.get("eventMessage","")
            need(msg.startswith("K2|"),"unexpected callback message")
            parts=msg.split("|")
            need(len(parts)==4,"callback fields")
            path=row.get("processImagePath")
            need(type(path) is str and path in processes,"callback process not reviewed app")
            t=dt.datetime.fromisoformat(row["timestamp"]).timestamp()
            if t<self.since: raise ValueError("stale callback")
            out.append(dict(bundle=processes[path],event=parts[1],file=parts[2],digest=parts[3],time=t))
        return out
    def runner(self):
        self.app(RUNNER,"app")
        return self.app(RUNNER,"data")

class Host:
    def __init__(self, native, state):
        self.native=native; self.state=state; self.folder=None; self.nonces=set(); self.prior={}
    def locate(self):
        runner=self.native.runner(); documents=runner/"Documents"; confined(documents,runner)
        options=list(documents.glob("knowledge-two-files-*"))
        need(len(options)<=1,"ambiguous runner sessions")
        if not options:return None
        f=options[0]; confined(f,runner)
        need(f.is_dir(),"not a runner folder"); uuid_exact(f.name.removeprefix("knowledge-two-files-"))
        need(self.folder is None or self.folder==f,"runner session moved")
        self.folder=f
        return f
    def inspect(self,stage):
        folder=self.locate()
        if folder is None:return None
        expected={s+ext for s in self.prior for ext in (".request",".ack")}
        names={p.name for p in folder.iterdir()}
        current=stage+".request"
        need(names<=expected|{current} and expected<=names,"unexpected/stale/missing request or ACK")
        for s,(raw,nonce) in self.prior.items():
            need(safe(folder/(s+".request"),1024,folder)==raw and
                 safe(folder/(s+".ack"),128,folder)==nonce.encode(),"previous request/ACK changed")
        if current not in names:return None
        p=folder/current; raw=safe(p,1024,folder)
        nonce,t=parse_request(raw,stage,self.native.since,time.time(),p.stat().st_mtime,self.nonces)
        return p,raw,nonce,t
    def acknowledge(self,stage,request,snapshot,plan,record):
        p,raw,nonce,t=request
        # Re-read exact state and callbacks before ACK; fail closed on changes.
        need(self.inspect(stage)==request,"request changed")
        again=self.native.snapshot(stage)
        need(again==snapshot,"state changed before ACK")
        self.state.validate(stage,self.native.callbacks(),again,self.native.since,t)
        self.state.commit(stage,snapshot,plan,record,t)
        # Only write to runner folder, atomically without replacing or following an existing ACK.
        folder=p.parent; ack=folder/(stage+".ack"); confined(ack,folder)
        fd,tmp=tempfile.mkstemp(prefix=".ack-",dir=folder)
        try:
            with os.fdopen(fd,"wb") as file:
                file.write(nonce.encode()); file.flush(); os.fsync(file.fileno())
            os.link(tmp,ack,follow_symlinks=False)
        finally:
            os.unlink(tmp)
        self.nonces.add(nonce.upper()); self.prior[stage]=(raw,nonce)
    def run(self, timeout=600):
        self.native.preflight()
        for stage in STAGES:
            end=time.monotonic()+timeout
            while time.monotonic()<end:
                try: request=self.inspect(stage)
                except (FileNotFoundError,subprocess.CalledProcessError):
                    if self.folder is not None: raise
                    request=None
                if request is not None: break
                time.sleep(.25)
            else: raise TimeoutError(stage)
            # Two direct stable reads plus independent native callbacks. No retry
            # after a semantic failure; caller can rerun on a newly created device.
            snapshot=self.native.snapshot(stage); time.sleep(.5)
            need(snapshot==self.native.snapshot(stage),"snapshot not settled")
            plan,record=self.state.validate(stage,self.native.callbacks(),snapshot,self.native.since,request[3])
            self.acknowledge(stage,request,snapshot,plan,record)
        need(self.state.step==len(STAGES),"incomplete sequence")
        return "state checkpoints only; native original recording and receipt still required"
