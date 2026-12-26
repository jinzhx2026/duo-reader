"""Dormant cooperative PDF phase admissions. No native dispatcher or hard-kill."""
import argparse
import fcntl
from functools import lru_cache
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import stat
import sys
import time
import uuid

DRAFT="ci/pdf-deadline-admission-draft/admission.py"
ENV="D09_PDF_ADMISSION_LEDGER"
HELPER=Path("ci/native-deadline-draft/deadline.py")
HELPER_SHA="128fb86e7a97e3914ec18216e8f2fc1f0ce0055f698126275387e4db1f830939"
RUN_SHA="d4bb12823b913a315b363afa5c01123a91c321913dfdf9833ba1fbf3a0e44cf7"
PLAN=dict(job=10800,setup_margin=1200,upload=180,stop=30,cleanup=300,seal=420)
ALLOWANCES={
    "prepare":120,"precompile":300,"create":200,"donor_build":600,
    "app_build":900,"boot":690,"install":180,"record":3300,
    "collect":120,"summary":120,"decode":420,"validate":120,"strict":120,
}
# strict is after Bash's EXIT cleanup; never inside the capture transaction.
PHASES=tuple(ALLOWANCES)
VERSION="pdf-cooperative-admission-v1"
MAX_LEDGER=64<<10

def require(ok,why):
    if not ok:raise RuntimeError(why)

def sha(raw):return hashlib.sha256(raw).hexdigest()

@lru_cache(maxsize=1)
def helper(root):
    path=root/HELPER
    require(path.is_file() and not path.is_symlink() and sha(path.read_bytes())==HELPER_SHA,"deadline helper drift")
    spec=importlib.util.spec_from_file_location("reviewed_deadline",path)
    mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
    return mod

def clock(value):
    require(type(value) in (float,int) and math.isfinite(value) and value>=0,"invalid monotonic clock")
    return float(value)

def exact_uuid(value):
    require(type(value) is str,"missing simulator UUID")
    try: result=str(uuid.UUID(value))
    except (ValueError,AttributeError):raise RuntimeError("invalid simulator UUID")
    require(value.lower()==result,"noncanonical simulator UUID")
    return result.upper()

def init_row(root,setup_start,now):
    setup_start,now=clock(setup_start),clock(now)
    require(setup_start<=now and now-setup_start<=PLAN["setup_margin"],"setup margin exceeded")
    t=helper(root).Plan(**PLAN).timeline(now)
    require(t.upload_end<=setup_start+PLAN["job"],"job cap exceeded")
    return dict(kind="init",version=VERSION,setup_start=setup_start,now=now,plan=PLAN)

def unique_pairs(items):
    result={}
    for k,v in items:
        require(k not in result,"duplicate ledger key")
        result[k]=v
    return result

def replay(root,rows):
    require(type(rows) is list and rows,"missing ledger init")
    first=rows[0]
    require(type(first) is dict and set(first)=={"kind","version","setup_start","now","plan"} and
            first==init_row(root,first["setup_start"],first["now"]),"ledger init drift")
    timeline=helper(root).Plan(**PLAN).timeline(first["now"])
    past=clock(first["now"])
    index=0;device=None;denied=False;clean=False
    # Ledger records admission/cleanup *attempt*, not completion. Only
    # external successful native runner and independent cleanup permit strict.
    for row in rows[1:]:
        require(type(row) is dict and "kind" in row and "now" in row,"ledger row shape")
        now=clock(row["now"]);require(now>=past,"monotonic regression");past=now
        kind=row["kind"]
        if kind in ("admitted","denied"):
            require(set(row)=={"kind","phase","now","allowance"} and not denied and index<len(PHASES)
                    and row["phase"]==PHASES[index] and row["allowance"]==ALLOWANCES[row["phase"]],"phase order/allowance drift")
            if index>=3:require(device is not None,"device registration missing")
            if row["phase"]=="strict":require(clean,"cleanup attempt missing before strict")
            else:require(not clean,"active phase after cleanup attempt")
            ok=decision(timeline,now,row['allowance'])
            require((kind=="admitted")==ok,"admission decision drift")
            if ok:index+=1
            else:denied=True
        elif kind=="registered":
            require(set(row)=={"kind","now","udid"} and index==3 and device is None and not denied and not clean,
                    "unexpected device registration")
            device=exact_uuid(row["udid"])
        elif kind=="cleanup_attempt":
            require(set(row)=={"kind","now","udid"} and device==exact_uuid(row["udid"]) and not clean,
                    "unexpected cleanup ownership")
            clean=True
        else:raise RuntimeError("unknown ledger event")
    return timeline,index,device,denied,clean,past

# Stable exception type matters: Timeline belongs to the helper imported for
# this replay, not a separately imported module. Keep decision bound to it.
def decision(timeline,now,allowance):
    # Equivalent to Timeline.admit; still call the reviewed API. This
    # catches only the declared BudgetError, not programming failures.
    exc=timeline.admit.__func__.__globals__['BudgetError']
    try:timeline.admit("active",now,allowance)
    except exc:return False
    return True

def next_row(root,rows,mode,now,value):
    timeline,index,device,denied,clean,past=replay(root,rows)
    now=clock(now);require(now>=past,"monotonic regression")
    if mode=="admit":
        require(index<len(PHASES) and value==PHASES[index] and not denied,"unexpected phase admission")
        ok=decision(timeline,now,ALLOWANCES[value])
        row=dict(kind="admitted" if ok else "denied",phase=value,now=now,allowance=ALLOWANCES[value])
    elif mode=="register":row=dict(kind="registered",now=now,udid=exact_uuid(value))
    elif mode=="cleanup":row=dict(kind="cleanup_attempt",now=now,udid=exact_uuid(value))
    else:raise RuntimeError("invalid mode")
    replay(root,rows+[row]);return row

def check_parent(path):
    require(path.is_absolute() and not path.parent.is_symlink(),"unsafe ledger directory")
    st=path.parent.stat()
    require(stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode)==0o700,"private ledger directory required")

def access(root,path,mode,value=None,now=None):
    check_parent(path);now=time.monotonic() if now is None else now
    if mode=="init":
        row=init_row(root,float(value),now)
        fd=os.open(path,os.O_WRONLY|os.O_EXCL|os.O_CREAT|os.O_NOFOLLOW,0o600)
    else:
        fd=os.open(path,os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"r+b" if mode!="init" else "wb") as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        st=os.fstat(f.fileno())
        require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o600 and st.st_size<=MAX_LEDGER,
                "unsafe ledger file")
        if mode!="init":
            raw=f.read(MAX_LEDGER+1)
            require(len(raw)==st.st_size and raw.endswith(b"\n"),"ledger truncated")
            rows=[json.loads(line,object_pairs_hook=unique_pairs) for line in raw.decode().splitlines()]
            row=next_row(root,rows,mode,now,value)
        encoded=(json.dumps(row,sort_keys=True,allow_nan=False)+"\n").encode()
        require(st.st_size+len(encoded)<=MAX_LEDGER,"ledger too large")
        f.seek(0,os.SEEK_END);f.write(encoded);f.flush();os.fsync(f.fileno())
    return row

def transform(raw):
    require(sha(raw)==RUN_SHA,"exact prepared precompiled PDF runner required")
    s=raw.decode()
    def insert(anchor,addition):
        nonlocal s
        require(s.count(anchor)==1,"phase anchor drift")
        s=s.replace(anchor,addition+anchor,1)
    def admitted(anchor,phase,indent=""):
        insert(anchor,indent+"python3 -I -B "+DRAFT+" admit "+phase+"\n")
    admitted("python3 -I -B ci/pdf-dual-d09/pdf_dual_d09.py prepare\n","prepare")
    admitted("python3 -I -B ci/pdf-dual-picker-draft/root_ready.py compile\n","precompile")
    admitted('PHONE_UDID=$(python3 -B ci/record_phone_layout.py create)\n',"create")
    # Trap already installed before registry operation, so even ledger
    # corruption/noncanonical UUID cannot skip the original cleanup function.
    insert("args=(-destination", 'python3 -I -B '+DRAFT+' register "$PHONE_UDID"\n')
    admitted("(\n  cd ci/d09/Donor\n","donor_build")
    admitted("xcodegen generate\nxcodebuild build-for-testing","app_build")
    admitted("python3 -I -B - <<'BOOT_D09'\n","boot")
    admitted('xcrun simctl install "$PHONE_UDID" ',"install")
    admitted('python3 -I -B ci/pdf-dual-d09/pdf_dual_d09.py record "$1" || rc=1\n',"record")
    admitted('if [[ "$observe" = return-ax ]]; then\n  python3 -I -B ci/pdf-dual-d09/observe_return.py collect',"collect")
    admitted('xcrun xcresulttool get test-results summary --path ',"summary")
    admitted("  python3 -I -B ci/pdf-dual-picker-draft/root_ready.py decode\n","decode","  ")
    admitted("  python3 -I -B ci/pdf-dual-d09/pdf_dual_d09.py validate-hevc\n","validate","  ")
    # An unavailable/failed ledger must NOT block original device cleanup.
    insert("  if ! python3 -I -B - <<'CLEAN_D09'\n",
           '  python3 -I -B '+DRAFT+' cleanup "$PHONE_UDID" || rc=1\n')
    return s.encode()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("init","admit","register","cleanup"))
    p.add_argument("value")
    a=p.parse_args();root=Path.cwd()
    raw=os.environ.get(ENV);require(raw is not None,"private ledger path required")
    row=access(root,Path(raw),a.mode,a.value)
    # Admission denial deliberately exits before new active work. No native
    # output, UUID, receipts, or evidence printed by this helper.
    if row["kind"]=="denied":raise SystemExit(1)
if __name__=="__main__":main()
