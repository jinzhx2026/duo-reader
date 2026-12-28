"""D04 case-local capture and private in-memory combined semantic envelope."""
import hashlib,json,subprocess as sp,types
from pathlib import Path
FREEZE="f558061531d313fc4d68609f8481af46d045246b"
TREE="ef7ec9e056a950d3ef2fc667c936f489d4457d5b"
CMD="ci/d04-first-import-command-evidence-draft/"
STATE="ci/d04-first-import-state-replay-draft/"
SEM="ci/d04-first-import-semantic-replay-draft/"
PINS={CMD+"evidence.py":"02eb35c8ce95c0977b865db309b27580450321d7f32903883a483b1279781d07",
      CMD+"source.py":"49a2023d0c7ca993bab68a604e4c1eb5570de0051fa31773c65d635bf4a27100",
      STATE+"state_replay.py":"0d7bb789aed2ee269a8a278d2bace7c082c9ffafccb1a93dd09fce43d3bb59b9",
      SEM+"replay.py":"edaa08591ed6c01685f2c61b37f18874dc5c414e733c61b60861ed0888da3a74"}
FORMAT="D04-FIRST-COMBINED-1"
MAP="ed562b493a6b163adf1488f4a3634179ccb848c07691b5e40a8dc53907ac8308"
HOST_CAPTURE="fbc4f84021b014f20cc55227f0b667312c80ca60b4bff167ea7e0a18a176e427"
MAX_TOTAL=(128+40)<<20
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def git(repo,*a):return sp.check_output(["git","--no-replace-objects","-C",str(repo),*a],timeout=120)
def exact(repo,n):
    p=repo/n;b=p.read_bytes()
    need(p.resolve()==p and p.stat().st_nlink==1 and sha(b)==PINS[n] and b==git(repo,"show",FREEZE+":"+n)==git(repo,"show","HEAD:"+n),"exact combined source pin")
    return b
def module(b,p,n,inject=None):
    m=types.ModuleType(n);m.__file__=str(p)
    if inject:m.__dict__.update(inject)
    exec(compile(b,str(p),"exec"),m.__dict__);return m
def load(repo):
    repo=Path(repo).resolve()
    need(git(repo,"rev-parse",FREEZE+"^{tree}").decode().strip()==TREE,"exact state replay freeze")
    git(repo,"merge-base","--is-ancestor",FREEZE,"HEAD")
    mods={}
    for p in PINS:
        b=exact(repo,p);inject=None
        if p==CMD+"source.py":
            a=b"import evidence as e\n";need(b.count(a)==1,"exact private source anchor")
            b=b.replace(a,b"# exact combined evidence injection\n",1);inject=dict(e=mods[CMD+"evidence.py"])
        mods[p]=module(b,repo/p,"d04_combined_"+str(len(mods)),inject)
    return repo,mods[CMD+"evidence.py"],mods[CMD+"source.py"],mods[STATE+"state_replay.py"],mods[SEM+"replay.py"]
def identities(s,m,x):
    need(type(x) is dict and set(x)==m.KEYS|{"hostCaptureSHA256"} and x["hostCaptureSHA256"]==HOST_CAPTURE,"exact externally expected combined identity")
    need(all(type(x[k]) is str and 0<len(x[k].encode())<=4096 for k in set(x)-{"createdEpoch","since","binaries"}),"bounded combined identity fields")
    need(m.finite(x["createdEpoch"]) and m.finite(x["since"]) and 0<x["createdEpoch"]<=x["since"],"combined identity clock")
    need(type(x["binaries"]) is dict and set(x["binaries"])=={"com.jin.duoreader","com.jin.duoreader.uitests.xctrunner","com.jin.orbitcourier"} and all(m.digest(v) for v in x["binaries"].values()) and m.digest(x["pluginSHA256"]) and m.digest(x["probeSHA256"]),"bounded combined artifact identity")
    need(len(canon(x))<=16<<10,"combined identity byte cap")
    cmd={k:x[k] for k in m.KEYS}
    state={k:x[k] for k in ("kind","case","leaseName","udid","since","sourceCommit","sourceMapSHA256","hostCaptureSHA256")}
    need(x["sourceMapSHA256"]==MAP and s.NEW_HOST==HOST_CAPTURE,"exact source map/capture postimage")
    return cmd,state

class Context:
    """One future actual owned case; constructor loads source only."""
    def __init__(self,repo,kind,probe):
        repo,e,p,s,m=load(repo)
        self.repo=repo;self.e=e;self.s=s;self.m=m
        q=p.Context(repo,kind,probe);self._q=q
        se,c,_,raw=s.load(repo);need(sha(raw)==HOST_CAPTURE,"exact capture source")
        # Prior per-case source proxy has the actual same Native class/lease
        # and command ledger. Inject into only the new isolated Host module.
        self._h=s.module(raw,repo/"ci/d04-first-import-host-draft/host.py","d04_combined_capture_host",dict(s=q._host.s))
        self._se=se;self._c=c;q._host=self._h
        self.lease=q.lease;self.case=q.case;self.kind=q.kind;self.probe=q.probe;self._active=None
    def host(self,binaries,plugin,probe_sha,since,deadline):
        need(self._active is None,"single versioned actual Host")
        self._active=self._q.host(binaries,plugin,probe_sha,since,deadline)
        need(type(self._active) is self._h.Host,"exact versioned Host type")
        return self._active
    def private_envelope(self,expected,*,include_cleanup):
        cmd,st=identities(self.s,self.m,expected);h=self._active
        need(h is not None and type(h) is self._h.Host,"actual completed versioned Host required")
        n=h.native
        need((self.kind,self.case,self.lease.name,self.lease.udid,self.lease.created_epoch,h.since,self.probe)==
             (cmd["kind"],cmd["case"],cmd["leaseName"],cmd["udid"],cmd["createdEpoch"],cmd["since"],cmd["probePath"]),"actual context identity mismatch")
        need(n.lease is self.lease and n.binaries==cmd["binaries"] and n.plugin==cmd["pluginSHA256"] and n.probe_sha==cmd["probeSHA256"] and str(n.probe)==self.probe,"actual context artifact identity mismatch")
        raw=self.s.capture(self._se,self._c,self._h,st,h);records,tail=self._q.private_records()
        env=envelope(self.e,self.s,self.m,expected,records,tail,raw,include_cleanup)
        # Explicit validation before handing the private immutable record bytes
        # back; not a receipt or native proof.
        result=validate(self.repo,env,expected,include_cleanup=include_cleanup)
        return env,result

def manifest(expected,tail,count,state_hash,cleanup):
    return dict(schema=FORMAT,identity=expected,commandTail=tail,commandCount=count,stateSHA256=state_hash,includeCleanup=cleanup)
def envelope(e,s,m,expected,records,tail,state_raw,cleanup):
    identities(s,m,expected);need(type(cleanup) is bool,"explicit combined scope")
    need(type(records) in (tuple,list) and 0<len(records)<=e.MAX_ROWS and all(type(b) is bytes and 0<len(b)<=e.MAX_ROW for b in records),"bounded command records")
    need(sum(map(len,records))<=e.MAX_TOTAL and type(state_raw) is bytes and 0<len(state_raw)<=s.MAX and sum(map(len,records))+len(state_raw)<=MAX_TOTAL,"bounded private memory envelope")
    need(type(tail) is str and len(tail)==64 and tail==e.sha(records[-1]),"exact private command tail")
    # Identity canonical copy prevents caller's later mutable dict alias.
    x=json.loads(canon(expected));meta=manifest(x,tail,len(records),sha(state_raw),cleanup)
    return dict(manifest=meta,manifestSHA256=sha(canon(meta)),commandRecords=tuple(records),stateBytes=state_raw)

def checked(e,s,m,env,expected,cleanup):
    need(type(env) is dict and set(env)=={"manifest","manifestSHA256","commandRecords","stateBytes"},"exact combined memory schema")
    rows=env["commandRecords"];raw=env["stateBytes"];meta=env["manifest"]
    need(type(meta) is dict and set(meta)=={"schema","identity","commandTail","commandCount","stateSHA256","includeCleanup"},"exact combined manifest schema")
    identities(s,m,meta["identity"])
    need(type(meta["schema"]) is str and type(meta["includeCleanup"]) is bool and type(meta["commandCount"]) is int and type(meta["stateSHA256"]) is str and len(meta["stateSHA256"])==64,"exact combined manifest field types")
    rebuilt=envelope(e,s,m,expected,rows,meta["commandTail"],raw,cleanup)
    need(type(rows) is tuple and canon(meta)==canon(rebuilt["manifest"]) and env["manifestSHA256"]==rebuilt["manifestSHA256"],"combined state/command identity binding")
    return rows,meta["commandTail"],raw

def cross_bind(e,s,records,state_raw,expected_state):
    """After both independent semantic replays; no new source/command queries."""
    obj=e.parse(state_raw);need(obj["identity"]==expected_state,"same recorded state identity")
    need(len(records)>=69,"missing complete authority trajectory")
    b,after=obj["before"],obj["after"]
    phases=(b,b,b,after,after);prev_end=None;before_last=None
    for i,phase in enumerate(phases):
        start=19+10*i;rows=[e.parse(z) for z in records[start:start+10]]
        need(len(rows)==10,"missing exact authority round")
        q=e.parse(s.unblob(phase["request"]["bytes"],2048));at=float(q["epoch"]);timing=phase["ackTiming"]
        need(all(z["deadline"]==timing["deadline"] and z["epochStart"]>=at-1 and z["epochEnd"]<=timing["epoch"] and z["monotonicEnd"]<=timing["monotonic"] for z in rows),"recorded authority round outside matching ACK/request clock")
        need(prev_end is None or prev_end<=rows[0]["monotonicStart"],"recorded authority round order")
        if i==2:before_last=rows[-1]["monotonicEnd"]
        if i==3:need(before_last<=b["ackTiming"]["monotonic"]<=rows[0]["monotonicStart"],"recorded before ACK crosses after authority round")
        prev_end=rows[-1]["monotonicEnd"]
        for z,bundle in zip(rows[-3:],(e.RUNNER,e.APP,e.DONOR)):
            p=e.parse(e.unb64(z["stdout"],e.STDOUT_CAP));a=phase["pids"][bundle]
            need([p["pid"],p["startSec"],p["startUsec"]]==a,"recorded kernel PID/start does not match state tuple")
    return dict(authorityRoundsCrossBound=5,kernelTuplesCrossBound=15,recordedACKWindowsCrossBound=2)

def validate(repo,env,expected,*,include_cleanup):
    repo,e,_,s,m=load(repo);cmd,st=identities(s,m,expected)
    rows,tail,raw=checked(e,s,m,env,expected,include_cleanup)
    commands=m.replay(repo,rows,tail,cmd,include_cleanup=include_cleanup)
    states=s.replay(repo,raw,st)
    cross=cross_bind(e,s,rows,raw,st)
    return dict(scope="combined-recorded-command-state-semantics-only",case=expected["case"],
        commandCount=commands["recordCount"],cleanupCommandScope=commands["cleanupCommandScope"],
        sourceSHA256=states["sourceSHA256"],**cross,actualFilesystemReplayed=False,
        actualKernelAuthorityReplayed=False,actualACKAuthorityReplayed=False,actualXCTestReplayed=False,
        originalMediaReplayed=False,visualReview="not-evaluated",nativeAccepted=False,receiptCreated=False)
