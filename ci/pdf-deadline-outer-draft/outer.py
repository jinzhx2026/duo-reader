"""Dormant outer ciphertext seal/transfer boundary. No native runner."""
import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import signal
import stat
import subprocess as sp
import sys
import time

RECIPIENT="age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg"
HELPER_SHA="128fb86e7a97e3914ec18216e8f2fc1f0ce0055f698126275387e4db1f830939"
SEAL_SHA="906db615efd5539be3cdadcc06d4ed0aaf20ba6c472e7eba0fba4d5b719d3b4f"
PLAN=dict(job=10800,setup_margin=1200,upload=180,stop=30,cleanup=300,seal=420)
DISPATCH_MARGIN=10 # prospective transfer guard to action start; not a guarantee
MAX_CIPHER=4<<30
VERSION="pdf-outer-boundary-v1"
HEADER=b"age-encryption.org/v1\n-> X25519"

def need(ok,msg):
    if not ok:raise RuntimeError(msg)

def sha(raw):return hashlib.sha256(raw).hexdigest()

def safe_clock(v):
    need(type(v) in (float,int) and math.isfinite(v) and v>=0,"invalid monotonic clock")
    return float(v)

def unique_pairs(items):
    out={}
    for k,v in items:
        need(k not in out,"duplicate boundary JSON key")
        out[k]=v
    return out

def private_dir(path):
    need(path.is_absolute() and path.is_dir() and not path.is_symlink()
         and stat.S_IMODE(path.stat().st_mode)==0o700,"private directory required")

def regular(path,limit,mode=None):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<st.st_size<=limit
             and (mode is None or stat.S_IMODE(st.st_mode)==mode),"unsafe boundary input")
        data=f.read(limit+1);after=os.fstat(f.fileno())
        need(len(data)==st.st_size==after.st_size and st.st_mtime_ns==after.st_mtime_ns,"boundary input changed")
        return data

def exclusive(path,data):
    private_dir(path.parent)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as f:f.write(data);f.flush();os.fsync(f.fileno())

def write_json(path,obj):exclusive(path,(json.dumps(obj,sort_keys=True,allow_nan=False)+"\n").encode())
def read_json(path):return json.loads(regular(path,16<<10,0o600),object_pairs_hook=unique_pairs)

def load_helper(path):
    need(sha(regular(path,64<<10))==HELPER_SHA,"deadline helper drift")
    spec=importlib.util.spec_from_file_location("reviewed_outer_deadline",path)
    m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
    return m

def identity(run,commit):
    need(type(run) is str and re.fullmatch(r"[0-9]{1,20}",run) is not None
         and type(commit) is str and re.fullmatch(r"[a-f0-9]{40}",commit) is not None,
         "wrong workflow identity")

def boundary(setup,observed,run,commit):
    identity(run,commit);setup,observed=safe_clock(setup),safe_clock(observed)
    need(setup<=observed,"setup clock regression")
    anchor=min(observed,setup+PLAN["setup_margin"])
    return dict(version=VERSION,run=run,commit=commit,setup=setup,observed=observed,
                anchor=anchor,setup_ok=observed<=setup+PLAN["setup_margin"])

def read_boundary(folder,helper,run,commit,now):
    private_dir(folder);obj=read_json(folder/"boundary.json")
    need(type(obj) is dict and set(obj)=={"version","run","commit","setup","observed","anchor","setup_ok"} and
         type(obj["setup_ok"]) is bool and obj==boundary(obj["setup"],obj["observed"],run,commit),"boundary identity drift")
    now=safe_clock(now);need(now>=obj["observed"],"boundary clock regression")
    t=helper.Plan(**PLAN).timeline(obj["anchor"])
    need(t.upload_end<=obj["setup"]+PLAN["job"],"outer job cap drift")
    return obj,t

class Cancel:
    def __init__(self):self.requested=False
    def request(self,*_):self.requested=True
    def check(self):need(not self.requested,"known cancellation")
    def install(self):
        signal.signal(signal.SIGTERM,self.request);signal.signal(signal.SIGINT,self.request)

def init(folder,helper_path,setup,run,commit,*,clock=time.monotonic):
    need(not folder.exists() and not folder.is_symlink(),"fresh private outer folder required")
    folder.mkdir(mode=0o700)
    helper=load_helper(helper_path)
    # Keep exact helper + this pinned script across job steps. Boundary
    # directory is outside disposable checkout that old EXIT trap deletes.
    exclusive(folder/"deadline.py",regular(helper_path,64<<10))
    exclusive(folder/"outer.py",regular(Path(__file__).resolve(),128<<10))
    obj=boundary(setup,clock(),run,commit)
    write_json(folder/"boundary.json",obj)
    read_boundary(folder,helper,run,commit,clock())
    return obj["setup_ok"]

def stop_children(procs,stop_end,clock=time.monotonic):
    # Only our actual Popen objects, never signal a log PID or a process
    # group. Popen.poll reaps exited direct children and send_signal checks
    # own status. No claim about arbitrary detached descendants.
    live=[p for p in procs if p is not None and p.poll() is None]
    for p in live:
        try:p.terminate()
        except ProcessLookupError:pass
    grace=min(stop_end-5,clock()+5)
    while clock()<grace and any(p.poll() is None for p in live):time.sleep(.05)
    for p in live:
        if p.poll() is None:
            try:p.kill()
            except ProcessLookupError:pass
    for p in live:
        remaining=stop_end-clock()
        if remaining<=0:return False
        try:p.wait(timeout=remaining)
        except sp.TimeoutExpired:return False
    return all(p is None or p.poll() is not None for p in procs)

def pipe_owned(left,right,deadline,stop_end,cancel,*,cwd,clock=time.monotonic):
    # Exact sealer is pure Python tar streaming; exact age invocation uses
    # public X25519 recipient, not a plugin. Own both actual children.
    # No shell pipeline, plaintext file, or arbitrary group signals.
    p=q=None
    try:
        cancel.check();need(clock()<deadline,"seal deadline lost before spawn")
        p=sp.Popen(left,cwd=cwd,stdout=sp.PIPE,stderr=sp.DEVNULL,start_new_session=True)
        try:
            q=sp.Popen(right,cwd=cwd,stdin=p.stdout,stdout=sp.DEVNULL,stderr=sp.DEVNULL,start_new_session=True)
        finally:p.stdout.close()
        while True:
            cancel.check();need(clock()<deadline,"seal deadline elapsed")
            a,b=p.poll(),q.poll()
            need(a in (None,0) and b in (None,0),"seal pipeline child failed")
            if a==b==0:return
            time.sleep(.05)
    finally:
        if not stop_children((p,q),min(stop_end,clock()+PLAN["stop"]),clock):
            raise RuntimeError("seal direct-child reap unconfirmed")

def digest_cipher(path,cancel,*,deadline,clock=time.monotonic):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        st=os.fstat(f.fileno())
        need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o600
             and len(HEADER)<st.st_size<=MAX_CIPHER,"unsafe ciphertext")
        need(f.read(len(HEADER))==HEADER,"unexpected ciphertext header")
        f.seek(0);h=hashlib.sha256();total=0
        while True:
            cancel.check();need(clock()<deadline,"cipher hash deadline elapsed")
            data=f.read(1<<20)
            if not data:break
            total+=len(data);need(total<=st.st_size,"cipher changed")
            h.update(data)
        after=os.fstat(f.fileno())
        need(total==st.st_size==after.st_size and st.st_mtime_ns==after.st_mtime_ns,"cipher changed")
        return dict(bytes=total,sha256=h.hexdigest())

def upload_admit(t,now,cancel):
    cancel.check();now=safe_clock(now)
    need(now+PLAN["upload"]+DISPATCH_MARGIN<=t.upload_end,"full transfer allowance not available")

def seal(root,folder,transfer,result,run,commit,age,cancel,*,clock=time.monotonic,pipeline=pipe_owned):
    helper=load_helper(folder/"deadline.py")
    obj,t=read_boundary(folder,helper,run,commit,clock())
    need(result in ("pass","fail"),"invalid original outcome")
    # Late setup cannot produce a pass; fail receipt only if real proof and
    # full seal/transfer budgets remain.
    need(result!="pass" or obj["setup_ok"],"late setup cannot seal pass")
    need((root/"citation-proof").is_dir() and not (root/"citation-proof").is_symlink(),"no genuine proof to seal")
    need(sha(regular(root/"ci/d09/seal.py",64<<10))==SEAL_SHA,"original allowlist sealer drift")
    private_dir(transfer)
    pending=transfer/"private.pending.age";published=transfer/"object.age"
    need(not any(p.exists() or p.is_symlink() for p in (pending,published,folder/"transfer.json")),"fresh ciphertext required")
    cancel.check();start=safe_clock(clock())
    end,stop=t.admit("seal",start,PLAN["seal"])
    try:
        pipeline(["python3","-I","-B","ci/d09/seal.py",result,run,commit],
                 [str(age),"--encrypt","--recipient",RECIPIENT,"-o",str(pending)],
                 end,stop,cancel,cwd=root,clock=clock)
        cipher=digest_cipher(pending,cancel,deadline=end,clock=clock)
        finished=safe_clock(clock());need(start<=finished<=end,"seal completed outside budget")
        upload_admit(t,finished,cancel)
        # Publish only after actual completed ciphertext and full prospective
        # transfer admission; separate step independently repeats it.
        write_json(folder/"transfer.json",dict(version=VERSION,run=run,commit=commit,result=result,
                         seal_started=start,seal_finished=finished,**cipher))
        upload_admit(t,clock(),cancel);os.rename(pending,published);cancel.check()
        return cipher["sha256"]
    except BaseException:
        # Only this exact attempt's ciphertext; never remove real evidence.
        for p in (pending,published):
            try:p.unlink()
            except FileNotFoundError:pass
        raise

def guard(folder,transfer,run,commit,cancel,*,clock=time.monotonic):
    helper=load_helper(folder/"deadline.py");obj,t=read_boundary(folder,helper,run,commit,clock())
    receipt=read_json(folder/"transfer.json")
    need(set(receipt)=={"version","run","commit","result","seal_started","seal_finished","bytes","sha256"}
         and receipt["version"]==VERSION and receipt["run"]==run and receipt["commit"]==commit
         and receipt["result"] in ("pass","fail") and (receipt["result"]!="pass" or obj["setup_ok"]),
         "transfer identity drift")
    start,end=safe_clock(receipt["seal_started"]),safe_clock(receipt["seal_finished"])
    need(obj["observed"]<=start<=end<=min(start+PLAN["seal"],t.seal_end),"seal chronology drift")
    private_dir(transfer);upload_admit(t,clock(),cancel)
    # Hash only within time left before full upload+dispatch admission; then
    # recheck the full remaining allowance. No scheduling guarantee.
    actual=digest_cipher(transfer/"object.age",cancel,deadline=t.upload_end-PLAN["upload"]-DISPATCH_MARGIN,clock=clock)
    need(actual=={k:receipt[k] for k in ("bytes","sha256")},"published ciphertext changed")
    upload_admit(t,clock(),cancel)
    return True

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mode",choices=("init","seal","guard"))
    p.add_argument("--setup");p.add_argument("--result",choices=("pass","fail"));p.add_argument("--age",type=Path)
    args=p.parse_args()
    run=os.environ["GITHUB_RUN_ID"];commit=os.environ["GITHUB_SHA"]
    root=Path.cwd();temp=Path(os.environ["RUNNER_TEMP"]).resolve()
    folder=temp/"d09-supervisor";transfer=temp/"d09-transfer"
    cancel=Cancel();cancel.install()
    if args.mode=="init":
        need(args.setup is not None,"setup clock required")
        return 0 if init(folder,root/"ci/native-deadline-draft/deadline.py",float(args.setup),run,commit) else 1
    elif args.mode=="seal":
        need(args.result and args.age and os.environ.get("RECIPIENT")==RECIPIENT,"reviewed seal args required")
        print("SEALED "+seal(root,folder,transfer,args.result,run,commit,args.age.resolve(),cancel),flush=True)
    else:
        guard(folder,transfer,run,commit,cancel)
        # Exact bounded output consumed by separate action's if expression.
        with open(os.environ["GITHUB_OUTPUT"],"a") as out:out.write("allowed=true\n")
    return 0
if __name__=="__main__":raise SystemExit(main())
