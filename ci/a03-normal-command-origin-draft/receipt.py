"""Distinct bounded A03 normal-launch encrypted receipt; structural only, no native on import."""
import hashlib,io,json,math,os,re,stat,subprocess as sp,tarfile,tempfile,sys
from pathlib import Path
VERSION='A03-NORMAL-COMMAND-ORIGIN-5';KIND='ordinary-phone-normal-anchor-command-origin-original-structural'
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
CASE='DuoReaderUITests/A03NormalLaunchUITests/testNormalFixedContinuousAnchorRoundTrip';STEM='01-normal-launch'
BASE='81d506984b426e250ade17b8f66009670529dbd4';TREE='528742d346cf43c781a65ebe6810df1d4b8b15e4'
SENDER='ci/a03-normal-sender-draft';FOLDER='ci/a03-normal-command-origin-draft'
SENDER_PINS={'README.md':'95ddc51a4a7d6284362fcebbc6cb233737d1a342867c99036f1fe2e284e097e2','host.py':'102c3c8c453528bd5fb90799d718390406c97d0046fcb1feccd43f992b3962ea','lifecycle.py':'2d99a387b70e9733f38632c9971673b24e4800d86fdaf3db7d33e877c1409a28','test_host.py':'ce3e0632d1b708714faa979f46c084e0d92318a4d34c82e39cc46170d34542e1'}
PIPE='ci/pdf-deadline-outer-draft/outer.py';PIPE_SHA='680ce0a8af7a6b59242e63ef64f63ba9dd4f687eaf8a08a362678a381cdce5ca'
# Prioritize exact setup/failure/lifecycle diagnostics over large originals.
# No entire preferences plist, simulator data tree, build tree or xcresult.
PASS={'sender-command-origin.json':4<<20,'sender-stages.json':32<<10,'boot-stages.jsonl':8<<20,'setup.json':8<<20,'toolchain.json':128<<10,'lifecycle.json':64<<10,'cleanup.json':4096,
 'pre-inventory.json':1<<20,'created-inventory.json':1<<20,'boot-inventory.json':1<<20,'fresh-apps.txt':1<<20,
 'phone.json':4096,'displays.txt':64<<10,'build-evidence.json':16<<20,'binary-pins.json':64<<10,'build.log':32<<20,
 'checkpoints.json':16<<20,'record.log':1<<20,'xctest.log':32<<20,'native-summary.json':2<<20,'native-tests.json':2<<20,
 'decoder-build.json':4096,'decoder-execution.json':4096,'decoder.json':4096,'pts.txt':64<<20,'sample-check.json':64<<10,'replay.json':64<<10,STEM+'.mp4':480<<20}
FAIL={'failure.json':4096,**PASS}
STATE={'checkpoints.json':PASS['checkpoints.json']}
MAX_TOTAL=500<<20;MAX_CIPHER=512<<20
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate JSON');d[k]=v
 return d
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def obj(b):return json.loads(b,object_pairs_hook=unique)
def num(x):need(type(x) in (int,float) and math.isfinite(x),'invalid epoch');return x
def ids(run,commit):
 need(type(run) is str and re.fullmatch(r'[0-9]{1,20}',run) and type(commit) is str and re.fullmatch(r'[0-9a-f]{40}',commit),'receipt identity')
def disk(root,n,limit):
 p=root/n;need(p.resolve()==p and p.is_relative_to(root),'unsafe evidence path')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_mode&0o077==0 and 0<a.st_size<=limit,'unsafe private evidence');raw=f.read(limit+1);b=os.fstat(fd)
 need(len(raw)==a.st_size==b.st_size and stamp(a)==stamp(b)==stamp(p.lstat()),'private evidence changed');return raw
def stamp(s):return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns
def path_for(n):return n
def private(p):need(p.resolve()==p and p.is_dir() and p.stat().st_mode&0o077==0,'private directory required')
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,name,pin=None):
 p=repo/name;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and git(repo,'show','HEAD:'+name)==raw and (pin is None or sha(raw)==pin),'exact tracked receipt support '+name);return raw
def sender(repo,commit):
 import types
 repo=Path(repo).resolve();ids('0',commit);need(git(repo,'rev-parse','HEAD').decode().strip()==commit,'wrong exact source commit')
 git(repo,'merge-base','--is-ancestor',BASE,commit)
 need(git(repo,'rev-parse',BASE+'^{tree}').decode().strip()==TREE,'official sender freeze tree')
 need(git(repo,'ls-tree','-r',commit,'--',SENDER)==git(repo,'ls-tree','-r',BASE,'--',SENDER),'immutable sender package')
 for n,d in SENDER_PINS.items():need(exact(repo,SENDER+'/'+n,d)==git(repo,'show',BASE+':'+SENDER+'/'+n),'frozen sender source')
 old=sys.modules.get('host')
 try:
  modules=[]
  for n in ('host.py','lifecycle.py'):
   p=SENDER+'/'+n;m=types.ModuleType('a03_normal_sender_'+n);m.__file__=str(repo/p)
   if n=='host.py':sys.modules['host']=m
   exec(compile(exact(repo,p,SENDER_PINS[n]),m.__file__,'exec'),m.__dict__);modules.append(m)
 finally:
  if old is None:sys.modules.pop('host',None)
  else:sys.modules['host']=old
 need((modules[-1].CASE,modules[-1].STEM)==(CASE,STEM),'exact sender identity')
 modules[-1].modules(repo,commit)
 trace=trace_module(repo,commit)
 return trace.adapter(repo,commit)
def trace_module(repo,commit):
 import types
 p=FOLDER+'/boot_trace.py';raw=exact(repo,p);m=types.ModuleType('a03_normal_boot_trace');m.__file__=str(repo/p);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def setup_module(repo,commit):
 import types
 p='ci/a03-normal-receipt-draft/setup.py';raw=exact(repo,p,'91f43f2e30fe2d049e0ba6731fead28bee0002b8c7e1c19cab75817e86b15c3f');m=types.ModuleType('a03_setup');m.__file__=str(repo/p);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def stage_module(repo,commit):
 import types
 p=FOLDER+'/sender_trace.py';raw=exact(repo,p);m=types.ModuleType('a03_sender_stages');m.__file__=str(repo/p);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def stage_replay(repo,out,commit,positive=False):
 return stage_module(repo,commit).verify(disk(out,'sender-stages.json',PASS['sender-stages.json']),commit,obj(disk(out,'lifecycle.json',PASS['lifecycle.json'])),obj(disk(out,'checkpoints.json',PASS['checkpoints.json'])) if (out/'checkpoints.json').exists() else None,positive)
def origin_replay(repo,out,commit,positive=False):
 import types
 p=FOLDER+'/command_origin.py';raw=exact(repo,p);m=types.ModuleType('a03_sender_origin');m.__file__=str(repo/p);exec(compile(raw,m.__file__,'exec'),m.__dict__)
 return m.verify(disk(out,'sender-command-origin.json',PASS['sender-command-origin.json']),disk(out,'sender-stages.json',PASS['sender-stages.json']),commit,obj(disk(out,'lifecycle.json',PASS['lifecycle.json'])),positive)
def evaluate(repo,out,commit):
 repo,out=map(lambda x:Path(x).resolve(),(repo,out));private(out)
 # All required exact evidence is regular, stable and private. Bound aggregate
 # before semantic checks/streaming, and independently after streaming.
 need(sum(stream_file(out,n,limit)['bytes'] for n,limit in PASS.items())<=MAX_TOTAL,'exact positive aggregate bound')
 setup=setup_module(repo,commit);setup.verify(repo,commit,obj(disk(out,'setup.json',PASS['setup.json'])))
 report=sender(repo,commit).evaluate(repo,commit,out)
 trace=trace_module(repo,commit)
 files={n:disk(out,n,PASS[n]) for n in ('boot-inventory.json','fresh-apps.txt','displays.txt')}
 boot=trace.bind_success(disk(out,'boot-stages.jsonl',PASS['boot-stages.jsonl']),obj(disk(out,'lifecycle.json',PASS['lifecycle.json'])),obj(disk(out,'build-evidence.json',PASS['build-evidence.json'])),commit,files)
 return dict(report,version=VERSION,kind=KIND,visualReview='pending',bootTrace=boot,senderTrace=stage_replay(repo,out,commit,True),commandOrigin=origin_replay(repo,out,commit,True))
def add(t,n,raw):
 e=tarfile.TarInfo(n);e.mode=0o600;e.size=len(raw);t.addfile(e,io.BytesIO(raw));return dict(bytes=len(raw),sha256=sha(raw))
def stream_file(root,path,limit,t=None,name=None):
 p=root/path;need(p.resolve()==p and p.is_relative_to(root),'unsafe evidence path')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_mode&0o077==0 and 0<a.st_size<=limit,'unsafe private evidence')
  class Reader:
   def __init__(self):self.hash=hashlib.sha256();self.size=0
   def read(self,n):
    b=f.read(n);self.hash.update(b);self.size+=len(b);return b
  r=Reader()
  if t is None:
   while r.read(1<<20):pass
  else:
   e=tarfile.TarInfo(name);e.mode=0o600;e.size=a.st_size;t.addfile(e,r)
  z=os.fstat(fd);need(r.size==a.st_size and stamp(a)==stamp(z)==stamp(p.lstat()),'evidence changed during stream')
  return dict(bytes=r.size,sha256=r.hash.hexdigest())
def failure_detail(raw,reason):
 v=obj(raw);need(canonical(v)==raw and type(v) is dict and set(v)=={'version','phase','exception'} and v['version']==VERSION and v['phase']==reason and type(v['exception']) is str and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.<>]{0,255}',v['exception']),'invalid failure detail')
 return v
def report_ok(report,commit):
 need(type(report) is dict and set(report)=={'version','kind','case','commit','device','build','ui','span','strictCleanup','visual','visualReview','formalIntegration','bootTrace','senderTrace','commandOrigin'} and (report['version'],report['kind'],report['case'],report['commit'],report['strictCleanup'],report['visual'],report['visualReview'],report['formalIntegration'])==(VERSION,KIND,CASE,commit,True,'not-evaluated','pending',False),'wrong exact A03 structural report')
 need(type(report['device']) is str and re.fullmatch(r'[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}',report['device']),'actual exact report UUID')
 trace=report['bootTrace'];need(type(trace) is dict and set(trace)=={'device','complete','completedCommands','lastCompleted','lastStatus','lastException','enteredWithoutExit','inventoryRetryAttempted','inventoryTimeoutReaped','cause'},'exact boot trace keys')
 retry=trace['inventoryRetryAttempted'];need(type(retry) is bool and trace['inventoryTimeoutReaped'] is retry and trace['complete'] is True and type(trace['completedCommands']) is int and trace==dict(device=report['device'],complete=True,completedCommands=15+int(retry),lastCompleted='display-after-test',lastStatus='ok',lastException=None,enteredWithoutExit=None,inventoryRetryAttempted=retry,inventoryTimeoutReaped=retry,cause='not-established'),'complete exact V3 boot trace report')
 stage=report['senderTrace'];need(type(stage) is dict and set(stage)=={'completedPhases','lastPhase','lastSite','lastStatus','lastException','requestPresence','everRequestObserved','counts','persist','persistException','cause'} and type(stage['completedPhases']) is int and stage['completedPhases']==7 and stage['lastPhase']=='record-end' and stage['lastSite']=='phase-complete' and stage['lastStatus']=='complete' and stage['lastException'] is None and stage['everRequestObserved'] is True and stage['requestPresence']=='present' and stage['persist']=='ok' and stage['persistException'] is None and stage['cause']=='not-established','complete exact sender trace')
 origin=report['commandOrigin'];need(type(origin) is dict and set(origin)=={'totalCommands','terminalTimeout','cause'} and type(origin['totalCommands']) is int and 7<=origin['totalCommands']<=7*2048 and origin['terminalTimeout'] is None and origin['cause']=='not-established','complete exact native command origin')
 c=stage['counts'];need(type(c) is dict and set(c)=={'inspectAttempts','captureAttempts','missingSnapshot','unstableSnapshot','transitionRejected'} and all(type(x) is int for x in c.values()) and 1<=c['inspectAttempts']<=10000 and all(c[k]==0 for k in ('captureAttempts','missingSnapshot','unstableSnapshot','transitionRejected')),'exact recorder-end sender counts')

 b=report['build'];need(type(b) is dict and set(b)=={'DuoReader','BookShare','DuoReaderUITests'},'exact three-target build report')
 for t,n in (('DuoReader',73),('BookShare',2),('DuoReaderUITests',17)):
  need(set(b[t])=={'required','sha256'} and type(b[t]['required']) is int and b[t]['required']==n and re.fullmatch('[0-9a-f]{64}',b[t]['sha256']),'exact actual compiler report')
 u=report['ui'];need(type(u) is dict and set(u)=={'fixedPage','continuousToolCycleUnchanged','flowAnchorStored','lastCheckpoint','firstUI','lastUI'} and type(u['fixedPage']) is int and u['fixedPage']==2 and u['continuousToolCycleUnchanged'] is True and type(u['flowAnchorStored']) is bool and 0<num(u['firstUI'])<=num(u['lastCheckpoint'])<=num(u['lastUI']),'exact actual UI report')
 v=report['span'];need(type(v) is dict and set(v)=={'span','required','maxGap'} and 0<=num(v['required'])<=num(v['span']) and 0<num(v['maxGap'])<=num(v['span']),'exact actual original span')
def pack(out,stream,run,commit,*,report=None,reason=None):
 ids(run,commit);out=Path(out).resolve();private(out);files={};positive=report is not None
 if positive:
  report_ok(report,commit);need(reason is None and not os.path.lexists(out/'failure.json'),'failure evidence excludes positive')
 else:need(reason in ('lifecycle-incomplete','structural-gate-failed'),'failure reason')
 allow=PASS if positive else FAIL
 used=0
 with tarfile.open(fileobj=stream,mode='w|') as t:
  for n,limit in allow.items():
   path=path_for(n)
   if not os.path.lexists(out/path):
    need(not positive,'required file absent');continue
   if n=='failure.json':
    try:b=disk(out,path,limit);failure_detail(b,reason)
    except (OSError,ValueError,TypeError,KeyError):continue
    files[n]=add(t,n,b);used+=len(b);continue
   # Failure-only unsafe optional files are omitted before tar writes. Never
   # continue after a partial member write (seal deletes entire ciphertext).
   try:desc=stream_file(out,path,limit)
   except (OSError,ValueError):
    if positive:raise
    continue
   if used+desc['bytes']>MAX_TOTAL:
    need(not positive,'positive archive aggregate bound');continue
   files[n]=stream_file(out,path,limit,t,n);need(files[n]==desc,'evidence changed pre-stream');used+=desc['bytes']
  need(files and sum(v['bytes'] for n,v in files.items() if n in STATE)<=8<<20,'empty/excessive state evidence')
  if positive:files['structural.json']=add(t,'structural.json',canonical(report))
  manifest=dict(version=VERSION,kind=KIND,case=CASE,run=run,commit=commit,result='native-pass' if positive else 'fail',visualReview='pending' if positive else 'not-evaluated',reason=reason,files=files,missing=sorted(set(allow)-set(files)))
  add(t,'manifest.json',canonical(manifest))
 return manifest
def check(stream,run,commit,*,output=None):
 ids(run,commit);start=stream.tell();files={};seen=set();manifest=report=detail=None;state_total=0
 total=0
 if output is not None:private(output);need(not list(output.iterdir()),'fresh exact replay root')
 with tarfile.open(fileobj=stream,mode='r:') as t:
  for entry in t:
   n=entry.name;need(n not in seen and n in set(FAIL)|{'manifest.json','structural.json'} and entry.type==tarfile.REGTYPE and entry.mode==0o600 and entry.uid==entry.gid==entry.mtime==0 and not entry.uname and not entry.gname and not entry.linkname and not entry.pax_headers,'unsafe tar member');seen.add(n)
   limit=FAIL.get(n,64<<10);need(0<entry.size<=limit,'tar member bound');total+=entry.size;need(total<=MAX_TOTAL+(128<<10),'archive aggregate bound')
   if n in STATE:state_total+=entry.size;need(state_total<=8<<20,'total state archive bound')
   f=t.extractfile(entry);need(f is not None,'missing tar member')
   if n=='failure.json':
    detail=f.read(limit+1);need(len(detail)==entry.size,'truncated failure detail');files[n]=dict(bytes=len(detail),sha256=sha(detail));continue
   if n in ('manifest.json','structural.json'):
    b=f.read(limit+1);need(len(b)==entry.size,'truncated report');x=obj(b);need(canonical(x)==b,'noncanonical report')
    if n=='manifest.json':manifest=x;continue
    report=x;files[n]=dict(bytes=len(b),sha256=sha(b));continue
   dest=None
   if output is not None:
    path=output/path_for(n);need(path.resolve()==path and path.is_relative_to(output),'unsafe replay destination')
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    need(path.parent.resolve()==path.parent,'unsafe state replay directory')
    dest=os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb')
   try:
    d=hashlib.sha256();count=0
    for b in iter(lambda:f.read(1<<20),b''):
     count+=len(b);need(count<=limit,'replay member bound');d.update(b)
     if dest:dest.write(b)
    need(count==entry.size,'truncated evidence');files[n]=dict(bytes=count,sha256=d.hexdigest())
   finally:
    if dest:dest.close()
  end=t.offset
 # Exact producer pads its canonical archive to a 10240-byte record with
 # at least two zero blocks. Reject appended or hidden trailing plaintext.
 need(end>=start,'invalid tar position');pad=1024+(-(end-start+1024))%10240
 stream.seek(end);need(stream.read(pad)==b'\0'*pad and stream.read(1)==b'','unexpected archive trailer')
 need(type(manifest) is dict and set(manifest)=={'version','kind','case','run','commit','result','visualReview','reason','files','missing'} and (manifest['version'],manifest['kind'],manifest['case'],manifest['run'],manifest['commit'])==(VERSION,KIND,CASE,run,commit) and manifest['files']==files and files,'manifest identity')
 if manifest['result']=='native-pass':
  need(set(files)==set(PASS)|{'structural.json'} and manifest['missing']==[] and manifest['reason'] is None and manifest['visualReview']=='pending','incomplete native-pass')
  report_ok(report,commit)
 else:
  need(manifest['result']=='fail' and report is None and set(files)<=set(FAIL) and manifest['missing']==sorted(set(FAIL)-set(files)) and manifest['reason'] in ('lifecycle-incomplete','structural-gate-failed') and manifest['visualReview']=='not-evaluated','invalid fail receipt')
 if detail is not None:failure_detail(detail,manifest['reason'])
 return manifest,report
def replay(repo,stream,run,commit):
 # Caller provides authenticated private AGE-decrypted seekable stream.
 start=stream.tell();manifest,report=check(stream,run,commit)
 sender(repo,commit)
 if manifest['result']=='fail':
  result=dict(result='fail',visualReview='not-evaluated',semanticReplay='not-claimed',bootTrace=None,senderTrace=None,commandOrigin=None)
  if {'boot-stages.jsonl','lifecycle.json','build-evidence.json'}<=set(manifest['files']):
   stream.seek(start)
   with tempfile.TemporaryDirectory(prefix='a03-normal-boot-private-failure-') as d:
    out=Path(d).resolve();need(check(stream,run,commit,output=out)==(manifest,report),'failure receipt changed between reads')
    try:result['bootTrace']=trace_module(repo,commit).verify(disk(out,'boot-stages.jsonl',PASS['boot-stages.jsonl']),obj(disk(out,'lifecycle.json',PASS['lifecycle.json'])),obj(disk(out,'build-evidence.json',PASS['build-evidence.json'])),commit)
    except (ValueError,RuntimeError,KeyError,TypeError,OSError):result['bootTrace']={'diagnostic':'invalid-or-incomplete','cause':'not-established'}
  if {'sender-stages.json','lifecycle.json'}<=set(manifest['files']):
   stream.seek(start)
   with tempfile.TemporaryDirectory(prefix='a03-private-sender-stage-failure-') as d:
    out=Path(d).resolve();need(check(stream,run,commit,output=out)==(manifest,report),'failure receipt changed')
    try:result['senderTrace']=stage_replay(repo,out,commit)
    except (ValueError,RuntimeError,KeyError,TypeError,OSError):result['senderTrace']={'diagnostic':'invalid-or-incomplete','cause':'not-established'}
  if {'sender-command-origin.json','sender-stages.json','lifecycle.json'}<=set(manifest['files']) and result.get('senderTrace') and 'diagnostic' not in result['senderTrace']:
   stream.seek(start)
   with tempfile.TemporaryDirectory(prefix='a03-private-origin-failure-') as d:
    out=Path(d).resolve();need(check(stream,run,commit,output=out)==(manifest,report),'failure receipt changed')
    try:result['commandOrigin']=origin_replay(repo,out,commit)
    except (ValueError,RuntimeError,KeyError,TypeError,OSError):result['commandOrigin']={'diagnostic':'invalid-or-incomplete','cause':'not-established'}
  return result
 stream.seek(start)
 with tempfile.TemporaryDirectory(prefix='a03-normal-private-replay-') as d:
  out=Path(d).resolve();need(check(stream,run,commit,output=out)==(manifest,report),'receipt changed between reads')
  need(evaluate(repo,out,commit)==report,'actual semantic replay mismatch')
 return dict(result='native-pass',visualReview='pending',semanticReplay='verified',scope='ordinary-phone-normal-anchor-command-origin-original-only',formalIntegration=False)
def failure(out,phase,exc):
 # Actual exception type only; no unbounded message, traceback, leaked paths.
 raw=canonical(dict(version=VERSION,phase=phase,exception=type(exc).__module__+'.'+type(exc).__qualname__))
 need(len(raw)<=4096,'failure type bound')
 fd=os.open(out/'failure.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
class Cancel:
 def __init__(self):self.requested=False
 def request(self,*_):self.requested=True
 def check(self):need(not self.requested,'known cancellation')
def save_exclusive(path,raw):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
def seal(repo,out,cipher,run,commit,*,age,native_failed=False):
 import signal,time,types
 ids(run,commit);repo,out,cipher=map(lambda x:Path(x).resolve(),(repo,out,cipher));private(out);private(cipher.parent)
 need(not cipher.is_relative_to(repo) and not cipher.is_relative_to(out) and not os.path.lexists(cipher),'fresh separate ciphertext')
 sender(repo,commit);exact(repo,FOLDER+'/receipt.py');exact(repo,FOLDER+'/pack_worker.py')
 pipe=types.ModuleType('a03_normal_owned_pipe');pipe.__file__=str(repo/PIPE);exec(compile(exact(repo,PIPE,PIPE_SHA),pipe.__file__,'exec'),pipe.__dict__)
 report=None;reason='lifecycle-incomplete' if native_failed else None
 if not native_failed:
  try:
   need(not os.path.lexists(out/'failure.json'),'actual failure recorded');report=evaluate(repo,out,commit)
  except Exception as exc:
   reason='structural-gate-failed'
   try:failure(out,reason,exc)
   except (OSError,ValueError):pass
 pending=cipher.parent/'private.pending.age';need(not os.path.lexists(pending),'fresh pending ciphertext')
 cancel=Cancel();previous={sig:signal.signal(sig,cancel.request) for sig in (signal.SIGTERM,signal.SIGINT)};published=False
 try:
  with tempfile.TemporaryDirectory(prefix='a03-normal-private-pack-',dir=cipher.parent) as d:
   tmp=Path(d).resolve();ctx=tmp/'context.json';result=tmp/'manifest.json';private(tmp)
   save_exclusive(ctx,canonical(dict(report=report,reason=reason)))
   start=time.monotonic();end=start+420;stop=end+30
   left=[sys.executable,'-I','-B',str(repo/FOLDER/'pack_worker.py'),'--repo',str(repo),'--out',str(out),'--context',str(ctx),'--result',str(result),'--run',run,'--commit',commit]
   pipe.pipe_owned(left,[str(age),'--encrypt','--recipient',RECIPIENT,'-o',str(pending)],end,stop,cancel,cwd=repo)
   m=obj(disk(tmp,'manifest.json',64<<10));need(m['version']==VERSION and m['kind']==KIND and m['case']==CASE and m['run']==run and m['commit']==commit and m['result']==('native-pass' if report is not None else 'fail'),'exact A03 worker manifest')
   # No second native decode. Re-evaluate unchanged source/state/sample metadata
   # after streaming, and rehash each exact original member.
   if report is not None:need(not os.path.lexists(out/'failure.json') and evaluate(repo,out,commit)==report,'positive replay changed')
   for n,v in m['files'].items():
    if n!='structural.json':need(stream_file(out,path_for(n),FAIL[n])==v,'packed evidence changed')
   desc=pipe.digest_cipher(pending,cancel,deadline=end);need(desc['bytes']<=MAX_CIPHER,'A03 ciphertext bound')
   cancel.check();need(time.monotonic()<=end and not os.path.lexists(cipher),'late/unsafe A03 publication')
   if report is not None:need(not os.path.lexists(out/'failure.json'),'actual failure appeared before publication')
   os.rename(pending,cipher);published=True;cancel.check();need(time.monotonic()<=end,'late A03 publication')
   return m['result']
 except BaseException:
  pending.unlink(missing_ok=True)
  if published:cipher.unlink(missing_ok=True)
  raise
 finally:
  for sig,old in previous.items():signal.signal(sig,old)
