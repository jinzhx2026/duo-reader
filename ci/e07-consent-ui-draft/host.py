"""Dormant actual simulator-side read-only E07 state/nonce ACK controller.
No app launch, model API, preference write, seed, recorder or receipt.
"""
import os,time,types,tempfile,subprocess as sp
from pathlib import Path
import state as s
GENERIC='ci/knowledge-two-files-host-draft/host.py'
GENERIC_SHA='4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07'
PRIMITIVES='ci/archive-live-host-draft/host.py'
PRIMITIVES_SHA='944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699'
BUNDLE='com.jin.duoreader';RUNNER=BUNDLE+'.uitests.xctrunner'
CASE='DuoReaderUITests/LocalInsightConsentUITests/testNormalConsentRevocationWithoutInference'
def module(repo,n,d):
 p=repo/n;raw=p.read_bytes();s.need(p.resolve()==p and p.is_file() and s.sha(raw)==d,'exact reviewed host source drift')
 m=types.ModuleType('e07_'+p.stem);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def native_class(repo):
 h=module(repo,PRIMITIVES,PRIMITIVES_SHA);g=module(repo,GENERIC,GENERIC_SHA)
 class Native(g.Native):
  def __init__(self,lease,since,binaries,plugin):
   s.need(lease.issued and lease.name.startswith('DuoE07-') and h.uid(lease.udid)==lease.udid,'actual dedicated E07 lease')
   h.uid(lease.name.removeprefix('DuoE07-'));self.udid=lease.udid;self.name=lease.name;self.since=since;self.binaries=binaries;self.plugin=plugin
   s.need(set(binaries)=={BUNDLE,RUNNER} and all(h.digest(x) for x in binaries.values()) and h.digest(plugin),'actual E07 binary pins')
   self.root=self.device()
   s.need(self.command('getenv',self.udid,'SIMULATOR_RUNTIME_VERSION')=='27.3' and self.command('getenv',self.udid,'SIMULATOR_MODEL_IDENTIFIER')=='iPhone18,3','actual E07 runtime/model')
  def runner(self):
   exe=self.app(RUNNER,'app');root=exe.parent/'PlugIns/DuoReaderUITests.xctest';h.exact_path(root,self.root)
   import plistlib
   info=plistlib.loads(h.read(root,root/'Info.plist',1<<20));s.need(info['CFBundleIdentifier']==BUNDLE+'.uitests','actual plugin identity')
   binary=info['CFBundleExecutable'];s.need(Path(binary).name==binary and h.sha(h.read(root,root/binary,256<<20))==self.plugin,'actual plugin hash')
   return self.app(RUNNER,'data')
  def snapshot(self):
   self.app(BUNDLE,'app');root=self.app(BUNDLE,'data');p=root/'Library/Preferences'/(BUNDLE+'.plist');h.exact_path(p,root)
   raw=h.read(root,p,4<<20) if p.exists() else b''
   return raw,s.snapshot(raw)
  def preflight(self):
   _,snap=self.snapshot();s.need(snap=={'token':None,'records':{}},'not fresh E07 app preferences')
 return h,Native
class Host:
 def __init__(self,h,native,out,test,recorder,deadline):
  self.h=h;self.native=native;self.out=Path(out).resolve();h.private_dir(self.out)
  self.root=self.out/'e07-state';self.root.mkdir(mode=0o700);self.test=test;self.recorder=recorder;self.deadline=deadline
  self.folder=None;self.prior={};self.rows={};self.total=0
  self.put('session.json',s.canonical(dict(case=CASE,udid=native.udid,name=native.name,since=native.since,binaries=native.binaries,pluginSHA256=native.plugin)))
 def put(self,n,b):
  self.total+=len(b);s.need(self.total<=64<<20,'private E07 evidence total');self.h.store(self.root,self.root/n,b,9<<20)
 def guard(self,final=False):
  s.need((final or self.test.poll() is None) and self.recorder.poll() is None and time.monotonic()<self.deadline,'native E07 test/recording stopped')
 def inspect(self,stage):
  self.guard();h=self.h;root=self.native.runner();docs=root/'Documents';h.exact_path(docs,root)
  files=list(docs.glob('e07-consent-*'));s.need(len(files)<=1,'ambiguous E07 runner session')
  if not files:return None
  folder=files[0];h.exact_path(folder,root);h.uid(folder.name.removeprefix('e07-consent-'));s.need(folder.is_dir() and (self.folder is None or folder==self.folder),'runner session drift');self.folder=folder
  past={n+e for n in self.prior for e in ('.request','.ack')};names={x.name for x in folder.iterdir()};p=folder/(stage+'.request')
  s.need(past<=names<=past|{p.name},'unexpected E07 request/ACK inventory')
  for n,(raw,nonce) in self.prior.items():
   s.need(h.read(folder,folder/(n+'.request'),1024)==raw and h.read(folder,folder/(n+'.ack'),128)==nonce.encode(),'prior actual E07 request/ACK drift')
  if p.name not in names:return None
  raw=h.read(folder,p,1024);q=s.obj(raw);s.need(set(q)=={'name','nonce','time','mode'} and q['name']==stage and type(q['time']) is str,'actual E07 request schema')
  nonce=q['nonce'];token=h.uid(nonce);s.need(token not in {h.uid(x[1]) for x in self.prior.values()},'duplicate E07 nonce')
  t=float(q['time']);mtime=p.stat().st_mtime;now=time.time();s.need(self.native.since<=t<=now+2 and now-t<=70 and abs(mtime-t)<=5,'stale/future E07 request')
  return p,raw,nonce,t,mtime,q['mode']
 def capture(self,stage,r):
  self.guard();h=self.h;prefs,snap=self.native.snapshot();time.sleep(.25);s.need((prefs,snap)==self.native.snapshot(),'actual E07 prefs not stable')
  p,raw,nonce,t,mtime,mode=r;rows=dict(self.rows,**{stage:dict(mode=mode,snapshot=snap)});s.validate_prefix(rows)
  evidence=s.canonical(dict(stage=stage,session=p.parent.name,request=s.blob(raw),requestEpoch=t,requestMtime=mtime,observedAt=time.time(),prefs=s.blob(prefs),state=rows[stage]))
  self.put(stage+'.json',evidence)
  self.guard();s.need(self.inspect(stage)==r and self.native.snapshot()==(prefs,snap) and time.time()-t<75,'actual E07 state/request changed before ACK')
  ack=p.with_suffix('.ack');h.exact_path(ack,p.parent);fd,tmp=tempfile.mkstemp(prefix='.ack-',dir=p.parent)
  try:
   with os.fdopen(fd,'wb') as f:f.write(nonce.encode());f.flush();os.fsync(f.fileno())
   os.link(tmp,ack,follow_symlinks=False)
  finally:os.unlink(tmp)
  actual=h.read(p.parent,ack,128);s.need(actual==nonce.encode(),'actual E07 ACK mismatch')
  self.put(stage+'.ack.json',s.canonical(dict(stage=stage,stateSHA256=s.sha(evidence),ack=s.blob(actual),observedAt=time.time())))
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
   s.need(r is not None,'missing actual E07 request');self.capture(stage,r)
  return s.validate_prefix(self.rows)

def replay(h,out,identity):
 """Exact bounded receiver-side state/nonce replay; no native or optical claim."""
 root=Path(out).resolve()/'e07-state';h.private_dir(root);total=0
 names={'session.json'}|{n+x for n in s.STAGES for x in ('.json','.ack.json')}
 s.need({p.name for p in root.iterdir()}==names,'actual seven-stage inventory')
 seen={};def_saved={}
 def raw(n,limit):
  nonlocal total
  p=root/n;s.need(p.stat().st_mode&0o077==0,'nonprivate E07 state evidence')
  b=h.read(root,p,limit);total+=len(b);s.need(total<=64<<20,'replay evidence total bound');def_saved[n]=s.sha(b);return b
 session=s.obj(raw('session.json',64<<10));s.need(session==identity and set(session)=={'case','udid','name','since','binaries','pluginSHA256'} and session['case']==CASE,'actual E07 identity mismatch')
 h.uid(session['udid']);h.uid(session['name'].removeprefix('DuoE07-'));s.need(session['name'].startswith('DuoE07-') and set(session['binaries'])=={BUNDLE,RUNNER} and all(h.digest(v) for v in (*session['binaries'].values(),session['pluginSHA256'])),'exact actual E07 binary/device identity')
 import math
 def num(x):s.need(type(x) in (int,float) and math.isfinite(x),'invalid checkpoint time');return x
 rows={};folder=None;previous=0;times={}
 for n in s.STAGES:
  b=raw(n+'.json',9<<20);v=s.obj(b);a=s.obj(raw(n+'.ack.json',4096))
  s.need(set(v)=={'stage','session','request','requestEpoch','requestMtime','observedAt','prefs','state'} and v['stage']==n,'actual E07 replay schema')
  sid=v['session'];s.need(type(sid) is str and sid.startswith('e07-consent-'),'runner session identity');h.uid(sid.removeprefix('e07-consent-'))
  if folder is None:folder=sid
  s.need(folder==sid,'runner session changed')
  req=s.unblob(v['request'],1024);q=s.obj(req)
  s.need(set(q)=={'name','nonce','time','mode'} and q['name']==n and type(q['time']) is str and q['mode']==v['state']['mode'],'actual stage request binding')
  nonce=h.uid(q['nonce']);s.need(nonce not in seen,'duplicate actual E07 nonce');seen[nonce]=1
  t=float(q['time']);captured=num(v['observedAt']);observed=num(a['observedAt'])
  s.need(num(session['since'])<=t==num(v['requestEpoch']) and previous<t<=captured<=observed and observed-t<=75 and abs(num(v['requestMtime'])-t)<=5,'actual E07 stage chronology');previous=t
  s.need(set(a)=={'stage','stateSHA256','ack','observedAt'} and a['stage']==n and a['stateSHA256']==s.sha(b) and s.unblob(a['ack'],128)==q['nonce'].encode(),'actual E07 ACK bytes')
  prefs=s.unblob(v['prefs'],4<<20,empty=True);s.need(s.snapshot(prefs)==v['state']['snapshot'],'actual raw preference snapshot mismatch')
  rows[n]=v['state'];times[n]=(t,captured,observed)
 result=s.validate_prefix(rows)
 s.need({p.name for p in root.iterdir()}==names,'replay inventory drift')
 for n,d in def_saved.items():s.need(s.sha(h.read(root,root/n,9<<20))==d,'actual E07 evidence changed after replay')
 return dict(result,checkpointEpochs=times)
