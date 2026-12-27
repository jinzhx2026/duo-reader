"""Dormant D04 two-container purge durability, read-only after exclusive seed."""
import base64,hashlib,json,math,os,plistlib,re,subprocess as sp,sys,tempfile,time,types,uuid
from pathlib import Path
SOURCE='ci/d04-purge-durability-draft';FREEZE='63452ab3b7dd11ae38c886190506c486ec0b79c4';TREE='0d628a7c713c2604a531173fcc3863a484e41370'
PINS={SOURCE+'/prepare.py':'db77481e6e7f1c7776849ce79ce43c94fd932b7c94496556da1b7bd27a3fc580',SOURCE+'/fixture.py':'b70e6dc582d140a538308470c213487a2a0a9d85ab0209006b32e3385cea8412',SOURCE+'/D04PurgeDurabilityUITests.swift':'770f2817faeae89dd7eb102ca5282115301e1ba1787d79588d966e1122d2b867',SOURCE+'/test_check.py':'54862290429699d9599993f7c042d687a98a5576b1c0efa879e09a0760a454fa',
'ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f','ci/knowledge-two-files-host-draft/host.py':'4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07','ci/archive-live-host-draft/host.py':'944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699'}
BUNDLE='com.jin.duoreader';RUNNER=BUNDLE+'.uitests.xctrunner';SIM=['xcrun','simctl'];RT='com.apple.CoreSimulator.SimRuntime.iOS-27-3';TYPE='com.apple.CoreSimulator.SimDeviceType.iPhone-17';PREFIX='DuoD04Durable-'
STRICT={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def obj(b):
 def unique(rows):
  d={}
  for k,v in rows:need(k not in d,'duplicate JSON key');d[k]=v
  return d
 return json.loads(b,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def blob(b):return dict(bytes=len(b),sha256=sha(b),base64=base64.b64encode(b).decode())
def unblob(v,limit=1<<20):
 need(type(v) is dict and set(v)=={'bytes','sha256','base64'} and type(v['bytes']) is int and 0<v['bytes']<=limit and type(v['base64']) is str and len(v['base64'])==4*((v['bytes']+2)//3),'raw blob bounds')
 b=base64.b64decode(v['base64'],validate=True);need(blob(b)==v,'raw blob hash');return b
def num(x):need(type(x) in (int,float) and math.isfinite(x),'invalid epoch');return x
def uid(x):need(type(x) is str and str(uuid.UUID(x)).upper()==x.upper(),'invalid UUID');return x.upper()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n,pin):
 p=repo/n;b=p.read_bytes();need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and sha(b)==pin and b==git(repo,'show','HEAD:'+n),'exact reviewed source '+n);return b
def module(repo,n,pin,inject=None):
 b=exact(repo,n,pin);m=types.ModuleType('d04_durability_'+Path(n).stem);m.__file__=str(repo/n)
 if inject:m.__dict__.update(inject)
 exec(compile(b,m.__file__,'exec'),m.__dict__);return m
def modules(repo):
 repo=Path(repo).resolve();need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact official source freeze');git(repo,'merge-base','--is-ancestor',FREEZE,'HEAD')
 for n,pin in PINS.items():exact(repo,n,pin)
 need(git(repo,'ls-tree','-r','HEAD','--',SOURCE)==git(repo,'ls-tree','-r',FREEZE,'--',SOURCE),'exact complete fixture directory')
 pre=module(repo,SOURCE+'/prepare.py',PINS[SOURCE+'/prepare.py']);f=module(repo,SOURCE+'/fixture.py',PINS[SOURCE+'/fixture.py'])
 seed=f
 v=module(repo,'ci/exact-uuid-cleanup-v2-draft/cleanup.py',PINS['ci/exact-uuid-cleanup-v2-draft/cleanup.py'])
 h=module(repo,'ci/archive-live-host-draft/host.py',PINS['ci/archive-live-host-draft/host.py'])
 g=module(repo,'ci/knowledge-two-files-host-draft/host.py',PINS['ci/knowledge-two-files-host-draft/host.py'])
 return pre,f,seed,v,h,g
def inventory(raw,v):
 dev=obj(raw)['devices'];need(type(dev) is dict and RT in dev,'complete runtime inventory');rows={}
 for rt,values in dev.items():
  need(type(rt) is str and type(values) is list,'bad inventory shape')
  for row in values:
   u=v.identity(row['udid']);need(u not in rows and row.get('state') in v.STATES and type(row.get('name')) is str,'ambiguous inventory');rows[u]=(rt,row)
 return rows
class Lease:
 def __init__(self,v,prior_ids=()):
  self.v=v;self.name=PREFIX+str(uuid.uuid4());self.udid=None;self.issued=False;self.prior_ids={uid(x) for x in prior_ids};self.rows=[];self.lastRaw=None;self.beforeRaw=None;self.createdRaw=None;self.createReturn=None
 def cmd(self,*a,timeout=45):
  p=self.v.bounded_run([*SIM,*a],timeout=timeout,check=False,capture_output=True,text=True)
  out=self.v.decode(p.stdout)
  if p.returncode!=0:raise sp.CalledProcessError(p.returncode,[*SIM,*a])
  return out
 def inv(self):
  self.lastRaw=self.cmd('list','devices','-j').encode();return inventory(self.lastRaw,self.v)
 def create(self):
  rows=self.inv();self.beforeRaw=self.lastRaw;need(all(row['name']!=self.name for _,row in rows.values()),'dedicated name collision');self.issued=True
  raw=self.cmd('create',self.name,TYPE,RT,timeout=90).strip();u=uid(raw);need(u==raw and u.lower() not in rows and u not in self.prior_ids,'nonfresh returned device UUID')
  self.udid=u;self.createReturn=raw;need(self.row()['state']=='Shutdown','fresh created device not Shutdown');self.createdRaw=self.lastRaw;return u
 def row(self):
  need(self.udid is not None,'no verified device UUID');rows=self.inv();rt,row=rows[self.udid.lower()]
  need(rt==RT and row.get('name')==self.name and row.get('deviceTypeIdentifier')==TYPE and row.get('isAvailable') is True,'dedicated device identity')
  return row
 def cleanup(self):
  if self.udid is None:return dict(cleanupConfirmed=False,created=False,creationAttempted=self.issued)
  return self.v.cleanup(self.udid)
def native_class(g,h):
 class Native(g.Native):
  def __init__(self,lease,binaries,plugin,since):
   need(lease.issued and lease.udid is not None and set(binaries)=={BUNDLE,RUNNER} and all(h.digest(x) for x in (*binaries.values(),plugin)),'exact own installed binary pins')
   self.lease=lease;self.udid=lease.udid;self.name=lease.name;self.since=since;self.binaries=binaries;self.plugin=plugin;self.root=None;self.refresh()
  def command(self,*a):return self.lease.cmd(*a).strip()
  def refresh(self):
   row=self.lease.row();need(row['state']=='Booted','actual owned boot state')
   root=Path(row['dataPath']);need(root.parts[-2:]==(self.udid,'data') and root.resolve()==root and root.is_dir(),'actual device root')
   need(self.root is None or self.root==root,'device data root drift');self.root=root;return root
  def device(self):return self.root # explicit refresh at each checkpoint; app() independently binds exact UUID path via simctl
  def runner(self):
   exe=self.app(RUNNER,'app');plugin=exe.parent/'PlugIns/DuoReaderUITests.xctest'
   info=plistlib.loads(h.read(plugin,plugin/'Info.plist',1<<20));need(info['CFBundleIdentifier']==BUNDLE+'.uitests','actual plugin identity')
   name=info['CFBundleExecutable'];need(type(name) is str and Path(name).name==name and sha(h.read(plugin,plugin/name,256<<20))==self.plugin,'actual plugin binary hash')
   return self.app(RUNNER,'data')
 return Native
PS=['/bin/ps','-ww','-axo','pid=,comm=']
def target_executable(device,exe):
 device=Path(device);exe=Path(exe)
 need(device.is_absolute() and device.name=='data' and exe.is_absolute() and exe.parts[-2:]==('DuoReader.app','DuoReader') and exe.parent.parent.parent==device/'Containers/Bundle/Application','exact owned executable path')
 uid(exe.parent.parent.name);return str(exe)
def filtered_processes(raw,device,exe):
 path=target_executable(device,exe);rows=[];seen=set()
 for line in raw.decode('utf8','strict').splitlines():
  match=re.fullmatch(r'\s*(\d+)[ \t]+([^\n]+)',line)
  need(match is not None,'unparseable native process inventory')
  pid=int(match[1]);value=match[2];need(pid>0 and pid not in seen,'ambiguous native process inventory');seen.add(pid)
  if value.startswith(str(device)+'/') and value.endswith('/DuoReader.app/DuoReader'):
   need(value==path,'unexpected owned-device target executable');rows.append(dict(pid=pid,executable=value))
 return sorted(rows,key=lambda x:x['pid'])
def process(native,exe):
 begin=time.time();r=native.lease.v.bounded_run(PS,timeout=5,check=False,capture_output=True,text=False)
 need(r.returncode==0 and not r.stderr,'actual process inventory command failed')
 raw=r.stdout;need(type(raw) is bytes and 0<len(raw)<=4<<20,'bounded process inventory')
 rows=filtered_processes(raw,native.root,exe);end=time.time()
 return dict(command=PS,rc=0,start=begin,end=end,ownedRows=rows)
def process_ids(record,device,exe):
 need(type(record) is dict and set(record)=={'command','rc','start','end','ownedRows'} and record['command']==PS and type(record['rc']) is int and record['rc']==0 and num(record['start'])<=num(record['end']) and record['end']-record['start']<=8,'actual process query schema')
 path=target_executable(device,exe);rows=record['ownedRows'];need(type(rows) is list and len(rows)<=1,'ambiguous actual target processes')
 for x in rows:need(type(x) is dict and set(x)=={'pid','executable'} and type(x['pid']) is int and x['pid']>0 and x['executable']==path,'exact owned process row')
 return [x['pid'] for x in rows]
def stages(f,kind):return tuple(kind+'-'+p for p in f.PHASES)
def phase(kind,stage):
 need(stage.startswith(kind+'-'),'exact fixture phase prefix');return stage.removeprefix(kind+'-')
def rawset(data):return {n:blob(b) for n,b in data.items()}
def restore(data):return {n:unblob(b) for n,b in data.items()}
class Host:
 def __init__(self,h,f,native,kind,container,executable,out,test,deadline):
  self.h=h;self.f=f;self.native=native;self.kind=kind;self.container=container;self.out=out;self.test=test;self.deadline=deadline
  self.folder=None;self.prior={};self.rows={};self.executable=executable;self.first=None
 def guard(self,last=False):need((last or self.test.poll() is None) and time.monotonic()<self.deadline,'native XCTest ended/deadline')
 def inspect(self,stage):
  self.guard();h=self.h;root=self.native.runner();docs=root/'Documents';h.exact_path(docs,root)
  prefix='d04-purge-durable-'+self.kind+'-';folders=list(docs.glob(prefix+'*'));need(len(folders)<=1,'ambiguous runner session')
  if not folders:return None
  folder=folders[0];h.exact_path(folder,root);uid(folder.name.removeprefix(prefix));need(folder.is_dir() and (self.folder is None or folder==self.folder),'runner session drift');self.folder=folder
  past={n+x for n in self.prior for x in ('.request','.ack')};names={x.name for x in folder.iterdir()};p=folder/(stage+'.request')
  need(past<=names<=past|{p.name},'unexpected request/ACK inventory')
  for n,(raw,nonce) in self.prior.items():need(h.read(folder,folder/(n+'.request'),1024)==raw and h.read(folder,folder/(n+'.ack'),128)==nonce.encode(),'prior nonce drift')
  if p.name not in names:return None
  raw=h.read(folder,p,1024);q=obj(raw);need(set(q)=={'name','nonce','time'} and q['name']==stage and type(q['time']) is str,'actual request schema')
  nonce=q['nonce'];need(uid(nonce) not in {uid(x[1]) for x in self.prior.values()},'duplicate nonce')
  t=float(q['time']);mtime=p.stat().st_mtime;now=time.time();need(self.native.since<=t<=now+2 and now-t<=70 and abs(mtime-t)<=5,'stale/future nonce')
  return p,raw,nonce,t,mtime
 def snapshot(self,stage):
  need(self.native.app(BUNDLE,'app')==self.executable,'actual app executable changed');container=self.native.app(BUNDLE,'data');need(container==self.container,'actual prelaunch app container changed')
  return self.f.capture(container,self.kind,phase(self.kind,stage))
 def capture(self,stage,req):
  self.guard();h=self.h;p,raw,nonce,t,mtime=req;self.native.refresh()
  end=min(time.monotonic()+10,self.deadline);current=phase(self.kind,stage)
  while True:
   before=process(self.native,self.executable)
   try:state=self.snapshot(stage)
   except ValueError as exc:
    # Only bounded observed preference publication lag; no file writes or new app action.
    if str(exc) not in ('exact selected/survivor reading keys','exact persisted favorites/recent','exact persisted reading bytes/value') or time.monotonic()>=end or time.time()-t>=60:raise
    self.guard();time.sleep(.25);continue
   break
  time.sleep(.25);need(state==self.snapshot(stage),'actual durable raw drift')
  after=process(self.native,self.executable);ids=process_ids(before,self.native.root,self.executable)
  need(ids==process_ids(after,self.native.root,self.executable),'actual process changed during raw capture')
  if current=='launched':need(len(ids)==1,'actual launch process missing');self.first=ids[0]
  elif current=='action':need(ids==[self.first],'actual same first process')
  elif current=='stopped':need(ids==[],'actual target must be stopped')
  else:need(len(ids)==1 and ids[0]!=self.first,'actual relaunch must be new PID')
  row=dict(stage=stage,session=p.parent.name,appContainer=self.container.name,runnerContainer=p.parent.parent.parent.name,request=blob(raw),requestEpoch=t,requestMtime=mtime,observedAt=time.time(),raw=rawset(state),processBefore=before,processAfter=after)
  h.store(self.out,self.out/(stage+'.json'),canon(row),8<<20)
  self.guard();need(self.inspect(stage)==req and self.snapshot(stage)==state,'actual request/raw drift before ACK')
  last=process(self.native,self.executable);need(process_ids(last,self.native.root,self.executable)==ids and time.time()-t<75,'actual process/ACK deadline')
  ack=p.with_suffix('.ack');h.exact_path(ack,p.parent);fd,tmp=tempfile.mkstemp(prefix='.ack-',dir=p.parent)
  try:
   with os.fdopen(fd,'wb') as f:f.write(nonce.encode());f.flush();os.fsync(f.fileno())
   os.link(tmp,ack,follow_symlinks=False)
  finally:os.unlink(tmp)
  b=h.read(p.parent,ack,128);need(b==nonce.encode(),'actual ACK mismatch')
  a=dict(stage=stage,stateSHA256=sha(canon(row)),ack=blob(b),observedAt=time.time(),processFinal=last)
  h.store(self.out,self.out/(stage+'.ack.json'),canon(a),4096)
  self.rows[stage]=dict(state=row,ack=a);self.prior[stage]=(raw,nonce);self.guard(last=stage==stages(self.f,self.kind)[-1])
 def run(self):
  for stage in stages(self.f,self.kind):
   end=min(time.monotonic()+300,self.deadline)
   while time.monotonic()<end:
    try:q=self.inspect(stage)
    except (FileNotFoundError,sp.CalledProcessError):
     if self.folder is not None:raise
     q=None
    if q is not None:break
    time.sleep(.25)
   else:raise TimeoutError('actual checkpoint not observed')
   self.capture(stage,q)
  return self.rows
def replay(f,kind,rows,start,finish,device,executable,seedProcess,appContainer):
 need(type(rows) is dict and set(rows)==set(stages(f,kind)),'exact checkpoint inventory')
 need(type(seedProcess) is dict and set(seedProcess)=={'before','after'} and process_ids(seedProcess['before'],device,executable)==process_ids(seedProcess['after'],device,executable)==[] and num(seedProcess['before']['end'])<=num(seedProcess['after']['start'])<=num(seedProcess['after']['end'])<=num(start),'no prelaunch process around seed')
 session=None;runner=None;seen=set();previous=num(start);states={};first=None;app=uid(appContainer)
 for stage in stages(f,kind):
  item=rows[stage];need(type(item) is dict and set(item)=={'state','ack'},'checkpoint record shape');s=item['state'];a=item['ack']
  need(set(s)=={'stage','session','appContainer','runnerContainer','request','requestEpoch','requestMtime','observedAt','raw','processBefore','processAfter'} and set(a)=={'stage','stateSHA256','ack','observedAt','processFinal'} and s['stage']==a['stage']==stage and sha(canon(s))==a['stateSHA256'],'actual checkpoint binding')
  prefix='d04-purge-durable-'+kind+'-';name=s['session'];need(name.startswith(prefix) and session in (None,name),'runner session drift');uid(name.removeprefix(prefix));session=name
  currentRunner=uid(s['runnerContainer']);need(uid(s['appContainer'])==app and currentRunner!=app and runner in (None,currentRunner),'same actual app and runner containers');runner=currentRunner
  req=obj(unblob(s['request'],1024));need(set(req)=={'name','nonce','time'} and req['name']==stage and type(req['time']) is str,'actual request schema')
  n=uid(req['nonce']);need(n not in seen and unblob(a['ack'],128)==req['nonce'].encode(),'duplicate/wrong ACK');seen.add(n)
  t=num(s['requestEpoch']);mt=num(s['requestMtime']);cap=num(s['observedAt']);ack=num(a['observedAt'])
  before,after,last=s['processBefore'],s['processAfter'],a['processFinal']
  ids=process_ids(before,device,executable);need(ids==process_ids(after,device,executable)==process_ids(last,device,executable),'stable actual target process observation')
  need(float(req['time'])==t and abs(mt-t)<=5 and previous<=t<=num(before['start'])<=num(before['end'])<=num(after['start'])<=num(after['end'])<=cap<=num(last['start'])<=num(last['end'])<=ack<=num(finish)+2 and ack-t<=75,'actual checkpoint chronology')
  current=phase(kind,stage)
  if current=='launched':need(len(ids)==1,'actual launch process missing');first=ids[0]
  elif current=='action':need(ids==[first],'actual same first process')
  elif current=='stopped':need(ids==[],'actual target must be stopped')
  else:need(len(ids)==1 and ids[0]!=first,'actual different relaunch PID')
  previous=ack;states[current]=restore(s['raw']);f.verify(kind,current,states[current])
 return states
