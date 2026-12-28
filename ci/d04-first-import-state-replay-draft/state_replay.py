"""D04 recorded state schema/capture delta; no native calls or filesystem reads of records."""
import base64,hashlib,json,math,re,subprocess as sp,types
from pathlib import Path

FREEZE="f431a838ce654f181d3725902a3653be1ffb1e44"
TREE="018dcbe5bd80ebd69d77b2c241b7540ffd864d1c"
DIR="ci/d04-first-import-command-evidence-draft/"
PINS={DIR+"evidence.py":"02eb35c8ce95c0977b865db309b27580450321d7f32903883a483b1279781d07",
      DIR+"source.py":"49a2023d0c7ca993bab68a604e4c1eb5570de0051fa31773c65d635bf4a27100"}
OLD_HOST="a89d7cb581995a3451a7bc1b2c92f88f328e68c056cf656e512cc68f835b58fb"
NEW_HOST="fbc4f84021b014f20cc55227f0b667312c80ca60b4bff167ea7e0a18a176e427"
MAP="ed562b493a6b163adf1488f4a3634179ccb848c07691b5e40a8dc53907ac8308"
FORMAT="D04-FIRST-STATE-1";MAX=40<<20
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def finite(x):return type(x) in (float,int) and math.isfinite(x)
def git(repo,*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120)
def exact(repo,p):
    f=repo/p;b=f.read_bytes();need(f.resolve()==f and f.stat().st_nlink==1 and sha(b)==PINS[p] and b==git(repo,"show",FREEZE+":"+p)==git(repo,"show","HEAD:"+p),"exact state source pin")
    return b
def module(b,p,n,inject=None):
    m=types.ModuleType(n);m.__file__=str(p)
    if inject:m.__dict__.update(inject)
    exec(compile(b,str(p),"exec"),m.__dict__);return m
def once(b,a,z):
    need(b.count(a)==1,"exact capture anchor");return b.replace(a,z,1)
def derive(b):
    need(sha(b)==OLD_HOST,"exact previous isolated Host")
    b=once(b,b"self.fresh=False;self.token=None;self.phase=0;self.evidence=[]",
        b"self.fresh=False;self.token=None;self.phase=0;self.evidence=[];self.preflight_evidence=None;self.ack_timing={}")
    b=once(b,b"        self.fresh=True\n",b"        self.preflight_evidence=state\n        self.fresh=True\n")
    b=once(b,b'        s.need(ack[0]==nonce and time.monotonic()<deadline,"actual ACK bytes/cutoff")\n        return ack',
        b'        s.need(ack[0]==nonce and time.monotonic()<deadline,"actual ACK bytes/cutoff")\n'
        b'        observed_mono=time.monotonic();observed_epoch=time.time()\n'
        b'        s.need(phase not in self.ack_timing and observed_mono<deadline and time.monotonic()<deadline,"actual recorded ACK cutoff")\n'
        b'        self.ack_timing[phase]=dict(monotonic=observed_mono,epoch=observed_epoch,deadline=deadline)\n        return ack')
    return b
def load(repo):
    repo=Path(repo).resolve()
    need(git(repo,"rev-parse",FREEZE+"^{tree}").decode().strip()==TREE,"exact state source freeze");git(repo,"merge-base","--is-ancestor",FREEZE,"HEAD")
    e=module(exact(repo,DIR+"evidence.py"),repo/(DIR+"evidence.py"),"d04_state_evidence")
    b=exact(repo,DIR+"source.py");b=once(b,b"import evidence as e\n",b"# exact private state evidence injection\n")
    s=module(b,repo/(DIR+"source.py"),"d04_state_source",dict(e=e));old,_,_,host=s.wired(repo)
    out=derive(host);need(sha(out)==NEW_HOST,"exact new capture postimage")
    c=old.load_module(old.exact(repo,old.CONTRACT),repo/old.CONTRACT,"d04_state_contract")
    # Pure validators are defined on Host module; no object or native command.
    h=module(out,repo/"ci/d04-first-import-host-draft/host.py","d04_state_host",dict(s=old))
    return e,c,h,out
def blob(raw,cap):
    need(type(raw) is bytes and 0<len(raw)<=cap,"bounded actual recorded bytes")
    return base64.b64encode(raw).decode("ascii")
def unblob(v,cap):
    need(type(v) is str and 0<len(v)<=((cap+2)//3)*4,"bounded state bytes encoding")
    try:raw=base64.b64decode(v,validate=True)
    except (ValueError,TypeError):raise ValueError("invalid state bytes encoding") from None
    need(blob(raw,cap)==v,"noncanonical recorded bytes");return raw
def file(c,pair,cap):
    need(type(pair) in (tuple,list) and len(pair)==2,"actual raw file and stamp")
    raw,stamp=pair;c.item(dict(bytes=raw,stamp=stamp))
    return dict(bytes=blob(raw,cap),stamp=list(stamp))
def unfile(c,v,cap):
    need(type(v) is dict and set(v)=={"bytes","stamp"} and type(v["stamp"]) is list,"exact recorded file schema")
    raw=unblob(v["bytes"],cap);stamp=tuple(v["stamp"]);c.item(dict(bytes=raw,stamp=stamp));return raw,stamp
def state(c,x,decode=False):
    need(type(x) is dict and set(x)=={"catalog","prefs","originals","incoming"},"exact state snapshot schema")
    f=unblob if decode else blob
    result={n:None if x[n] is None else f(x[n],lim) for n,lim in (("catalog",2<<20),("prefs",4<<20))}
    for k in ("originals","incoming"):
        d=x[k];need(type(d) is dict and len(d)<=1,"bounded source inventory");out={}
        for n,v in d.items():
            need(type(n) is str and 0<len(n.encode())<=256 and "/" not in n and "\0" not in n,"bounded original leaf")
            if decode:
                raw,stamp=unfile(c,v,len(c.PAYLOAD));out[n]=dict(bytes=raw,stamp=stamp)
            else:
                need(type(v) is dict and set(v)=={"bytes","stamp"},"exact original item");out[n]=file(c,(v["bytes"],v["stamp"]),len(c.PAYLOAD))
        result[k]=out
    c.snapshot(result if decode else x);return result
def fresh(c,x):
    cat=c.snapshot(x);need((cat is None or cat["volumes"]==[]) and not x["originals"] and not x["incoming"],"recorded fresh empty state")
def ids(e,v,since):
    need(type(v) is dict and set(v)==set(e.BUNDLES),"exact recorded process tuple inventory")
    out={}
    for b,a in v.items():
        need(type(a) in (tuple,list) and len(a)==3 and all(type(z) is int for z in a) and 0<a[0]<=2147483647 and 0<a[1]<1<<64 and 0<=a[2]<1000000 and a[1]+a[2]/1e6>=since,"recorded process tuple")
        out[b]=tuple(a)
    need(len({a[0] for a in out.values()})==3,"distinct recorded processes");return out
def identity(e,c,x):
    need(type(x) is dict and set(x)=={"kind","case","leaseName","udid","since","sourceCommit","sourceMapSHA256","hostCaptureSHA256"},"exact expected state identity")
    need(type(x["kind"]) is str and x["kind"] in c.KINDS and x["case"]==c.CASES[x["kind"]],"exact selected state case")
    name=x["leaseName"];need(type(name) is str and name.startswith("DuoD04First-") and e.uuid_ok(name[len("DuoD04First-"):]) and e.uuid_ok(x["udid"],True),"exact expected lease identity")
    need(finite(x["since"]) and x["since"]>0 and type(x["sourceCommit"]) is str and re.fullmatch("[0-9a-f]{40}",x["sourceCommit"]) and x["sourceMapSHA256"]==MAP and x["hostCaptureSHA256"]==NEW_HOST,"exact state source identity")
    return x
def req(e,c,h,v,kind,phase,since):
    raw,stamp=unfile(c,v,2048);obj=c.parse(raw,2048);token=c.uid(obj.get("token"))
    parsed,pid,projected=h.request_v2(c,raw,kind,phase,token);t=c.epoch(parsed["epoch"])
    need(since<=t and abs(t-stamp[5]/1e9)<=5,"recorded request time/stamp")
    return token,raw,stamp,parsed,pid,projected
def callbacks(e,c,h,v,token,phase,since,end):
    events={"export","inventory"}|({"select"} if phase=="after-result" else set())
    need(type(v) is dict and set(v)==events,"exact recorded callback inventory")
    out={}
    for k,val in v.items():
        raw,stamp=unfile(c,val,2048);bundle=e.DONOR if k=="export" else e.APP
        obj,pid,projected=h.callback_v2(c,raw,k,bundle,token,since,end)
        need(abs(c.epoch(obj["epoch"])-stamp[5]/1e9)<=5,"recorded callback time/stamp")
        out[k]=(raw,stamp,obj,pid,projected)
    need(c.epoch(out["export"][2]["epoch"])<=c.epoch(out["inventory"][2]["epoch"]),"recorded export before inventory")
    return out
def processes(e,c,pids,q,cb):
    need(pids[e.RUNNER][0]==q[4] and pids[e.APP][0]==cb["inventory"][3] and pids[e.DONOR][0]==cb["export"][3],"recorded callback/request PID binding")
    for b,t in ((e.RUNNER,c.epoch(q[3]["epoch"])),(e.APP,c.epoch(cb["inventory"][2]["epoch"])),(e.DONOR,c.epoch(cb["export"][2]["epoch"]))):
        need(pids[b][1]+pids[b][2]/1e6<=t,"recorded event before process start")
    if "select" in cb:need(cb["select"][3]==pids[e.APP][0],"recorded selection process changed")
def ack(c,v,timing,q):
    raw,stamp=unfile(c,v,128);t=c.epoch(q[3]["epoch"])
    need(raw==q[3]["nonce"].encode(),"recorded exact nonce ACK")
    need(type(timing) is dict and set(timing)=={"monotonic","epoch","deadline"} and all(finite(z) for z in timing.values()),"recorded actual ACK clock required")
    m,w,d=(timing[k] for k in ("monotonic","epoch","deadline"))
    need(0<=m<d and -1<=w-t<65 and t-5<=stamp[5]/1e9<=w+1 and stamp[6]/1e9<=w+1,"recorded ACK time/cutoff")
    return m,w
def _phase(c,e,h,x,v,phase):
    need(type(v) is dict and set(v)=={"request","callbacks","pids","donor","ack","ackTiming"},"exact recorded phase schema")
    q=req(e,c,h,v["request"],x["kind"],phase,x["since"])
    cb=callbacks(e,c,h,v["callbacks"],q[0],phase,x["since"],c.epoch(q[3]["epoch"]))
    p=ids(e,v["pids"],x["since"]);processes(e,c,p,q,cb)
    donor=unfile(c,v["donor"],len(c.PAYLOAD));need(donor[0]==c.PAYLOAD,"exact recorded real-donor bytes")
    a=ack(c,v["ack"],v["ackTiming"],q)
    return q,cb,p,donor,a
def evaluate(e,c,h,raw,expected):
    x=identity(e,c,expected);need(type(raw) is bytes and 0<len(raw)<=MAX,"bounded private state record")
    obj=c.parse(raw,MAX);need(type(obj) is dict and set(obj)=={"schema","identity","preflight","baseline","armed","afterState","before","after"} and canon(obj)==raw and obj["schema"]==FORMAT and obj["identity"]==x,"exact canonical state record")
    pre,base,armed,after=(state(c,obj[k],True) for k in ("preflight","baseline","armed","afterState"))
    fresh(c,pre);fresh(c,base)
    q,b,p,d,a=_phase(c,e,h,x,obj["before"],"before-pick")
    z,v,pp,dd,aa=_phase(c,e,h,x,obj["after"],"after-result")
    need(q[0]==z[0] and p==pp and d==dd and all(b[k]==v[k] for k in b),"recorded immutable request/callback/donor prefix")
    need(a[0]<aa[0] and a[1]<=c.epoch(z[3]["epoch"])+1 and a[1]<=aa[1],"recorded ordered ACK observations")
    plan=c.before(x["kind"],d[0],base,q[5],b["export"][4],q[0],b["export"][3],x["since"])
    c.armed(plan,armed);result=c.after(plan,armed,after,dd[0],z[5],v["select"][4],v["select"][3])
    return plan,result,dict(scope="supplied-recorded-state-semantics-only",kind=x["kind"],sourceSHA256=result["sourceSHA256"],
        recordedSnapshotReplayed=True,recordedACKBytesReplayed=True,actualFilesystemReplayed=False,
        catalogPrefsStatStampsReplayed=False,preflightDirectoryInventoryReplayed=False,actualKernelAuthorityReplayed=False,actualACKAuthorityReplayed=False,priorACKRereadReplayed=False,
        actualXCTestReplayed=False,originalMediaReplayed=False,nativeAccepted=False,receiptCreated=False)
def phase_pack(c,v,timing,phase):
    keys={"req","cbs","pids","donor","ack"}|({"baseline","plan","armed"} if phase=="before-pick" else {"state","result"})
    need(type(v) is dict and set(v)==keys,"exact captured Host evidence fields")
    q=v["req"];need(type(q) is tuple and len(q)==7 and q[0]==("Documents","d04-first-import-"+q[1]),"exact captured request tuple")
    cb=v["cbs"];need(type(cb) is dict and all(type(z) is tuple and len(z)==5 for z in cb.values()),"exact captured callback tuples")
    return dict(request=file(c,(q[2],q[3]),2048),callbacks={k:file(c,(z[0],z[1]),2048) for k,z in cb.items()},
        pids={b:list(vv) for b,vv in v["pids"].items()},donor=file(c,v["donor"],len(c.PAYLOAD)),
        ack=file(c,v["ack"],128),ackTiming=timing)
def pack(e,c,h,expected,preflight,evidence,timing):
    x=identity(e,c,expected)
    need(type(evidence) is list and len(evidence)==2 and type(timing) is dict and set(timing)=={"before-pick","after-result"},"exact completed capture delta, no missing observations")
    before,after=evidence
    b=phase_pack(c,before,timing["before-pick"],"before-pick");a=phase_pack(c,after,timing["after-result"],"after-result")
    raw=canon(dict(schema=FORMAT,identity=x,preflight=state(c,preflight),baseline=state(c,before["baseline"]),
                   armed=state(c,before["armed"]),afterState=state(c,after["state"]),before=b,after=a))
    plan,result,_=evaluate(e,c,h,raw,x)
    need(plan==before["plan"] and result==after["result"],"captured derived state changed")
    # Redundant captured request/callback projections must equal actual raw parser output.
    for v,packed,phase in ((before,b,"before-pick"),(after,a,"after-result")):
        q,cb,_,_,_=_phase(c,e,h,x,packed,phase)
        need(v["req"][1:]==(q[0],q[1],q[2],q[3],q[4],q[5]) and v["cbs"]==cb,"captured raw projection changed")
    return raw

def replay(repo,raw,expected):
    repo=Path(repo).resolve();e,c,h,_=load(repo)
    need(expected["sourceCommit"]==git(repo,"rev-parse","HEAD").decode().strip(),"exact detached state source commit")
    return evaluate(e,c,h,raw,expected)[2]
def capture(e,c,h,expected,host):
    # Future explicitly isolated Host only. No additional device/file query.
    need(type(host) is h.Host and host.phase==2 and host.fresh,"actual completed versioned Host required")
    need((host.kind,host.case,host.since,host.native.lease.name,host.native.lease.udid)==
         (expected["kind"],expected["case"],expected["since"],expected["leaseName"],expected["udid"]),"recorded Host identity mismatch")
    return pack(e,c,h,expected,host.preflight_evidence,host.evidence,host.ack_timing)
