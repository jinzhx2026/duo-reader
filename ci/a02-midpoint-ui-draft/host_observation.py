"""Read-only actual simulator container midpoint preference observation and ACK adapter.
Future native recorder invokes this; no execution on import and no app preference writes.
"""
import os,re,stat,subprocess as sp,time
from pathlib import Path
import replay as r
BUNDLE="com.jin.duoreader"
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def regular(p,limit):
    p=Path(p);need(p.is_absolute() and p.resolve(strict=True)==p,"exact dedicated raw path")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,"actual bounded regular file")
        raw=f.read(limit+1);b=os.fstat(f.fileno())
    need(len(raw)==a.st_size==b.st_size and (a.st_dev,a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_mtime_ns,b.st_ctime_ns),"actual read changed")
    return raw
def optional(p,limit):
    try:p.lstat()
    except FileNotFoundError:return None
    return regular(p,limit)
def container(device_root,phone):
    root=Path(device_root);u=r.uid(phone)
    need(root.is_absolute() and root.resolve(strict=True)==root and root.name=="data" and r.uid(root.parent.name)==u,"actual exact simulator data root")
    p=Path(sp.check_output(["xcrun","simctl","get_app_container",phone,BUNDLE,"data"],text=True,timeout=8).strip())
    need(p.is_absolute() and p.resolve(strict=True)==p and p.is_dir() and p.parent==root/"Containers/Data/Application","actual same UUID app data container")
    r.uid(p.name)
    return p
def pids(device_root):
    root=Path(device_root)
    raw=sp.check_output(["/bin/ps","-ww","-axo","pid=,comm="],text=True,timeout=5)
    return sorted(int(pid) for pid,path in re.findall(r"(?m)^\s*(\d+)[ \t]+([^\n]+)$",raw) if path.startswith(str(root)+"/") and path.endswith("/DuoReader.app/DuoReader"))
def paths(data):
    tmp=data/"tmp";prefs=data/"Library/Preferences"
    need(tmp.is_dir() and tmp.resolve(strict=True)==tmp,"exact app tmp")
    # At initial launch the preferences directory/file may not yet exist.
    if prefs.exists() or prefs.is_symlink():need(prefs.is_dir() and prefs.resolve(strict=True)==prefs,"exact app preferences directory")
    return tmp/"a02-midpoint.jsonl",prefs/(BUNDLE+".plist")
def raw_state(data):
    event_path,pref_path=paths(data)
    return dict(events=optional(event_path,r.LOG_LIMIT),prefs=optional(pref_path,r.PREF_LIMIT))
def request_epoch(signal):
    return r.num(float(regular(Path(signal),64).decode("ascii")))
def observation(stage,phone,data,t,begin,end,pid,raw):
    return dict(stage=stage,udid=r.uid(phone),container=r.uid(data.name),signalEpoch=t,readStart=begin,readEnd=end,pids=pid,
                eventsBytes=len(raw["events"]) if raw["events"] else 0,eventsSHA256=r.sha(raw["events"]) if raw["events"] else None,
                prefsBytes=len(raw["prefs"]) if raw["prefs"] else 0,prefsSHA256=r.sha(raw["prefs"]) if raw["prefs"] else None)
def ack_file(signal,data):
    signal=Path(signal);ack=signal.with_name(signal.name+".ack");pending=signal.with_name(signal.name+".ack.pending")
    need(not ack.exists() and not ack.is_symlink() and not pending.exists() and not pending.is_symlink(),"fresh actual midpoint ACK")
    try:
        with pending.open("xb") as f:f.write(r.canonical(data))
        pending.chmod(0o600)
        os.link(pending,ack,follow_symlinks=False)
    finally:
        if pending.exists() and not pending.is_symlink():pending.unlink()
def capture(device_root,phone,stage,signal,prior=None):
    """Initial/stopped/cold/final: recorder already owns exact request signal."""
    need(stage in ("initial","stopped","cold","final"),"valid non-midpoint checkpoint")
    t=request_epoch(signal);deadline=time.monotonic()+25;data=container(device_root,phone)
    if prior:need(r.uid(data.name)==prior["container"] and r.uid(phone)==prior["udid"],"same app container")
    last=None
    while time.monotonic()<deadline:
        try:
            begin=time.time();raw=raw_state(data);pid=pids(device_root)
            need(raw_state(data)==raw,"two stable raw reads")
            end=time.time();row=observation(stage,phone,data,t,begin,end,pid,raw)
            r.row_check(row,stage,phone,raw["events"],raw["prefs"])
            if stage=="initial":r.initial_or_midpoint(stage,raw["events"],raw["prefs"],pid[0])
            return row,raw
        except (OSError,RuntimeError,ValueError,TypeError,sp.SubprocessError) as e:last=type(e).__name__;time.sleep(.10)
    raise RuntimeError("actual raw A02 checkpoint unavailable: "+str(last))
def watch_midpoint(device_root,phone,signal,initial,test_alive=lambda:True):
    """Call while first original recorder remains active. No ACK on stale/late/non-discriminating state."""
    need(initial["stage"]=="initial" and len(initial["pids"])==1,"verified initial state")
    data=container(device_root,phone);need(r.uid(data.name)==initial["container"] and r.uid(phone)==initial["udid"],"same actual app container")
    t=request_epoch(signal);need(t>initial["readEnd"],"actual midpoint request after initial observation")
    deadline=time.monotonic()+80;mount_epoch=None;last=None
    while time.monotonic()<deadline:
        need(test_alive(),"actual XCTest exited before midpoint ACK")
        begin=time.time()
        try:
            raw=raw_state(data)
            ev=r.events(raw["events"])
        except (OSError,RuntimeError,ValueError,TypeError) as e:
            last=type(e).__name__;time.sleep(.025);continue
        if any(e["event"]=="first-completed" for e in ev):raise RuntimeError("first hint completed before actual midpoint ACK")
        found=[e for e in ev if e["event"]=="hint-mounted"]
        need(len(found)<=1,"repeated actual mounted hint")
        if not found:
            time.sleep(.025);continue
        mount_epoch=r.num(found[0]["epoch"])
        need(t<=mount_epoch and time.time()<=mount_epoch+1.8,"actual midpoint observation deadline missed")
        try:
            pid=pids(device_root)
            need(pid==initial["pids"],"same live first app process")
            h=r.initial_or_midpoint("midpoint",raw["events"],raw["prefs"],pid[0])
            # Two consecutive exact reads: no fabricated persisted state from
            # an in-process UserDefaults read or a synthetic ACK.
            need(raw_state(data)==raw,"actual midpoint raw bytes stable")
            end=time.time();row=observation("midpoint",phone,data,t,begin,end,pid,raw)
            r.row_check(row,"midpoint",phone,raw["events"],raw["prefs"])
        except (OSError,RuntimeError,ValueError,TypeError,sp.SubprocessError) as e:
            last=type(e).__name__;time.sleep(.025);continue
        ack=dict(version="A02-MIDPOINT-ACK-1",requestEpoch=t,mountedEpoch=h["epoch"],observationEpoch=end,
                 ackEpoch=time.time(),pid=pid[0],introduced=False,seen=True,logSHA256=r.sha(raw["events"]),prefsSHA256=r.sha(raw["prefs"]))
        r.ack_check(ack,row,h,raw["events"],raw["prefs"])
        ack_file(signal,ack)
        return row,raw,ack
    raise RuntimeError("actual midpoint mount/persisted state unavailable: "+str(last))
