"""Dormant D10 distinct synthetic startup host, read-only after seed."""
import base64,hashlib,json,math,os,plistlib,re,subprocess as sp,sys,tempfile,time,types,uuid
from pathlib import Path
SOURCE='ci/d10-startup-catalog-draft';FREEZE='e76bcc85b3da95b699cd3c037d0e49ee4b19e6b0';TREE='200fafbb87f776b82349dc6439c29e89c5cfbd9e'
PINS={SOURCE+'/prepare.py':'6c1c58183d783dd2dd828b32467799a5433af2630767c7fd074156fa189a6277',SOURCE+'/fixture.py':'0e52818368c6b2bc917f5c7ebbee25fe7f28e156f84112d01a5affc8eac922d8',SOURCE+'/seed.py':'31bb4f7364dff179805cb53c24e2182bbf9f41a7fba81866a894dc98b0d2d580',SOURCE+'/D10CatalogStartupUITests.swift':'34b6c1eecae3b85c7d2cc553f9ad35695117d148d93180f882e9e1f8db32e4de',
'ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f','ci/knowledge-two-files-host-draft/host.py':'4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07','ci/archive-live-host-draft/host.py':'944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699'}
BUNDLE='com.jin.duoreader';RUNNER=BUNDLE+'.uitests.xctrunner';SIM=['xcrun','simctl'];RT='com.apple.CoreSimulator.SimRuntime.iOS-27-3';TYPE='com.apple.CoreSimulator.SimDeviceType.iPhone-17';PREFIX='DuoD10Boundary-'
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
 b=exact(repo,n,pin);m=types.ModuleType('d10_boundary_'+Path(n).stem);m.__file__=str(repo/n)
 if inject:m.__dict__.update(inject)
 exec(compile(b,m.__file__,'exec'),m.__dict__);return m
def modules(repo):
 repo=Path(repo).resolve();need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact official source freeze');git(repo,'merge-base','--is-ancestor',FREEZE,'HEAD')
 for n,pin in PINS.items():exact(repo,n,pin)
 need(git(repo,'ls-tree','-r','HEAD','--',SOURCE)==git(repo,'ls-tree','-r',FREEZE,'--',SOURCE),'exact complete fixture directory')
 pre=module(repo,SOURCE+'/prepare.py',PINS[SOURCE+'/prepare.py']);f=module(repo,SOURCE+'/fixture.py',PINS[SOURCE+'/fixture.py'])
 prev=sys.modules.get('fixture');sys.modules['fixture']=f
 try:seed=module(repo,SOURCE+'/seed.py',PINS[SOURCE+'/seed.py'])
 finally:
  if prev is None:sys.modules.pop('fixture',None)
  else:sys.modules['fixture']=prev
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
def rawset(data):return {n:blob(b) for n,b in data.items()}
def restore(data):return {n:unblob(b) for n,b in data.items()}
class Host:
 def __init__(self,h,f,native,kind,container,out,test,deadline):
  self.h=h;self.f=f;self.native=native;self.kind=kind;self.container=container;self.out=out;self.test=test;self.deadline=deadline
  self.folder=None;self.prior={};self.rows={}
 def guard(self,last=False):need((last or self.test.poll() is None) and time.monotonic()<self.deadline,'native XCTest ended/deadline')
 def inspect(self,stage):
  self.guard();h=self.h;root=self.native.runner();docs=root/'Documents';h.exact_path(docs,root)
  prefix='d10-boundary-'+self.kind+'-';folders=list(docs.glob(prefix+'*'));need(len(folders)<=1,'ambiguous runner session')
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
  self.native.app(BUNDLE,'app');container=self.native.app(BUNDLE,'data');need(container==self.container,'actual prelaunch app container changed')
  return self.f.capture(container,self.kind,stage)
 def capture(self,stage,req):
  self.guard();h=self.h;p,raw,nonce,t,mtime=req;self.native.refresh();state=self.snapshot(stage);time.sleep(.25)
  need(state==self.snapshot(stage),'actual catalog/original drift')
  row=dict(stage=stage,session=p.parent.name,request=blob(raw),requestEpoch=t,requestMtime=mtime,observedAt=time.time(),raw=rawset(state))
  h.store(self.out,self.out/(stage+'.json'),canon(row),4<<20)
  self.guard();need(self.inspect(stage)==req and self.snapshot(stage)==state and time.time()-t<75,'actual request/catalog drift before ACK')
  ack=p.with_suffix('.ack');h.exact_path(ack,p.parent);fd,tmp=tempfile.mkstemp(prefix='.ack-',dir=p.parent)
  try:
   with os.fdopen(fd,'wb') as f:f.write(nonce.encode());f.flush();os.fsync(f.fileno())
   os.link(tmp,ack,follow_symlinks=False)
  finally:os.unlink(tmp)
  b=h.read(p.parent,ack,128);need(b==nonce.encode(),'actual ACK mismatch')
  a=dict(stage=stage,stateSHA256=sha(canon(row)),ack=blob(b),observedAt=time.time())
  h.store(self.out,self.out/(stage+'.ack.json'),canon(a),4096)
  self.rows[stage]=dict(state=row,ack=a);self.prior[stage]=(raw,nonce);self.guard(last=stage==self.f.STAGES[self.kind][-1])
 def run(self):
  for stage in self.f.STAGES[self.kind]:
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
def replay(f,kind,rows,start,finish):
 need(type(rows) is dict and set(rows)==set(f.STAGES[kind]),'exact checkpoint inventory')
 session=None;seen=set();previous=num(start);states={}
 for stage in f.STAGES[kind]:
  item=rows[stage];need(type(item) is dict and set(item)=={'state','ack'},'checkpoint record shape');s=item['state'];a=item['ack']
  need(set(s)=={'stage','session','request','requestEpoch','requestMtime','observedAt','raw'} and set(a)=={'stage','stateSHA256','ack','observedAt'} and s['stage']==a['stage']==stage and sha(canon(s))==a['stateSHA256'],'actual checkpoint binding')
  prefix='d10-boundary-'+kind+'-';name=s['session'];need(name.startswith(prefix) and session in (None,name),'runner session drift');uid(name.removeprefix(prefix));session=name
  req=obj(unblob(s['request'],1024));need(set(req)=={'name','nonce','time'} and req['name']==stage and type(req['time']) is str,'actual request schema')
  n=uid(req['nonce']);need(n not in seen and unblob(a['ack'],128)==req['nonce'].encode(),'duplicate/wrong ACK');seen.add(n)
  t=num(s['requestEpoch']);mt=num(s['requestMtime']);cap=num(s['observedAt']);ack=num(a['observedAt'])
  need(float(req['time'])==t and abs(mt-t)<=5 and previous<=t<=cap<=ack<=num(finish)+2 and ack-t<=75,'actual checkpoint chronology')
  previous=ack;states[stage]=restore(s['raw'])
 return f.verify_sequence(kind,states)
