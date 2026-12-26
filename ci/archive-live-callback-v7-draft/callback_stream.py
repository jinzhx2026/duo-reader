"""Dormant actual D10 live unified-log collection; scope exact callbacks only."""
import base64,datetime as dt,hashlib,json,math,os,re,signal,stat,subprocess as sp,time,uuid
from pathlib import Path
SUBSYSTEM='com.jin.archive.probe';CATEGORY='callback';BUNDLE='com.jin.duoreader';DONOR='com.jin.orbitcourier'
PREDICATE='subsystem == "'+SUBSYSTEM+'" AND category == "'+CATEGORY+'"'
STDOUT='callback-stream.ndjson';STDERR='callback-stream.stderr';REPORT='callback-stream.json'
MAX_STREAM=256<<10;MAX_ERR=16<<10;MAX_REPORT=512<<10
STARTUP_NOTICE=b'getpwuid_r did not find a match for uid 501'

def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def unique(rows):
    d={}
    for k,v in rows:need(k not in d,'duplicate callback JSON key');d[k]=v
    return d
def digest(v):return type(v) is str and re.fullmatch(r'[0-9a-f]{64}',v) is not None
def number(v):need(type(v) in (int,float) and math.isfinite(v),'invalid callback time');return v
def stream_command(udid):return ['xcrun','simctl','spawn',udid,'log','stream','--style','ndjson','--level','default','--predicate',PREDICATE]
def preview(line):return repr(line[:128])+(' [truncated]' if len(line)>128 else '')
def header(line):
    # Exact filtering predicate only (log may uppercase AND or escape quotes).
    text=line.decode('utf-8');prefix='Filtering the log data using '
    if not text.startswith(prefix):return False
    actual=text[len(prefix):]
    if actual.startswith('"') and actual.endswith('"'):actual=actual[1:-1]
    actual=actual.replace('\\"','"')
    need(re.fullmatch(r'subsystem\s*==\s*"com\.jin\.archive\.probe"\s+(?i:AND)\s+category\s*==\s*"callback"',actual) is not None,'unexpected native stream filtering header '+preview(line))
    return True

def parse_stream(stdout,stderr,*,since,paths,complete=True,stopped=False):
    need(type(stdout) is bytes and len(stdout)<=MAX_STREAM and type(stderr) is bytes and len(stderr)<=MAX_ERR,'callback stream bound')
    need(type(paths) is dict and set(paths.values())=={BUNDLE,DONOR} and len(paths)==2,'exact callback process paths required')
    def lines(raw):
        if complete:need(not raw or raw.endswith(b'\n'),'incomplete callback line')
        return raw.splitlines() if raw.endswith(b'\n') else raw.split(b'\n')[:-1]
    need(type(stopped) is bool and (not stopped or complete),'controlled stop requires complete stream')
    ready=0;events=[];raw_records=[];notice=False;footer=False
    for line in lines(stderr):
        if not line:continue
        if line==STARTUP_NOTICE:
            need(not notice and ready==0,'duplicate or late native startup notice');notice=True;continue
        need(header(line),'unexpected native callback stream stderr '+preview(line));ready+=1
    for line in lines(stdout):
        if not line:continue
        need(not footer,'native callback data after terminal footer')
        if header(line):
            need(not events,'late callback readiness header');ready+=1;continue
        need(ready==1,'callback before actual stream readiness')
        try:r=json.loads(line,object_pairs_hook=unique)
        except (ValueError,TypeError) as exc:raise ValueError('unsupported actual callback line '+preview(line)) from exc
        if type(r) is dict and set(r)=={'count','finished'}:
            # Actual zero-event controlled stop emits this control row.
            # Success count semantics remain unobserved: do not interpret
            # count as callback count or substitute it for two actual rows.
            need(stopped and type(r['count']) is int and 0<=r['count']<=2**63-1
                 and type(r['finished']) is int and r['finished']==1,'unexpected/premature native stream footer')
            footer=True;continue
        need(type(r) is dict and r.get('subsystem')==SUBSYSTEM and r.get('category')==CATEGORY,'wrong actual callback subsystem/category '+preview(line))
        path=r.get('processImagePath');msg=r.get('eventMessage')
        need(type(path) is str and path in paths and type(msg) is str,'wrong actual callback process')
        need(type(r.get('processID')) is int and r['processID']>0,'missing actual callback process ID')
        fields=msg.split('|');need(len(fields)==4 and fields[0]=='D10','actual callback field schema')
        try:
            parsed=dt.datetime.fromisoformat(r['timestamp']);need(parsed.tzinfo is not None,'actual callback timestamp timezone');stamp=parsed.timestamp()
        except (KeyError,TypeError,ValueError):raise ValueError('invalid actual callback timestamp')
        need(number(stamp)>=since and (not events or stamp>=events[-1]['time']),'stale/out-of-order actual callback')
        event=dict(bundle=paths[path],event=fields[1],file=fields[2],digest=fields[3],time=stamp)
        expect=[(DONOR,'export'),(BUNDLE,'select')]
        need(len(events)<2 and (event['bundle'],event['event'])==expect[len(events)] and event['file']=='OrbitHarbor.txt','duplicate or unexpected actual callback')
        need(digest(event['digest']) if not events else event['digest']=='-','invalid actual callback digest')
        events.append(event);raw_records.append(dict(processPath=path,processID=r['processID'],time=stamp))
    need(ready<=1,'ambiguous native stream readiness')
    return ready==1,events,raw_records

def read_growing(path,root,limit,prior,identity):
    need(path.resolve()==path and path.is_relative_to(root),'unsafe stream output path')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and stat.S_IMODE(a.st_mode)==0o600 and (a.st_dev,a.st_ino)==identity and len(prior)<=a.st_size<=limit,'unsafe native stream file')
        b=f.read(a.st_size);z=os.fstat(f.fileno())
    need(len(b)==a.st_size and b.startswith(prior) and (a.st_dev,a.st_ino)==(z.st_dev,z.st_ino) and a.st_size<=z.st_size<=limit,'callback stream mutated')
    fin=path.lstat();need((a.st_dev,a.st_ino)==(fin.st_dev,fin.st_ino) and fin.st_size>=len(b),'callback stream replaced')
    return b

class LiveCallbacks:
    """One live native process; raw private files, no historical query or fake event."""
    def __init__(self,native,out):
        self.native=native;self.out=Path(out).resolve();need(self.out.is_dir() and self.out.stat().st_mode&0o077==0,'private callback output')
        self.paths=self.identities();self.since=number(native.since);self.proc=None;self.raw=b'';self.err=b'';self.readyAt=None;self.startAt=None;self.stopAt=None;self.stopRequestedAt=None;self.startupErr=None;self.file_ids={}
    def identities(self):return {str(self.native.app(b,'app')):b for b in (BUNDLE,DONOR)}
    def start(self):
        need(self.proc is None,'callback collector already started')
        for n in (STDOUT,STDERR,REPORT):need(not (self.out/n).exists() and not (self.out/n).is_symlink(),'stale callback output')
        def open_new(n):return os.fdopen(os.open(self.out/n,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb')
        self.startAt=time.time()
        with open_new(STDOUT) as stdout,open_new(STDERR) as stderr:
            for n,f in ((STDOUT,stdout),(STDERR,stderr)):
                st=os.fstat(f.fileno());self.file_ids[n]=(st.st_dev,st.st_ino)
            self.proc=sp.Popen(stream_command(self.native.udid),stdout=stdout,stderr=stderr,start_new_session=True,env=dict(os.environ,NSUnbufferedIO='YES',SIMCTL_CHILD_NSUnbufferedIO='YES'))
        deadline=time.monotonic()+10
        while time.monotonic()<deadline:
            self.guard();ready,events,_=self.capture(complete=False)
            if ready:
                need(not events,'preexisting actual callbacks');time.sleep(.25);self.guard()
                ready,events,_=self.capture(complete=True);need(ready and not events,'actual stream not quiet/ready')
                self.startupErr=self.err;self.readyAt=time.time();return
            time.sleep(.05)
        raise TimeoutError('actual callback stream readiness absent; stdout='+preview(self.raw)+' stderr='+preview(self.err))
    def guard(self):
        need(self.proc is not None and self.proc.poll() is None,'actual callback stream exited')
        for n,limit in ((STDOUT,MAX_STREAM),(STDERR,MAX_ERR)):
            st=(self.out/n).lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and (st.st_dev,st.st_ino)==self.file_ids[n] and st.st_size<=limit,'actual callback stream identity/bound')
    def capture(self,complete=True,stopped=False):
        self.raw=read_growing(self.out/STDOUT,self.out,MAX_STREAM,self.raw,self.file_ids[STDOUT]);self.err=read_growing(self.out/STDERR,self.out,MAX_ERR,self.err,self.file_ids[STDERR])
        need(self.startupErr is None or self.err==self.startupErr,'native callback stderr changed after startup')
        need(not stopped or (self.stopRequestedAt is not None and self.proc.poll() is not None),'no controlled native callback stop')
        # A currently appended partial NDJSON record prevents an ACK until
        # its full bytes are readable; never silently discard it.
        return parse_stream(self.raw,self.err,since=self.since,paths=self.paths,complete=complete,stopped=stopped)
    def callbacks(self):
        self.guard();need(self.readyAt is not None,'actual callback stream not ready')
        need(self.identities()==self.paths,'installed callback process changed')
        end=time.monotonic()+(5 if self.native.preflight_done else 1.5)
        while True:
            self.guard();ready,events,_=self.capture(complete=False)
            if (not self.raw or self.raw.endswith(b'\n')) and (not self.err or self.err.endswith(b'\n')):
                need(ready and all(e['time']>=self.readyAt for e in events),'actual callback stream readiness/time mismatch')
                if not self.native.preflight_done or len(events)==2:return events
            need(time.monotonic()<end,'incomplete/missing actual callback stream');time.sleep(.05)
    def terminate(self):
        if self.proc is None:return
        if self.proc.poll() is None:
            requested=time.time()
            try:os.killpg(self.proc.pid,signal.SIGINT)
            except ProcessLookupError:pass
            else:self.stopRequestedAt=requested
            try:self.proc.wait(timeout=10)
            except sp.TimeoutExpired:
                os.killpg(self.proc.pid,signal.SIGKILL);self.proc.wait(timeout=10);raise RuntimeError('callback stream forced kill')
    def finish(self,expected):
        self.guard();need(self.callbacks()==expected and len(expected)==2,'actual callback stream final mismatch')
        self.terminate();need(self.stopRequestedAt is not None and self.proc.returncode in (0,-signal.SIGINT,130),'actual callback controlled stop failure')
        self.stopAt=time.time();ready,events,records=self.capture(complete=True,stopped=True)
        need(ready and events==expected,'late/missing actual callbacks after stop')
        data=dict(version='D10-CALLBACK-STREAM-2',udid=self.native.udid,name=self.native.name,since=self.since,command=stream_command(self.native.udid),
                  collectorPID=self.proc.pid,startEpoch=self.startAt,readyEpoch=self.readyAt,stopRequestedEpoch=self.stopRequestedAt,stopEpoch=self.stopAt,exitCode=self.proc.returncode,startupStderrSHA256=sha(self.startupErr),
                  deviceRoot=str(self.native.root),paths=self.paths,binaries=self.native.binaries,stdout=blob(self.raw),stderr=blob(self.err),callbacks=events,records=records)
        raw=canonical(data);need(len(raw)<=MAX_REPORT,'callback report bound')
        fd=os.open(self.out/REPORT,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        return data

def blob(raw):return dict(size=len(raw),sha256=sha(raw),base64=base64.b64encode(raw).decode('ascii'))
def unblob(v,limit):
    need(type(v) is dict and set(v)=={'size','sha256','base64'} and type(v['size']) is int and 0<=v['size']<=limit and digest(v['sha256']) and type(v['base64']) is str and len(v['base64'])==4*((v['size']+2)//3),'raw callback stream schema')
    b=base64.b64decode(v['base64'],validate=True);need(blob(b)==v,'raw callback stream identity');return b

def verify_report(raw,life,phone,pins,packed_state):
    """Independently bind actual native stream capture to existing exact state replay."""
    need(type(raw) is bytes and 0<len(raw)<=MAX_REPORT,'callback stream report bound')
    r=json.loads(raw,object_pairs_hook=unique);need(canonical(r)==raw and set(r)=={'version','udid','name','since','command','collectorPID','startEpoch','readyEpoch','stopRequestedEpoch','stopEpoch','exitCode','startupStderrSHA256','deviceRoot','paths','binaries','stdout','stderr','callbacks','records'},'callback stream report schema')
    u=phone['udid'];name=phone['name'];need(r['version']=='D10-CALLBACK-STREAM-2' and r['udid']==u and r['name']==name and r['command']==stream_command(u) and r['binaries']==pins['apps'],'callback stream native identity')
    need(type(r['collectorPID']) is int and r['collectorPID']>0 and type(r['exitCode']) is int and r['exitCode'] in (0,-signal.SIGINT,130),'actual collector process outcome')
    ev={e['event']:e for e in life['events']};since=number(r['since']);start=number(r['startEpoch']);ready=number(r['readyEpoch']);requested_stop=number(r['stopRequestedEpoch']);stop=number(r['stopEpoch'])
    need(ev['created']['epoch']<=since<=start<=ready<ev['test-start']['epoch']<=ev['test-exit']['epoch']<=requested_stop<=stop<=ev['record-stop']['epoch'] and ready-start<=12,'callback stream lifecycle chronology')
    need(r['collectorPID'] not in (ev['record-request']['pid'],ev['test-start']['pid']),'collector/test process collision')
    root=Path(r['deviceRoot']);need(root.is_absolute() and str(root)==r['deviceRoot'] and '..' not in root.parts and root.parts[-2:]==(u,'data'),'actual callback device root')
    paths=r['paths'];need(type(paths) is dict and len(paths)==2 and set(paths.values())=={BUNDLE,DONOR},'actual stream process paths')
    for path,bundle in paths.items():
        p=Path(path);need(p.is_absolute() and '..' not in p.parts and str(p)==path and p.is_relative_to(root),'callback process path schema')
        parts=p.relative_to(root).parts;need(len(parts)==6 and parts[:3]==('Containers','Bundle','Application'),'callback process device path')
        need(str(uuid.UUID(parts[3])).upper()==parts[3].upper() and p.parent.suffix=='.app' and p.name==p.parent.stem,'callback executable path')
        need((p.parent.name,p.name)==(('DuoReader.app','DuoReader') if bundle==BUNDLE else ('OrbitCourier.app','OrbitCourier')),'callback executable name')
    stdout=unblob(r['stdout'],MAX_STREAM);stderr=unblob(r['stderr'],MAX_ERR)
    need(r['startupStderrSHA256']==sha(stderr),'native callback stderr does not match frozen startup bytes')
    ok,callbacks,records=parse_stream(stdout,stderr,since=since,paths=paths,complete=True,stopped=True)
    need(ok and len(callbacks)==2 and callbacks==r['callbacks'] and records==r['records'],'raw actual callback replay mismatch')
    need(all(max(ready,ev['test-start']['epoch']-2)<=e['time']<=ev['test-exit']['epoch']+2 for e in callbacks),'actual callback test window')
    # Existing exact state_pack replay has already checked all raw entries.
    # Independently compare every checkpoint's original callback observations.
    packed=json.loads(packed_state,object_pairs_hook=unique);entries=packed['entries']
    session=json.loads(unblob(entries['session.json'],64<<10),object_pairs_hook=unique)
    need(session['udid']==u and session['name']==name and session['since']==since and session['binaries']==pins['apps'],'actual callback/state session mismatch')
    stages=[k for k in entries if k.endswith('/state.json')];need(len(stages)==5,'callback state checkpoint coverage')
    for k in stages:
        checkpoint=json.loads(unblob(entries[k],64<<10),object_pairs_hook=unique)
        need(checkpoint['callbacks']==callbacks,'actual stream/checkpoint callback mismatch')
        need(callbacks[-1]['time']<=checkpoint['capturedAt'],'actual callback after checkpoint')
    return dict(scope='actual-live-unified-log-only',callbacks=len(callbacks),reportSHA256=sha(raw),collectorPID=r['collectorPID'])
