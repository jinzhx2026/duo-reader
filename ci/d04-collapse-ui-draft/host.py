"""Dormant actual D04 collapse host; writes only ACK to exact XCTest runner."""
import os,time,types,tempfile,subprocess as sp
from pathlib import Path
import state as s
GENERIC='ci/knowledge-two-files-host-draft/host.py';GENERIC_SHA='4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07'
PRIMITIVES='ci/archive-live-host-draft/host.py';PRIMITIVES_SHA='944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699'
BUNDLE='com.jin.duoreader';RUNNER=BUNDLE+'.uitests.xctrunner';CASE='DuoReaderUITests/D04LastACollapseTests/testPhoneSelectedLastAArchiveClampsToUnfilteredGround'
def module(repo,n,d):
 p=repo/n;raw=p.read_bytes();s.need(p.resolve()==p and p.is_file() and s.sha(raw)==d,'exact reviewed host input drift');m=types.ModuleType('d04_collapse_'+p.stem);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def native_class(repo):
 h=module(repo,PRIMITIVES,PRIMITIVES_SHA);g=module(repo,GENERIC,GENERIC_SHA)
 class Native(g.Native):
  def __init__(self,lease,since,binaries,plugin):
   s.need(lease.issued and lease.name.startswith('DuoD04Collapse-') and h.uid(lease.udid)==lease.udid,'actual dedicated ordinary phone lease')
   h.uid(lease.name.removeprefix('DuoD04Collapse-'));self.udid=lease.udid;self.name=lease.name;self.since=since;self.binaries=binaries;self.plugin=plugin;self.fixture=None
   s.need(set(binaries)=={BUNDLE,RUNNER} and all(h.digest(x) for x in binaries.values()) and h.digest(plugin),'actual binary pins');self.root=self.device()
   s.need(self.command('getenv',self.udid,'SIMULATOR_RUNTIME_VERSION')=='27.3' and self.command('getenv',self.udid,'SIMULATOR_MODEL_IDENTIFIER')=='iPhone18,3','actual ordinary phone model/runtime')
  def runner(self):
   exe=self.app(RUNNER,'app');root=exe.parent/'PlugIns/DuoReaderUITests.xctest';h.exact_path(root,self.root)
   import plistlib
   info=plistlib.loads(h.read(root,root/'Info.plist',1<<20));s.need(info['CFBundleIdentifier']==BUNDLE+'.uitests','actual test plugin identity')
   binary=info['CFBundleExecutable'];s.need(Path(binary).name==binary and h.sha(h.read(root,root/binary,256<<20))==self.plugin,'actual native plugin hash');return self.app(RUNNER,'data')
  def roots(self):
   self.app(BUNDLE,'app');p=self.app(BUNDLE,'data');tmp=p/'tmp';h.exact_path(tmp,p)
   fixtures=list(tmp.glob('FiveRacks-*')) if tmp.exists() else []
   s.need(len(fixtures)<=1,'ambiguous actual disposable D04 fixture');return tmp,fixtures
  def preflight(self):
   _,rows=self.roots();s.need(not rows,'preexisting D04 disposable fixture')
  def snapshot(self):
   tmp,rows=self.roots();s.need(len(rows)==1,'actual fixture missing');root=rows[0];h.exact_path(root,tmp)
   sid=root.name.removeprefix('FiveRacks-');h.uid(sid);s.need(root.is_dir() and (self.fixture is None or self.fixture==root),'actual fixture identity changed');self.fixture=root
   cat=h.read(root,root/'index.json',2<<20);paths=[p for p in root.iterdir() if p.suffix.lower() in ('.txt','.epub','.pdf','.docx')]
   raw={p.name:h.read(root,p,1<<20) for p in paths}
   return dict(fixture=root.name,**s.snapshot(cat,raw))
 return h,Native
class Host:
 def __init__(self,h,native,out,test,recorder,deadline):
  self.h=h;self.native=native;self.out=Path(out).resolve();h.private_dir(self.out);self.root=self.out/'d04-collapse-state';self.root.mkdir(mode=0o700)
  self.test=test;self.recorder=recorder;self.deadline=deadline;self.folder=None;self.prior={};self.rows={};self.total=0;self.fixture=None
  self.put('session.json',s.canonical(dict(case=CASE,udid=native.udid,name=native.name,since=native.since,binaries=native.binaries,pluginSHA256=native.plugin)))
 def put(self,n,b):
  self.total+=len(b);s.need(self.total<=32<<20,'private D04 state evidence bound');self.h.store(self.root,self.root/n,b,8<<20)
 def guard(self,final=False):s.need((final or self.test.poll() is None) and self.recorder.poll() is None and time.monotonic()<self.deadline,'actual test/recording stopped')
 def inspect(self,stage):
  self.guard();h=self.h;root=self.native.runner();docs=root/'Documents';h.exact_path(docs,root)
  fs=list(docs.glob('d04-collapse-*'));s.need(len(fs)<=1,'ambiguous runner session')
  if not fs:return None
  folder=fs[0];h.exact_path(folder,root);h.uid(folder.name.removeprefix('d04-collapse-'));s.need(folder.is_dir() and (self.folder is None or self.folder==folder),'actual runner session drift');self.folder=folder
  prior={n+e for n in self.prior for e in ('.request','.ack')};p=folder/(stage+'.request');names={x.name for x in folder.iterdir()}
  s.need(prior<=names<=prior|{p.name},'unexpected D04 request/ACK inventory')
  for n,(raw,nonce) in self.prior.items():s.need(h.read(folder,folder/(n+'.request'),1024)==raw and h.read(folder,folder/(n+'.ack'),128)==nonce.encode(),'prior D04 request/ACK changed')
  if p.name not in names:return None
  raw=h.read(folder,p,1024);q=s.obj(raw);s.need(set(q)=={'name','nonce','time'} and q['name']==stage and type(q['time']) is str,'actual D04 request')
  nonce=q['nonce'];token=h.uid(nonce);s.need(token not in {h.uid(x[1]) for x in self.prior.values()},'duplicate nonce')
  t=float(q['time']);mtime=p.stat().st_mtime;now=time.time();s.need(self.native.since<=t<=now+2 and now-t<=70 and abs(mtime-t)<=5,'stale/future D04 request')
  return p,raw,nonce,t,mtime
 def capture(self,stage,r):
  self.guard();h=self.h;whole=self.native.snapshot();time.sleep(.25);s.need(whole==self.native.snapshot(),'actual D04 snapshot unstable')
  fixture=whole['fixture'];s.need(self.fixture is None or fixture==self.fixture,'actual fixture changed');self.fixture=fixture
  snap={k:v for k,v in whole.items() if k!='fixture'};rows=dict(self.rows,**{stage:snap});s.validate_prefix(rows)
  p,raw,nonce,t,mtime=r;ev=s.canonical(dict(stage=stage,session=p.parent.name,fixture=fixture,request=s.blob(raw),requestEpoch=t,requestMtime=mtime,observedAt=time.time(),snapshot=snap));self.put(stage+'.json',ev)
  self.guard();s.need(self.inspect(stage)==r and self.native.snapshot()==whole and time.time()-t<75,'actual D04 state/request changed before ACK')
  ack=p.with_suffix('.ack');h.exact_path(ack,p.parent);fd,tmp=tempfile.mkstemp(prefix='.ack-',dir=p.parent)
  try:
   with os.fdopen(fd,'wb') as f:f.write(nonce.encode());f.flush();os.fsync(f.fileno())
   os.link(tmp,ack,follow_symlinks=False)
  finally:os.unlink(tmp)
  actual=h.read(p.parent,ack,128);s.need(actual==nonce.encode(),'actual ACK mismatch')
  self.put(stage+'.ack.json',s.canonical(dict(stage=stage,stateSHA256=s.sha(ev),ack=s.blob(actual),observedAt=time.time())))
  self.rows=rows;self.prior[stage]=(raw,nonce);self.guard(final=stage==s.STAGES[-1])
 def run(self):
  for stage in s.STAGES:
   end=time.monotonic()+300;r=None
   while time.monotonic()<end:
    try:r=self.inspect(stage)
    except (FileNotFoundError,sp.CalledProcessError):
     if self.folder is not None:raise
    if r is not None:break
    time.sleep(.25)
   s.need(r is not None,'missing actual D04 request');self.capture(stage,r)
  return s.validate_prefix(self.rows)

def replay(h,out,identity):
 root=Path(out).resolve()/'d04-collapse-state';h.private_dir(root);total=0;used={}
 names={'session.json'}|{n+x for n in s.STAGES for x in ('.json','.ack.json')}
 s.need({p.name for p in root.iterdir()}==names,'actual collapse state inventory')
 def read(n,limit):
  nonlocal total
  p=root/n;s.need(p.stat().st_mode&0o077==0,'nonprivate state evidence');b=h.read(root,p,limit);total+=len(b);s.need(total<=32<<20,'private state total bound');used[n]=s.sha(b);return b
 session=s.obj(read('session.json',64<<10));s.need(session==identity and set(session)=={'case','udid','name','since','binaries','pluginSHA256'} and session['case']==CASE,'actual collapse session identity')
 h.uid(session['udid']);s.need(session['name'].startswith('DuoD04Collapse-') and set(session['binaries'])=={BUNDLE,RUNNER} and all(h.digest(v) for v in (*session['binaries'].values(),session['pluginSHA256'])),'actual binary/phone identity')
 h.uid(session['name'].removeprefix('DuoD04Collapse-'))
 import math
 def num(x):s.need(type(x) in (int,float) and math.isfinite(x),'invalid actual epoch');return x
 rows={};seen=set();previous=0;folder=fixture=None;times={}
 for n in s.STAGES:
  raw=read(n+'.json',8<<20);v=s.obj(raw);a=s.obj(read(n+'.ack.json',4096))
  s.need(set(v)=={'stage','session','fixture','request','requestEpoch','requestMtime','observedAt','snapshot'} and v['stage']==n,'actual collapse replay schema')
  sid=v['session'];fid=v['fixture'];s.need(type(sid) is str and sid.startswith('d04-collapse-') and type(fid) is str and fid.startswith('FiveRacks-'),'actual runner/fixture identity')
  h.uid(sid.removeprefix('d04-collapse-'));h.uid(fid.removeprefix('FiveRacks-'))
  if folder is None:folder=sid;fixture=fid
  s.need((sid,fid)==(folder,fixture),'actual fixture/session changed')
  q=s.obj(s.unblob(v['request'],1024));s.need(set(q)=={'name','nonce','time'} and q['name']==n and type(q['time']) is str,'actual stage request')
  nonce=h.uid(q['nonce']);s.need(nonce not in seen,'duplicate nonce');seen.add(nonce)
  t=float(q['time']);cap=num(v['observedAt']);ack=num(a['observedAt'])
  s.need(num(session['since'])<=t==num(v['requestEpoch']) and previous<t<=cap<=ack and ack-t<=75 and abs(num(v['requestMtime'])-t)<=5,'actual stage timing');previous=cap
  s.need(set(a)=={'stage','stateSHA256','ack','observedAt'} and a['stage']==n and a['stateSHA256']==s.sha(raw) and s.unblob(a['ack'],128)==q['nonce'].encode(),'actual ACK bytes')
  rows[n]=v['snapshot'];times[n]=(t,cap,ack)
 result=s.validate_prefix(rows)
 s.need({p.name for p in root.iterdir()}==names,'actual collapse state inventory drift')
 for n,d in used.items():s.need(s.sha(h.read(root,root/n,8<<20))==d,'actual collapse state changed after replay')
 return dict(result,fixture=fixture,checkpointEpochs=times)
