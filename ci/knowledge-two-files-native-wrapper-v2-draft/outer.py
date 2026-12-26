"""K2 private ciphertext publication/transfer boundary; no native invocation."""
import argparse,hashlib,json,math,os,re,signal,stat,sys,time,types
from pathlib import Path
VERSION='K2-OUTER-2';RESULT='structural-only';RECEIPT_VERSION='K2-STRUCTURAL-2';STATE_SCHEMA='K2-STATE-3'
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
PIPE='ci/pdf-deadline-outer-draft/outer.py';PIPE_SHA='680ce0a8af7a6b59242e63ef64f63ba9dd4f687eaf8a08a362678a381cdce5ca'
JOB=10800;DECODE=1080;SEAL=900;STOP=30;UPLOAD=180;MARGIN=10
MAX_CIPHER=(1<<30)+(256<<20)

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def unique(rows):
    out={}
    for k,v in rows:need(k not in out,'duplicate boundary key');out[k]=v
    return out
def clock_value(x):need(type(x) in (int,float) and math.isfinite(x) and x>=0,'bad monotonic time');return float(x)
def ident(run,commit):need(type(run) is str and re.fullmatch(r'[0-9]{1,20}',run) and type(commit) is str and re.fullmatch(r'[a-f0-9]{40}',commit),'exact job identity')
def private(p):need(p.is_absolute() and p.resolve()==p and p.is_dir() and stat.S_IMODE(p.stat().st_mode)==0o700,'private canonical folder required')
def safe(p,limit,mode=None):
    need(p.resolve()==p,'unsafe boundary path');fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit and (mode is None or stat.S_IMODE(a.st_mode)==mode),'unsafe boundary file')
        raw=f.read(limit+1);b=os.fstat(f.fileno())
    def stamp(s):return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns
    need(len(raw)==a.st_size and stamp(a)==stamp(b)==stamp(p.lstat()),'boundary file changed');return raw
def exclusive(p,raw):
    private(p.parent);fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
def read(p):
    raw=safe(p,16<<10,0o600);x=json.loads(raw,object_pairs_hook=unique);need(canonical(x)==raw,'boundary encoding');return x
class Cancel:
    def __init__(self):self.requested=False
    def request(self,*_):self.requested=True
    def check(self):need(not self.requested,'known cancellation')
    def install(self):signal.signal(signal.SIGTERM,self.request);signal.signal(signal.SIGINT,self.request)
def pipeline_module(folder):
    p=folder/'pipe.py';raw=safe(p,256<<10,0o600);need(sha(raw)==PIPE_SHA,'exact reviewed pipe helper drift')
    m=types.ModuleType('k2_reviewed_pipe');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m

def boundary(setup,observed,run,commit):
    ident(run,commit);setup,observed=map(clock_value,(setup,observed));need(setup<=observed<=setup+JOB,'invalid job setup interval')
    return dict(version=VERSION,receiptVersion=RECEIPT_VERSION,stateSchema=STATE_SCHEMA,run=run,commit=commit,setup=setup,observed=observed,jobEnd=setup+JOB)
def cancel_marker(folder,run,commit):
    path=folder/'cancelled.json'
    if not os.path.lexists(path):exclusive(path,canonical(dict(version=VERSION,run=run,commit=commit)))
def load_boundary(folder,run,commit,now,cancel):
    private(folder);cancel.check();need(not os.path.lexists(folder/'cancelled.json'),'known job cancellation')
    b=read(folder/'boundary.json');need(b==boundary(b['setup'],b['observed'],run,commit),'job boundary drift')
    need(b['observed']<=clock_value(now)<=b['jobEnd'],'job deadline or monotonic regression');return b

def init(repo,folder,setup,run,commit,cancel,*,clock=time.monotonic):
    repo=Path(repo).resolve();folder=Path(folder).resolve();cancel.check();need(not os.path.lexists(folder),'fresh boundary required');private(folder.parent);folder.mkdir(mode=0o700)
    helper=safe(repo/PIPE,256<<10);need(sha(helper)==PIPE_SHA,'reviewed pipe source drift')
    exclusive(folder/'pipe.py',helper);exclusive(folder/'outer.py',safe(Path(__file__).resolve(),256<<10))
    b=boundary(setup,clock(),run,commit);exclusive(folder/'boundary.json',canonical(b))
    try:load_boundary(folder,run,commit,clock(),cancel)
    except RuntimeError:
        if cancel.requested:cancel_marker(folder,run,commit)
        raise
    return b

def before_decode(folder,run,commit,cancel,*,clock=time.monotonic):
    b=load_boundary(folder,run,commit,clock(),cancel)
    need(clock_value(clock())+DECODE+SEAL+STOP+UPLOAD+MARGIN<=b['jobEnd'],'full original decoder and downstream reserve unavailable')
    cancel.check();return b

def upload_admit(b,now,cancel):
    cancel.check();n=clock_value(now);need(b['observed']<=n and n+UPLOAD+MARGIN<=b['jobEnd'],'full prospective transfer allowance unavailable');return n

def seal(folder,transfer,run,commit,udid,left,age,cancel,*,clock=time.monotonic,pipe=None):
    import uuid
    need(type(udid) is str and str(uuid.UUID(udid)).upper()==udid,'exact native UUID')
    b=load_boundary(folder,run,commit,clock(),cancel);private(transfer)
    pending=transfer/'private.pending.age';published=transfer/'object.age';prepared=folder/'prepared.json';state=folder/'transfer.json'
    need(not any(os.path.lexists(p) for p in (pending,published,prepared,state)),'fresh ciphertext transfer required')
    m=pipeline_module(folder);pipe=m.pipe_owned if pipe is None else pipe
    start=clock_value(clock());end=start+SEAL;stop_end=end+STOP
    need(stop_end+UPLOAD+MARGIN<=b['jobEnd'],'full seal and transfer reserve unavailable');cancel.check()
    try:
        pipe(left,[str(age),'--encrypt','--recipient',RECIPIENT,'-o',str(pending)],end,stop_end,cancel,cwd=Path.cwd(),clock=clock)
        need(pending.lstat().st_size<=MAX_CIPHER,"K2 ciphertext bound")
        cipher=m.digest_cipher(pending,cancel,deadline=end,clock=clock)
        need(cipher['bytes']<=MAX_CIPHER,'K2 ciphertext bound')
        def cp(last):
            now=clock_value(clock());need(last<=now<=end,'cipher publication outside seal window');upload_admit(b,now,cancel);return now
        finished=cp(start);base=dict(version=VERSION,receiptVersion=RECEIPT_VERSION,stateSchema=STATE_SCHEMA,run=run,commit=commit,udid=udid,result=RESULT,sealStarted=start,sealFinished=finished,**cipher)
        exclusive(prepared,canonical(base));prepared_at=cp(finished);rename_started=cp(prepared_at)
        os.rename(pending,published);published_at=cp(rename_started)
        exclusive(state,canonical(dict(base,preparedAt=prepared_at,renameStarted=rename_started,publishedAt=published_at)));cp(published_at)
        return cipher['sha256']
    except BaseException:
        for p in (pending,published,prepared,state):
            try:p.unlink()
            except FileNotFoundError:pass
        if cancel.requested:cancel_marker(folder,run,commit)
        raise

def transfer_state(folder,run,commit,cancel,*,clock=time.monotonic):
    import uuid
    b=load_boundary(folder,run,commit,clock(),cancel);p=read(folder/'prepared.json');s=read(folder/'transfer.json');common={'version','receiptVersion','stateSchema','run','commit','udid','result','sealStarted','sealFinished','bytes','sha256'}
    need(set(p)==common and set(s)==common|{'preparedAt','renameStarted','publishedAt'} and p=={k:s[k] for k in common},'transfer binding drift')
    need((s['version'],s['receiptVersion'],s['stateSchema'],s['run'],s['commit'],s['result'])==(VERSION,RECEIPT_VERSION,STATE_SCHEMA,run,commit,RESULT) and str(uuid.UUID(s['udid'])).upper()==s['udid'],'transfer identity')
    need(type(s['bytes']) is int and 0<s['bytes']<=MAX_CIPHER and type(s['sha256']) is str and re.fullmatch(r'[a-f0-9]{64}',s['sha256']),'cipher descriptor')
    times=[clock_value(s[k]) for k in ('sealStarted','sealFinished','preparedAt','renameStarted','publishedAt')]
    need(b['observed']<=times[0] and times==sorted(times) and times[-1]<=times[0]+SEAL and times[0]+SEAL+STOP+UPLOAD+MARGIN<=b['jobEnd'] and times[-1]<=clock_value(clock()),'publication chronology')
    return b,s

def guard(folder,transfer,run,commit,cancel,*,clock=time.monotonic,output=None):
    b,s=transfer_state(folder,run,commit,cancel,clock=clock);private(transfer)
    now=upload_admit(b,clock(),cancel);m=pipeline_module(folder)
    need((transfer/'object.age').lstat().st_size<=MAX_CIPHER,'K2 ciphertext bound')
    cipher=m.digest_cipher(transfer/'object.age',cancel,deadline=b['jobEnd']-UPLOAD-MARGIN,clock=clock)
    need(cipher=={k:s[k] for k in ('bytes','sha256')},'transfer ciphertext changed')
    upload_admit(b,clock(),cancel)
    if output is not None:
        with Path(output).open('a') as f:f.write('allowed=true\n');f.flush()
        upload_admit(b,clock(),cancel)
    return s['sha256']

def finalize(folder,transfer,run,commit,outcome,artifact_id,artifact_digest,cancel,*,clock=time.monotonic):
    b,s=transfer_state(folder,run,commit,cancel,clock=clock);private(transfer)
    need(outcome=='success' and type(artifact_id) is str and re.fullmatch(r'[1-9][0-9]*',artifact_id) and type(artifact_digest) is str and re.fullmatch(r'[a-f0-9]{64}',artifact_digest),'actual upload outcome missing')
    # No new upload admission after upload. Do not remove immutable uploaded
    # artifacts on late completion; terminal job must fail instead.
    need(clock_value(clock())<=b['jobEnd'],'upload completed outside job boundary');cancel.check()
    return s['sha256']

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('init','guard','finalize'));p.add_argument('--repo',type=Path);p.add_argument('--folder',required=True,type=Path);p.add_argument('--transfer',type=Path);p.add_argument('--setup',type=float);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);a=p.parse_args();cancel=Cancel();cancel.install()
    folder=a.folder.resolve()
    try:
        if a.mode=='init':init(a.repo,folder,a.setup,a.run,a.commit,cancel)
        elif a.mode=='guard':guard(folder,a.transfer.resolve(),a.run,a.commit,cancel,output=os.environ['GITHUB_OUTPUT'])
        else:finalize(folder,a.transfer.resolve(),a.run,a.commit,os.environ.get('TRANSFER_OUTCOME'),os.environ.get('TRANSFER_ID'),os.environ.get('TRANSFER_DIGEST'),cancel)
    except BaseException:
        if cancel.requested and folder.is_dir():cancel_marker(folder,a.run,a.commit)
        raise SystemExit(2)
