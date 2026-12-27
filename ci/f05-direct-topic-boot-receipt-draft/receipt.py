"""Distinct F05 direct pre-phone boot-policy receipt; structural only, no native on import."""
import hashlib,io,json,math,os,re,stat,subprocess as sp,tarfile,tempfile,sys
from pathlib import Path
VERSION='F05-DIRECT-BOOT-1';KIND='f05-direct-topic-boot-policy-structural'
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
CASE='DuoReaderUITests/F05DirectTopicTests/testDirectSourceChooser';STEM='01-f05-direct'
BASE='86bb6627fc4fabb042b5b9349045db4ee804a30b'
RUNNER='ci/f05-direct-topic-native-runner-draft';FOLDER='ci/f05-direct-topic-boot-receipt-draft'
BOOT_FOLDER='ci/f05-direct-topic-boot-policy-draft';BOOT=BOOT_FOLDER+'/boot_policy.py';BOOT_SHA='e72aa2bcfb70430899c01b261a4e1bb8fa312a97cc69e153f3acb44be9d76f95'
BOOT_FREEZE='a65047cb0faccd8b08304cf7c34eb17a127667cc';BOOT_TREE='b576d29f9d97578214025cf8b9e967c775518ff4'
BOOT_POLICY='F05-DIRECT-PREPHONE-1';JOURNAL='prephone-phases.jsonl'
RUNNER_PINS={'prepare.py':'f68e4bf01f7f1781be53c8f371ead75c71c9e61a10164d8a2cd4efea6b262808','runner.py':'276a22617a045f906acc5cb35b56e01d96710016314e4a5637884c45fde63ec4'}
PIPE='ci/pdf-deadline-outer-draft/outer.py';PIPE_SHA='680ce0a8af7a6b59242e63ef64f63ba9dd4f687eaf8a08a362678a381cdce5ca'
STAGES=('baseline','south-direct','north-cancel','stale-south','restored-south','child-north','parent-south','global-return','restart')
STATE={**{'f05-direct-state-session.json':64<<10},**{'f05-direct-state-'+n+'.json':16<<20 for n in STAGES},**{'f05-direct-state-'+n+'.ack.json':4096 for n in STAGES}}
PASS={**{'source-manifest.json':2<<20,'generated-before.json':2<<20,'generated-after.json':2<<20,'binary-pins.json':64<<10,'phone.json':4096,'displays.txt':64<<10,'record.log':4<<20,'xctest.log':32<<20,STEM+'.mp4':1<<30,'native-summary.json':2<<20,'native-tests.json':2<<20,'pts.txt':64<<20,'decoder.json':4096,'sample-check.json':64<<10,'cleanup.json':4096,'lifecycle.json':64<<10,'precompile.json':4096,'precompile-used.json':4096,JOURNAL:64<<10},**STATE}
FAIL={**PASS,'build.log':32<<20,'failure.json':4096}
NAMES=('created','record-request','record-ready','test-start','test-exit','record-stop','state-and-original-replay')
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
def path_for(n):return 'f05-direct-state/'+n.removeprefix('f05-direct-state-') if n in STATE else n
def private(p):need(p.resolve()==p and p.is_dir() and p.stat().st_mode&0o077==0,'private directory required')
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,name,pin=None):
 p=repo/name;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and git(repo,'show','HEAD:'+name)==raw and (pin is None or sha(raw)==pin),'exact tracked receipt support '+name);return raw
def phase_policy(repo,commit):
 import types
 repo=Path(repo).resolve();ids('0',commit);need(git(repo,'rev-parse','HEAD').decode().strip()==commit,'wrong exact source commit')
 git(repo,'merge-base','--is-ancestor',BASE,commit);git(repo,'merge-base','--is-ancestor',BOOT_FREEZE,commit)
 need(git(repo,'rev-parse',BOOT_FREEZE+'^{tree}').decode().strip()==BOOT_TREE,'exact boot-policy source freeze')
 raw=exact(repo,BOOT,BOOT_SHA);need(raw==git(repo,'show',BOOT_FREEZE+':'+BOOT),'exact frozen phase policy source')
 m=types.ModuleType('f05_boot_policy_exact');m.__file__=str(repo/BOOT);exec(compile(raw,m.__file__,'exec'),m.__dict__)
 need((m.POLICY,m.CASE,m.STEM,m.JOURNAL)==(BOOT_POLICY,CASE,STEM,JOURNAL),'exact F05 pre-phone policy identity')
 m.context(repo,commit);return m
def modules(repo,commit):
 policy=phase_policy(repo,commit);m=policy.modules(repo,commit);m['phase_policy']=policy
 need((m['runner'].CASE,m['runner'].STEM,m['state'].STAGES)==(CASE,STEM,STAGES),'exact distinct F05 case/stages/stem');return m
def evaluate(repo,out,commit):
 repo,out=map(lambda x:Path(x).resolve(),(repo,out));private(out);ids('0',commit)
 for n,limit in PASS.items():stream_file(out,path_for(n),limit)
 need(Path.cwd().resolve()==repo and sp.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()==commit,'wrong checked out commit/root')
 sp.check_output(['git','-C',str(repo),'merge-base','--is-ancestor',BASE,commit])
 m=modules(repo,commit);l=m['lifecycle'];f=m['host'];p=m['prepare_runner'];h=f.module(repo,'ci/archive-live-host-draft/host.py')
 def raw(n):return disk(out,path_for(n),PASS[n])
 def read(n):return obj(raw(n))
 manifest=read('source-manifest.json')
 with tempfile.TemporaryDirectory(prefix='f05-exact-source-') as d:need(canonical(p.prepare(repo,Path(d).resolve()/'source'))==canonical(manifest),'actual prepared source manifest drift')
 # Lifecycle V1 stores raw generated stages only. Bind bytes under manifest,
 # not an invented per-stage timestamp or direct simulator attestation.
 g=l.load(repo,'ci/archive-live-generated-v5-draft/generated.py');audit=g.load_audit(repo)
 reports=[]
 for n in ('generated-before.json','generated-after.json'):
  v=read(n);need(set(v)=={'plists','pbx'} and set(v['plists'])==set(g.EXPECTED),'generated inventory')
  for k,b in v['plists'].items():g.plist_bytes(k,g.decode_blob(b,32768),audit)
  g.refs(g.decode_blob(v['pbx'],g.MAX_PBX));reports.append(v)
 need(reports[0]['plists']==reports[1]['plists'],'generated plist drift')
 life=read('lifecycle.json');need(set(life)=={'case','events','diagnosticCompleted','acceptance','name','udid'} and life['case']==CASE and life['acceptance']=='not-evaluated' and life['diagnosticCompleted'] is True,'actual lifecycle incomplete')
 u=life['udid'];name=life['name'];need(h.uid(u)==u and name.startswith('DuoF05Direct-'),'wrong dedicated phone');h.uid(name.removeprefix('DuoF05Direct-'))
 ev=life['events'];need(type(ev) is list and [e['event'] for e in ev]==list(NAMES) and all(num(a['epoch'])<num(b['epoch']) for a,b in zip(ev,ev[1:])),'actual lifecycle sequence')
 need(set(ev[0])=={'event','epoch','udid','name'} and (ev[0]['udid'],ev[0]['name'])==(u,name),'actual created identity')
 phone=read('phone.json');need(phone==dict(udid=u,name=name,case=CASE,model='iPhone18,3',ios='27.3',display=l.panel(raw('displays.txt').decode()),pixels=[1206,2622]),'actual phone binding')
 prephone=m['phase_policy'].verify(raw(JOURNAL),life,phone,positive=True)
 need(set(ev[1])=={'event','epoch','pid','display','codec'} and type(ev[1]['pid']) is int and ev[1]['pid']>0 and ev[1]['display']==phone['display'] and ev[1]['codec']=='hevc','actual recorder identity')
 need(set(ev[2])=={'event','epoch'} and set(ev[3])=={'event','epoch','pid','case'} and type(ev[3]['pid']) is int and ev[3]['pid']>0 and ev[3]['case']==CASE,'actual test launch')
 need(set(ev[4])=={'event','epoch','status'} and type(ev[4]['status']) is int and ev[4]['status']==0 and set(ev[5])=={'event','epoch','original'} and set(ev[6])=={'event','epoch','scope','checkpoints'} and ev[6]['scope']=='structural-f05-direct-only' and type(ev[6]['checkpoints']) is int and ev[6]['checkpoints']==9,'actual result events')
 need(b'Recording started' in raw('record.log'),'recording readiness missing')
 need(read('cleanup.json')==dict(cleanupConfirmed=True,created=True,udid=u,name=name),'actual cleanup unconfirmed')
 pins=read('binary-pins.json');need(set(pins)=={'apps','pluginSHA256','planSHA256'} and set(pins['apps'])=={f.BUNDLE,f.RUNNER} and all(h.digest(x) for x in (*pins['apps'].values(),pins['pluginSHA256'],pins['planSHA256'])),'actual binary pins')
 identity=read('f05-direct-state-session.json');need(set(identity)=={'case','udid','name','since','binaries','pluginSHA256'} and identity==dict(case=CASE,udid=u,name=name,since=identity['since'],binaries=pins['apps'],pluginSHA256=pins['pluginSHA256']) and ev[0]['epoch']<=num(identity['since'])<=ev[1]['epoch'],'actual checkpoint session')
 # The actual host session epoch is created inside native-init, not
 # another run; bind it to this independently replayed phase interval.
 init=[obj(line) for line in raw(JOURNAL).splitlines() if b'"stage":"native-init"' in line]
 need(len(init)==2 and [x['kind'] for x in init]==['begin','end'] and num(init[0]['epoch'])<=num(identity['since'])<=num(init[1]['epoch'])<=num(prephone['readyEpoch']),'actual native session inside pre-phone phase')
 private(out/'f05-direct-state');need(sum(len(raw(n)) for n in STATE)<=48<<20,'state evidence total bound')
 replay=f.replay(h,out,identity);need(replay['stages']==9 and all(ev[3]['epoch']-2<=t<=cap<=ack<=ev[4]['epoch']+2 for t,cap,ack in replay['checkpointEpochs'].values()),'actual ACK window')
 m['runner'].marker_binding(raw('xctest.log'),replay['checkpointEpochs'])
 structural=l.load(repo,'ci/archive-live-generated-v5-draft/structural.py');structural.CASE=CASE
 structural.actual_tests(raw('native-tests.json'),read('native-summary.json'),phone);l.invocation(raw('xctest.log'),u)
 original=l.original_adapter(repo,h);samples=original.verify_samples(repo,out,recorded_identity=ev[5]['original']);need(samples==read('sample-check.json'),'sample report mismatch')
 pts=original.rows(raw('pts.txt'));need(-.01<=pts[0]<=1. and max(ev[4]['epoch']-ev[3]['epoch'],replay['checkpointEpochs'][STAGES[-1]][1]-ev[2]['epoch'])-2<=pts[-1]-pts[0]<=ev[5]['epoch']-ev[1]['epoch']+5,'actual original duration mismatch')
 binding=m['runner'].verify_precompile(repo,out,h,original,ev)
 return dict(version=VERSION,kind=KIND,case=CASE,commit=commit,scope='structural-native-f05-direct-only',visualReview='pending',sourceSHA256=sha(raw('source-manifest.json')),udid=u,name=name,checkpoints=9,original=ev[5]['original'],sampleCheck=samples,precompile=binding,fixtureOrigin="seeded",prephone=prephone)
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
 need(type(report) is dict and set(report)=={'version','kind','case','commit','scope','visualReview','sourceSHA256','udid','name','checkpoints','original','sampleCheck','precompile','fixtureOrigin','prephone'} and (report['version'],report['kind'],report['case'],report['commit'],report['scope'],report['visualReview'],report['checkpoints'],report['fixtureOrigin'])==(VERSION,KIND,CASE,commit,'structural-native-f05-direct-only','pending',9,'seeded'),'wrong F05 structural report')
 b=report['prephone'];need(type(b) is dict and set(b)=={'scope','uid','retryUsed','readyEpoch'} and b['scope']==BOOT_POLICY and b['uid']==report['udid'] and type(b['retryUsed']) is bool and num(b['readyEpoch'])>0,'exact F05 pre-phone report')
def pack(out,stream,run,commit,*,report=None,reason=None):
 ids(run,commit);out=Path(out).resolve();private(out);files={};positive=report is not None
 if positive:
  report_ok(report,commit);need(reason is None and not os.path.lexists(out/'failure.json'),'failure evidence excludes positive')
 else:need(reason in ('lifecycle-incomplete','structural-gate-failed'),'failure reason')
 allow=PASS if positive else FAIL
 with tarfile.open(fileobj=stream,mode='w|') as t:
  for n,limit in allow.items():
   path=path_for(n)
   if not os.path.lexists(out/path):
    need(not positive,'required file absent');continue
   if n=='failure.json':
    try:b=disk(out,path,limit);failure_detail(b,reason)
    except (OSError,ValueError,TypeError,KeyError):continue
    files[n]=add(t,n,b);continue
   # Failure-only unsafe optional files are omitted before tar writes. Never
   # continue after a partial member write (seal deletes entire ciphertext).
   if not positive:
    try:stream_file(out,path,limit)
    except (OSError,ValueError):continue
   files[n]=stream_file(out,path,limit,t,n)
  need(files and sum(v['bytes'] for n,v in files.items() if n in STATE)<=48<<20,'empty/excessive state evidence')
  if positive:files['structural.json']=add(t,'structural.json',canonical(report))
  manifest=dict(version=VERSION,kind=KIND,case=CASE,run=run,commit=commit,result='native-pass' if positive else 'fail',visualReview='pending' if positive else 'not-evaluated',reason=reason,files=files,missing=sorted(set(allow)-set(files)))
  add(t,'manifest.json',canonical(manifest))
 return manifest
def check(stream,run,commit,*,output=None):
 ids(run,commit);start=stream.tell();files={};seen=set();manifest=report=detail=None;state_total=0
 if output is not None:private(output);(output/'f05-direct-state').mkdir(mode=0o700)
 with tarfile.open(fileobj=stream,mode='r:') as t:
  for entry in t:
   n=entry.name;need(n not in seen and n in set(FAIL)|{'manifest.json','structural.json'} and entry.type==tarfile.REGTYPE and entry.mode==0o600 and entry.uid==entry.gid==entry.mtime==0 and not entry.uname and not entry.gname and not entry.linkname and not entry.pax_headers,'unsafe tar member');seen.add(n)
   limit=FAIL.get(n,64<<10);need(0<entry.size<=limit,'tar member bound')
   if n in STATE:state_total+=entry.size;need(state_total<=48<<20,'total state archive bound')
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
def red_phase(repo,stream,start,manifest,commit):
 # First check() has already verified the canonical archive and every
 # member hash. Read only bounded raw phase/identity members again,
 # rehashing against that exact manifest. Never unpack a failed movie.
 policy=phase_policy(repo,commit);files=manifest['files']
 if JOURNAL not in files:return dict(scope=BOOT_POLICY,status='not-replayed',reason='journal-absent')
 if 'lifecycle.json' not in files:return dict(scope=BOOT_POLICY,status='not-replayed',reason='lifecycle-absent')
 stream.seek(start);rows={}
 with tarfile.open(fileobj=stream,mode='r:') as t:
  for n in (JOURNAL,'lifecycle.json','phone.json','cleanup.json'):
   if n not in files:continue
   e=t.getmember(n);f=t.extractfile(e);need(f is not None,'missing red phase evidence')
   raw=f.read(FAIL[n]+1);need(len(raw)==e.size and dict(bytes=len(raw),sha256=sha(raw))==files[n],'red phase evidence changed')
   rows[n]=raw
 try:
  life=obj(rows['lifecycle.json']);phone=obj(rows['phone.json']) if 'phone.json' in rows else None
  need(type(life) is dict and set(life)=={'case','events','diagnosticCompleted','acceptance','name','udid'} and type(life['diagnosticCompleted']) is bool and life['acceptance']=='not-evaluated','red lifecycle schema')
  if phone is not None:need(type(phone) is dict and set(phone)=={'udid','name','case','model','ios','display','pixels'} and phone['model']=='iPhone18,3' and phone['ios']=='27.3' and phone['pixels']==[1206,2622] and type(phone['display']) is str and re.fullmatch('[0-9]+',phone['display']),'red actual phone schema')
  result=policy.verify(rows[JOURNAL],life,phone,positive=False)
  cleanup=None
  if 'cleanup.json' in rows:
   c=obj(rows['cleanup.json']);need(c['udid']==result['uid'] and c['name']==life['name'] and type(c['cleanupConfirmed']) is bool,'red cleanup identity')
   cleanup=c['cleanupConfirmed']
   if cleanup:need(set(c)=={'cleanupConfirmed','created','udid','name'} and c['created'] is True,'red confirmed created cleanup')
   else:need(set(c)=={'cleanupConfirmed','name','udid','error'} and type(c['error']) is str and re.fullmatch('[A-Za-z_][A-Za-z0-9_]{0,127}',c['error']),'red failed cleanup schema')
 except (ValueError,TypeError,KeyError,IndexError,AttributeError):
  return dict(scope=BOOT_POLICY,status='not-replayed',reason='invalid-or-unbound')
 return dict(result,status='verified-red-prefix',cleanupConfirmed=cleanup)
def replay(repo,stream,run,commit):
 # Caller provides authenticated private AGE-decrypted seekable stream.
 start=stream.tell();manifest,report=check(stream,run,commit)
 if manifest['result']=='fail':return dict(result='fail',visualReview='not-evaluated',semanticReplay='not-claimed',phaseDiagnostic=red_phase(repo,stream,start,manifest,commit))
 stream.seek(start)
 with tempfile.TemporaryDirectory(prefix='f05-direct-private-replay-') as d:
  out=Path(d).resolve();need(check(stream,run,commit,output=out)==(manifest,report),'receipt changed between reads')
  need(evaluate(repo,out,commit)==report,'actual semantic replay mismatch')
 return dict(result='native-pass',visualReview='pending',semanticReplay='verified',scope='structural-native-f05-direct-only',bootPolicy=BOOT_POLICY,bootRetryUsed=report['prephone']['retryUsed'])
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
 modules(repo,commit);exact(repo,FOLDER+'/receipt.py');exact(repo,FOLDER+'/pack_worker.py')
 pipe=types.ModuleType('f05_direct_owned_pipe');pipe.__file__=str(repo/PIPE);exec(compile(exact(repo,PIPE,PIPE_SHA),pipe.__file__,'exec'),pipe.__dict__)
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
  with tempfile.TemporaryDirectory(prefix='f05-direct-private-pack-',dir=cipher.parent) as d:
   tmp=Path(d).resolve();ctx=tmp/'context.json';result=tmp/'manifest.json';private(tmp)
   save_exclusive(ctx,canonical(dict(report=report,reason=reason)))
   start=time.monotonic();end=start+420;stop=end+30
   left=[sys.executable,'-I','-B',str(repo/FOLDER/'pack_worker.py'),'--repo',str(repo),'--out',str(out),'--context',str(ctx),'--result',str(result),'--run',run,'--commit',commit]
   pipe.pipe_owned(left,[str(age),'--encrypt','--recipient',RECIPIENT,'-o',str(pending)],end,stop,cancel,cwd=repo)
   m=obj(disk(tmp,'manifest.json',64<<10));need(m['version']==VERSION and m['kind']==KIND and m['case']==CASE and m['run']==run and m['commit']==commit and m['result']==('native-pass' if report is not None else 'fail'),'exact worker manifest')
   # No second native decode. Re-evaluate unchanged source/state/sample metadata
   # after streaming, and rehash each exact original member.
   if report is not None:need(not os.path.lexists(out/'failure.json') and evaluate(repo,out,commit)==report,'positive replay changed')
   for n,v in m['files'].items():
    if n!='structural.json':need(stream_file(out,path_for(n),FAIL[n])==v,'packed evidence changed')
   desc=pipe.digest_cipher(pending,cancel,deadline=end);need(desc['bytes']<=(1<<30)+(256<<20),'target ciphertext bound')
   cancel.check();need(time.monotonic()<=end and not os.path.lexists(cipher),'late/unsafe target publication')
   if report is not None:need(not os.path.lexists(out/'failure.json'),'actual failure appeared before publication')
   os.rename(pending,cipher);published=True;cancel.check();need(time.monotonic()<=end,'late target publication')
   return m['result']
 except BaseException:
  pending.unlink(missing_ok=True)
  if published:cipher.unlink(missing_ok=True)
  raise
 finally:
  for sig,old in previous.items():signal.signal(sig,old)
