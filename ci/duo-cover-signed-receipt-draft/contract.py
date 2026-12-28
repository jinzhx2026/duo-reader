"""Exact signed-build source/receipt contract. No native action."""
import base64
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess as sp
import sys
import types

FREEZE="6538b3f1a4adc8b6d724935c037aefd070afaa55"
TREE="8e73440d7ac9a5c7ab1238f35ae3313642c9ba77"
DIR="ci/duo-cover-signed-build-draft"
DERIVED_SHA="5de8371cffee95dc8e15b1d6f80dab8c2f5182e9e0d705e3d961aab97fb76942"
PINS={"scope.py":"c66be253d649345ae04a0ca5826d2172c00ac7f066b08f473a4c593ec8032ec6",
      "build.py":"d33c4229117016847bf179125a92c023a6b6237e08c689a15880693b3cdba7a9",
      "test_build.py":"96ccec2b59c2349aa8dda5b627dc9298b0d95a5d7d1b121df0a7fca1bff5fd1d"}
SCHEMA="DUO-P0-SIGNED-GENERIC-BUILD-1"
RECIPIENT="age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg"
REPORT_LIMIT=12<<20
STREAM=1<<20
TAIL=16<<10
# Explicit proposed maxima, not measured/native approval.
TOTAL=3600;SIGNATURE=30;AUDIT=300;SEAL=180;TRANSFER=300
PREPARE=180;FETCH=95;REAP=2
OUTER_RESERVE=SEAL+TRANSFER
AGE_MEMBER="diagnostics.age"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def pairs(rows):
    d={}
    for k,v in rows:need(k not in d,"duplicate JSON key");d[k]=v
    return d
def git(repo,*a):
    return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120,stderr=sp.DEVNULL)
def module(raw,path,name):
    m=types.ModuleType(name);m.__file__=str(path);old=sys.modules.get(name);sys.modules[name]=m
    try:exec(compile(raw,str(path),"exec"),m.__dict__)
    finally:
        if old is None:sys.modules.pop(name,None)
        else:sys.modules[name]=old
    return m
def once(raw,a,b):
    need(raw.count(a)==1,"exact signed build transform anchor");return raw.replace(a,b,1)
def inputs(repo,*,derived=False):
    repo=Path(repo).resolve()
    need(git(repo,"rev-parse",FREEZE+"^{tree}").decode().strip()==TREE,"exact signed build freeze tree")
    git(repo,"merge-base","--is-ancestor",FREEZE,"HEAD")
    rows={}
    for n,h in PINS.items():
        p=repo/DIR/n;need(p.is_file() and p.resolve()==p,"exact source path")
        raw=p.read_bytes();need(sha(raw)==h and raw==git(repo,"show",FREEZE+":"+DIR+"/"+n)==git(repo,"show","HEAD:"+DIR+"/"+n),"exact source pin")
        rows[n]=raw
    s=module(rows["scope.py"],repo/DIR/"scope.py","cover_signed_receipt_scope")
    old=sys.modules.get("scope");sys.modules["scope"]=s
    try:
        raw=derive(rows["build.py"]) if derived else rows["build.py"]
        b=module(raw,repo/DIR/"build.py","cover_signed_receipt_build")
    finally:
        if old is None:sys.modules.pop("scope",None)
        else:sys.modules["scope"]=old
    return s,b
def derive(raw):
    need(sha(raw)==PINS["build.py"],"exact frozen builder")
    raw=once(raw,b"signature_seconds,audit_reserve,transfer_reserve):\n",b"signature_seconds,audit_reserve,transfer_reserve,trace,stream):\n")
    raw=once(raw,b"env=owned._env(work);ledger=[]",b"env=owned._env(work);ledger=trace")
    old=b"""        (name,seconds,argv,cwd),cutoff=clock.next(label,time.monotonic())
        a,b=owned._run(argv,cwd,env,timeout=seconds,stage_deadline=cutoff,stdout_cap=STREAM,stderr_cap=STREAM)
        ledger.append(dict(label=name,stdoutSHA256=s.sha(a),stderrSHA256=s.sha(b),status=0))
        return a,b
"""
    new=b"""        start=time.monotonic()
        (name,seconds,argv,cwd),cutoff=clock.next(label,start)
        row=dict(label=name,start=start,cap=seconds,cutoff=cutoff,argv=list(argv),cwd=str(cwd))
        ledger.append(row)
        try:
            a,b=owned._run(argv,cwd,env,timeout=seconds,stage_deadline=cutoff,stdout_cap=STREAM,stderr_cap=STREAM)
            row.update(end=time.monotonic(),status='ok',stdout=stream(a),stderr=stream(b))
            return a,b
        except Exception as exc:
            row.update(end=time.monotonic(),status='error',error=type(exc).__name__)
            raise
"""
    out=once(raw,old,new);need(sha(out)==DERIVED_SHA,"exact instrumented builder postimage");return out
def stream(raw):
    need(type(raw) is bytes and len(raw)<=STREAM,"bounded private command stream")
    tail=raw[-TAIL:]
    return dict(bytes=len(raw),sha256=sha(raw),tail=base64.b64encode(tail).decode("ascii"),tailSHA256=sha(tail))
def replay_stream(v):
    need(type(v) is dict and set(v)=={"bytes","sha256","tail","tailSHA256"},"stream schema")
    n=v["bytes"];need(type(n) is int and 0<=n<=STREAM and all(type(v[k]) is str and re.fullmatch("[a-f0-9]{64}",v[k]) for k in ("sha256","tailSHA256")),"stream bound")
    size=min(n,TAIL);need(type(v["tail"]) is str and len(v["tail"])==4*((size+2)//3),"bounded tail")
    raw=base64.b64decode(v["tail"],validate=True)
    need(len(raw)==size and sha(raw)==v["tailSHA256"] and (n!=size or sha(raw)==v["sha256"]),"stream digest")
    return raw if n==size else None
def digest(x):return type(x) is str and re.fullmatch("[a-f0-9]{64}",x) is not None
def clock(x):
    need(type(x) in (int,float) and math.isfinite(x) and x>=0,"finite monotonic clock");return x
def prep_plan(repo,scratch):
    root=scratch/"build-source";archive=scratch/"xcodegen.zip"
    worker=Path(repo)/"ci/duo-cover-signed-receipt-draft/sender.py"
    return [
      ("prepare-source",PREPARE,[sys.executable,"-I","-B",str(worker),"prepare","--repo",str(repo),"--out",str(root)],scratch),
      ("fetch-generator",FETCH,["/usr/bin/curl","--fail","--silent","--location","--proto","=https","--proto-redir","=https","--max-time","90","--max-filesize","60000000","https://github.com/yonaskolb/XcodeGen/releases/download/2.46.0/xcodegen.zip","-o",str(archive)],scratch)]
def paths(scratch):
    return scratch/"build-source",scratch/"build-work",scratch/"xcodegen.zip",scratch/"build-work/derived"
def full_plan(s,b,repo,scratch,python=None,actual_repo=None):
    root,work,archive,derived=paths(scratch);prior=s.load(repo,list(s.PINS)[1])
    prep=prep_plan(actual_repo if actual_repo is not None else repo,scratch)
    if python is not None:prep[0][2][0]=python # actual sender interpreter is recorded; path validated by receiver
    return prep+b.commands(root,work,archive,derived,SIGNATURE)+b.audit_commands(prior,derived,SIGNATURE)

def tracked(repo,commit):
    folder=Path(repo).resolve()/"ci/duo-cover-signed-receipt-draft"
    need(Path(__file__).resolve().parent==folder,"exact tracked receipt execution")
    for name in ("contract.py","sender.py","receipt.py"):
        p=folder/name;need(p.is_file() and p.resolve()==p and p.read_bytes()==git(repo,"show",commit+":ci/duo-cover-signed-receipt-draft/"+name),"actual activation receipt source")
