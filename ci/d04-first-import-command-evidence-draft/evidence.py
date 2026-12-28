"""Private in-memory D04 command capture and bounded independent shape replay.

No CLI, device calls on import, publication, or receipt. Raw stream records
are private; callers must not log/print them.
"""
import base64,hashlib,json,math,re,time,uuid
from pathlib import PurePosixPath

APP="com.jin.duoreader";RUNNER=APP+".uitests.xctrunner";DONOR="com.jin.orbitcourier"
BUNDLES={APP:("DuoReader.app","DuoReader"),RUNNER:("DuoReaderUITests-Runner.app","DuoReaderUITests-Runner"),DONOR:("OrbitCourier.app","OrbitCourier")}
TYPE="com.apple.CoreSimulator.SimDeviceType.iPhone-17";RUNTIME="com.apple.CoreSimulator.SimRuntime.iOS-27-3"
MAX_ROWS=128;MAX_TOTAL=128<<20;MAX_ROW=1536<<10
STDOUT_CAP=1<<20;STDERR_CAP=64<<10
ZERO="0"*64
FORMAT="D04-FIRST-COMMAND-1"
CASES={"missing":"DuoReaderUITests/D04FirstImportFilesTests/testFirstImportAbsentTXT",
       "healthy":"DuoReaderUITests/D04FirstImportFilesTests/testExactOrphanTXT",
       "corrupt":"DuoReaderUITests/D04FirstImportFilesTests/testCorruptOrphanTXT"}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def unique(pairs):
    d={}
    for k,v in pairs:need(k not in d,"duplicate command evidence key");d[k]=v
    return d
def parse(raw):
    return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite evidence")))
def finite(v):return type(v) in (float,int) and math.isfinite(v)
def uuid_ok(s,upper=False):
    try:return type(s) is str and str(uuid.UUID(s)).upper()==s.upper() and (not upper or s==s.upper())
    except (ValueError,AttributeError):return False
def path_ok(p):
    if type(p) is not str or not 0<len(p.encode())<=4096 or any(x in p for x in ("\0","\n","\r")):return False
    q=PurePosixPath(p)
    return q.is_absolute() and str(q)==p and ".." not in q.parts and not p.startswith("//")
def b64(v):
    return base64.b64encode(v).decode("ascii")
def unb64(s,cap):
    need(type(s) is str and len(s)<=((cap+2)//3)*4,"bounded raw command stream")
    try:raw=base64.b64decode(s,validate=True)
    except (ValueError,TypeError):raise ValueError("invalid command stream encoding") from None
    need(len(raw)<=cap and b64(raw)==s,"noncanonical or excessive command bytes");return raw
def stdout_text(raw):return raw.decode("utf-8","strict").strip()

class Scope:
    """Only exact command shapes of the frozen D04 Native adapter."""
    def __init__(self,name,probe,case):
        need(type(name) is str and name.startswith("DuoD04First-") and uuid_ok(name[len("DuoD04First-"):]),"exact D04 lease name")
        need(path_ok(probe) and PurePosixPath(probe).name=="d04-first-process-probe","exact private probe path")
        need(type(case) is str and case in CASES.values(),"exact one case binding")
        self.name=name;self.probe=probe;self.case=case;self.attempted=False;self.created=None
        self.app_paths={};self.has_inventory=False;self.shutdown_attempted=False;self.delete_attempted=False;self.failed=False
    def allow(self,args,maximum):
        need(type(args) in (tuple,list) and all(type(a) is str and 0<len(a.encode())<=4096 and not any(c in a for c in ("\0","\n","\r")) for a in args),"bounded exact argv")
        a=tuple(args)
        if a==("xcrun","simctl","list","devices","-j"):
            need(maximum==5,"inventory cap");return "inventory"
        if a==("xcrun","simctl","create",self.name,TYPE,RUNTIME):
            need(maximum==90 and self.has_inventory and not self.attempted and not self.failed,"one owned create after inventory");return "create"
        need(self.created is not None and not self.delete_attempted,"no other command before owned create or after delete")
        u=self.created
        for k in ("shutdown","delete"):
            if a==("xcrun","simctl",k,u):
                need(maximum==90 and (k!="shutdown" or not self.shutdown_attempted),"cleanup cap or duplicate shutdown");return k
        need(not self.shutdown_attempted and not self.failed,"no app/process query after shutdown or failed helper")
        if len(a)==5 and a[:4]==("xcrun","simctl","getenv",u) and a[4] in ("SIMULATOR_RUNTIME_VERSION","SIMULATOR_MODEL_IDENTIFIER"):
            need(maximum==5,"runtime/model cap");return "getenv"
        if len(a)==6 and a[:4]==("xcrun","simctl","get_app_container",u) and a[4] in BUNDLES and a[5] in ("app","data"):
            need(maximum==5,"container cap");return "container"
        if len(a)==3 and a[0]==self.probe and re.fullmatch("[1-9][0-9]{0,9}",a[1]) and int(a[1])<=2147483647:
            need(maximum==2 and a[2] in self.app_paths.values(),"exact previously returned D04 app executable")
            return "probe"
        raise ValueError("command outside D04 Native authority")
    def note(self,kind,a,status,rc,stdout):
        # Scope evolution follows *observed* command result, not a guess.
        if kind=="create":self.attempted=True
        if kind=="shutdown":self.shutdown_attempted=True
        if kind=="delete":self.delete_attempted=True
        if status!="completed" or rc!=0:self.failed=True;return
        try:v=stdout_text(stdout)
        except UnicodeDecodeError:self.failed=True;return
        if kind=="inventory":
            try:
                x=parse(stdout);d=x["devices"];self.has_inventory=(type(d) is dict and all(type(v) is list and all(type(r) is dict for r in v) for v in d.values()))
            except (ValueError,TypeError,KeyError):self.has_inventory=False
            if not self.has_inventory:self.failed=True
        elif kind=="create":
            if uuid_ok(v,True):self.created=v
            else:self.failed=True
        elif kind=="container" and a[5]=="app":
            b=a[4];app,exe=BUNDLES[b]
            self.app_paths.pop(b,None)
            if path_ok(v):
                q=PurePosixPath(v)
                tail=(self.created,"data","Containers","Bundle","Application",q.parent.name,app)
                if q.parts[-7:]==tail and uuid_ok(q.parent.name):
                    self.app_paths[b]=str(q/exe)
            if b not in self.app_paths:self.failed=True

def status_of(exc,collector):
    if isinstance(exc,collector.AdmissionError):return "admission-rejected"
    if isinstance(exc,collector.CommandTimeout):return "timeout-reaped"
    if isinstance(exc,collector.UnreapedChild):return "reap-unconfirmed"
    if isinstance(exc,collector.OutputLimit):return "overflow"
    if isinstance(exc,OSError):return "os-error"
    return "interrupted-or-error"
STATUSES={"completed","admission-rejected","timeout-reaped","reap-unconfirmed","overflow","os-error","interrupted-or-error"}

class Ledger:
    def __init__(self,lease,probe,case,collector):
        self.lease=lease;self.scope=Scope(lease.name,probe,case);self._collector=collector
        self._raw=[];self._size=0;self._tail=ZERO
    def command(self,args,deadline,maximum=5):
        kind=self.scope.allow(args,maximum)
        # The active exact Native lease must independently authorize its UUID.
        if kind=="create":need(self.lease.issued and self.lease.udid is None,"actual create in progress")
        elif kind!="inventory":
            need(self.lease.issued and self.lease.udid==self.scope.created,"actual same lease UUID")
        need(len(self._raw)<MAX_ROWS and self._size+MAX_ROW<=MAX_TOTAL,"private command evidence reserve")
        need(finite(deadline) and type(maximum) is int,"exact command deadline/maximum")
        a=tuple(args);m0=time.monotonic();w0=time.time()
        def add(status,rc,stdout,stderr):
            m1=time.monotonic();w1=time.time()
            need(type(stdout) is type(stderr) is bytes and len(stdout)<=STDOUT_CAP and len(stderr)<=STDERR_CAP,"exact completed raw command bounds")
            r=dict(schema=FORMAT,index=len(self._raw),previousSHA256=self._tail,leaseName=self.scope.name,case=self.scope.case,argv=list(a),maximum=maximum,
                   deadline=deadline,monotonicStart=m0,monotonicEnd=m1,epochStart=w0,epochEnd=w1,
                   status=status,returnCode=rc,stdout=b64(stdout),stderr=b64(stderr))
            raw=canon(r);need(len(raw)<=MAX_ROW and self._size+len(raw)<=MAX_TOTAL,"private command record bound")
            self._raw.append(raw);self._size+=len(raw);self._tail=sha(raw)
            self.scope.note(kind,a,status,rc,stdout)
        try:p=self._collector.collect(a,deadline,maximum)
        except BaseException as exc:
            # No partial stream is supplied by collector on errors; do not
            # fabricate it. Keep failure-only disposition.
            add(status_of(exc,self._collector),None,b"",b"")
            raise
        add("completed",p.returncode,p.stdout,p.stderr)
        need(p.returncode==0,"actual native command failed/bound")
        return stdout_text(p.stdout)
    def private_records(self):
        """Explicit private memory handoff; never print/put in public logs."""
        return tuple(self._raw),self._tail

def replay(records,expected_tail,name,probe,case):
    """Offline bounded command chain shape replay; no authority/native claims."""
    need(type(records) in (tuple,list) and 0<len(records)<=MAX_ROWS and type(expected_tail) is str and re.fullmatch("[0-9a-f]{64}",expected_tail),"exact private command chain")
    scope=Scope(name,probe,case);previous=ZERO;total=0;last=None;failures=0
    keys={"schema","index","previousSHA256","leaseName","case","argv","maximum","deadline","monotonicStart","monotonicEnd","epochStart","epochEnd","status","returnCode","stdout","stderr"}
    for i,raw in enumerate(records):
        need(type(raw) is bytes and 0<len(raw)<=MAX_ROW,"private record bound");total+=len(raw);need(total<=MAX_TOTAL,"aggregate private record bound")
        obj=parse(raw)
        need(type(obj) is dict and set(obj)==keys and canon(obj)==raw and obj["schema"]==FORMAT and type(obj["index"]) is int and obj["index"]==i and obj["previousSHA256"]==previous and obj["leaseName"]==name and obj["case"]==case,"exact immutable command record")
        a=obj["argv"];maximum=obj["maximum"]
        need(type(a) is list and type(maximum) is int,"exact command record argv and cap");kind=scope.allow(a,maximum)
        m0,m1,w0,w1,d=(obj[k] for k in ("monotonicStart","monotonicEnd","epochStart","epochEnd","deadline"))
        need(all(finite(x) for x in (m0,m1,w0,w1,d)) and 0<=m0<=m1 and 0<w0<=w1 and (last is None or last<=m0),"ordered actual command clocks")
        status=obj["status"];rc=obj["returnCode"];stdout=unb64(obj["stdout"],STDOUT_CAP);stderr=unb64(obj["stderr"],STDERR_CAP)
        need(type(status) is str and status in STATUSES,"exact command disposition")
        if status=="completed":
            need(type(rc) is int and -255<=rc<=255 and d-m0>=maximum+2 and m1<=d,"completed command reserve")
            if rc!=0:failures+=1
            else:
                try:stdout_text(stdout)
                except UnicodeDecodeError:failures+=1
        else:
            need(rc is None and not stdout and not stderr,"failure-only no fabricated completed stream");failures+=1
        scope.note(kind,a,status,rc,stdout);previous=sha(raw);last=m1
    need(previous==expected_tail,"private command tail mismatch")
    return dict(scope="command-record-shape-only",count=len(records),failureRecords=failures,nativeAccepted=False,receiptCreated=False)
