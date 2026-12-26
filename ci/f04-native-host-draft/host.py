"""Actual F04 private read-only checkpoint host. No product writes or fake ACK."""
import hashlib,json,os,plistlib,subprocess as sp,tempfile,time,types,uuid
from pathlib import Path
import state as st
PINS={'ci/archive-live-host-draft/host.py':'944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699','ci/knowledge-two-files-host-draft/host.py':'4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07'}
BUNDLE='com.jin.duoreader';RUNNER=BUNDLE+'.uitests.xctrunner';CASE='DuoReaderUITests/DecisionFailClosedTests/testUnreadableDecisionHidesManualGroup'
LIMITS={'catalog':2<<20,'fixture':2<<20,'prefs':4<<20,'decision':64<<10,**{d:1024*1024 for d in st.ORIGINALS}}
def module(repo,p):
 f=repo/p;data=f.read_bytes();st.need(f.resolve()==f and st.sha(data)==PINS[p],'reviewed host source drift');m=types.ModuleType('f04_'+f.stem);m.__file__=str(f);exec(compile(data,str(f),'exec'),m.__dict__);return m
def native_class(repo,h):
 g=module(repo,'ci/knowledge-two-files-host-draft/host.py')
 class Native(g.Native):
  def __init__(self,lease,since,binaries,plugin):
   st.need(lease.issued and lease.name.startswith('DuoF04-') and h.uid(lease.udid)==lease.udid,'actual dedicated F04 lease')
   h.uid(lease.name.removeprefix('DuoF04-'));self.udid=lease.udid;self.name=lease.name;self.since=since;self.binaries=binaries;self.plugin=plugin
   st.need(set(binaries)=={BUNDLE,RUNNER} and all(h.digest(x) for x in binaries.values()) and h.digest(plugin),'actual binary pin identity');self.root=self.device()
   st.need(self.command('getenv',self.udid,'SIMULATOR_RUNTIME_VERSION')=='27.3' and self.command('getenv',self.udid,'SIMULATOR_MODEL_IDENTIFIER')=='iPhone18,3','actual device model/runtime')
  def preflight(self):
   self.app(BUNDLE,'app');p=self.app(BUNDLE,'data');root=p/'Library/Application Support/IsolatedF04Invalid'
   h.exact_path(root,p);st.need(not root.exists(),'preexisting F04 fixture directory')
   fixture=p/'Documents/f04-acceptance-before.plist';h.exact_path(fixture,p);st.need(not fixture.exists(),'preexisting F04 baseline')
   pref=p/'Library/Preferences'/(BUNDLE+'.plist');h.exact_path(pref,p)
   if pref.exists():st.need(not any(k.startswith('owned.') for k in plistlib.loads(h.read(p,pref,4<<20))),'preexisting F04 records')
  def runner(self):
   exe=self.app(RUNNER,'app');root=exe.parent/'PlugIns/DuoReaderUITests.xctest';h.exact_path(root,self.root)
   info=plistlib.loads(h.read(root,root/'Info.plist',1<<20));st.need(info['CFBundleIdentifier']==BUNDLE+'.uitests','actual F04 plugin ID');binary=info['CFBundleExecutable'];st.need(Path(binary).name==binary and h.sha(h.read(root,root/binary,256<<20))==self.plugin,'actual F04 plugin hash');return self.app(RUNNER,'data')
  def snapshot(self):
   p=self.app(BUNDLE,'data');root=p/'Library/Application Support/IsolatedF04Invalid';h.exact_path(root,p)
   rows={'catalog':root/'index.json','fixture':p/'Documents/f04-acceptance-before.plist','prefs':p/'Library/Preferences'/(BUNDLE+'.plist'),'decision':root/'citation-decisions-v1.json',**{d:root/(d+'.epub') for d in st.ORIGINALS}}
   actual={x.name for x in root.iterdir() if x.suffix in ('.txt','.epub','.pdf','.docx')};st.need(actual=={d+'.epub' for d in st.ORIGINALS},'unexpected actual F04 sources')
   return {k:h.read(p,v,LIMITS[k]) for k,v in rows.items()}
 return Native
class Host:
 def __init__(self,h,native,out,test,recorder,deadline):
  self.h=h;self.native=native;self.out=Path(out);h.private_dir(self.out);self.test=test;self.recorder=recorder;self.deadline=deadline;self.folder=None;self.prior={};self.snapshots={}
  self.evidence=self.out/'f04-state';self.evidence.mkdir(mode=0o700);self.total=0
  self.put(self.evidence/'session.json',st.canonical(dict(case=CASE,udid=native.udid,name=native.name,since=native.since,binaries=native.binaries,pluginSHA256=native.plugin)))
 def put(self,p,b):
  self.total+=len(b);st.need(self.total<=48<<20,'private F04 evidence total bound');self.h.store(self.evidence,p,b,16<<20)
 def guard(self,final=False):st.need((final or self.test.poll() is None) and self.recorder.poll() is None and time.monotonic()<self.deadline,'actual test/recorder expired')
 def inspect(self,stage):
  self.guard();h=self.h;root=self.native.runner();docs=root/'Documents';h.exact_path(docs,root)
  folders=list(docs.glob('f04-native-*'));st.need(len(folders)<=1,'ambiguous actual F04 runner sessions')
  if not folders:return None
  folder=folders[0];h.exact_path(folder,root);h.uid(folder.name.removeprefix('f04-native-'));st.need(folder.is_dir() and (self.folder is None or folder==self.folder),'actual runner session drift');self.folder=folder
  previous={n+ext for n in self.prior for ext in ('.request','.ack')};names={x.name for x in folder.iterdir()};req=folder/(stage+'.request')
  st.need(previous<=names<=previous|{req.name},'unexpected F04 request/ACK inventory')
  for n,(raw,nonce) in self.prior.items():st.need(h.read(folder,folder/(n+'.request'),1024)==raw and h.read(folder,folder/(n+'.ack'),128)==nonce.encode(),'actual prior ACK/request changed')
  if req.name not in names:return None
  raw=h.read(folder,req,1024);obj=st.jsonobj(raw);st.need(set(obj)=={'name','nonce','time'} and obj['name']==stage and type(obj['time']) is str,'actual F04 request schema')
  nonce=obj['nonce'];token=h.uid(nonce);st.need(token not in {h.uid(x[1]) for x in self.prior.values()},'duplicate F04 nonce')
  t=float(obj['time']);now=time.time();mtime=req.stat().st_mtime;st.need(self.native.since<=t<=now+2 and now-t<=70 and abs(mtime-t)<=5,'stale/future F04 request')
  return req,raw,nonce,t,mtime
 def capture(self,stage,r):
  h=self.h;self.guard();snapshot=self.native.snapshot();time.sleep(.25);st.need(snapshot==self.native.snapshot(),'actual F04 state unstable')
  snaps=dict(self.snapshots,**{stage:snapshot});st.validate_prefix(snaps);path,raw,nonce,t,mtime=r
  evidence=st.canonical(dict(stage=stage,session=path.parent.name,request=st.blob(raw),requestEpoch=t,requestMtime=mtime,observedAt=time.time(),snapshot={k:st.blob(v) for k,v in snapshot.items()}))
  self.put(self.evidence/(stage+'.json'),evidence)
  self.guard();st.need(self.inspect(stage)==r and self.native.snapshot()==snapshot and time.time()-t<75,'actual F04 state/request changed before ACK')
  st.validate_prefix(snaps);ack=path.with_suffix('.ack');h.exact_path(ack,path.parent);fd,tmp=tempfile.mkstemp(prefix='.ack-',dir=path.parent)
  try:
   with os.fdopen(fd,'wb') as f:f.write(nonce.encode());f.flush();os.fsync(f.fileno())
   os.link(tmp,ack,follow_symlinks=False)
  finally:os.unlink(tmp)
  actual=h.read(path.parent,ack,128);st.need(actual==nonce.encode(),'actual F04 ACK mismatch')
  self.put(self.evidence/(stage+'.ack.json'),st.canonical(dict(stage=stage,ack=st.blob(actual),stateSHA256=st.sha(evidence),observedAt=time.time())))
  self.prior[stage]=(raw,nonce);self.snapshots=snaps;self.guard(final=stage==st.STAGES[-1])
 def run(self):
  for stage in st.STAGES:
   end=time.monotonic()+300;r=None
   while time.monotonic()<end:
    try:r=self.inspect(stage)
    except (FileNotFoundError,sp.CalledProcessError):
     if self.folder is not None:raise
    if r is not None:break
    time.sleep(.25)
   st.need(r is not None,'missing actual F04 checkpoint');self.capture(stage,r)
  return st.validate_prefix(self.snapshots)

def replay(h,out,identity):
 root=Path(out).resolve()/'f04-state';h.private_dir(root)
 st.need({p.name for p in root.iterdir()}=={'session.json'}|{n+x for n in st.STAGES for x in ('.json','.ack.json')},'actual F04 checkpoint inventory')
 def get(name,limit):
  p=root/name;st.need(p.stat().st_mode&0o077==0,'nonprivate F04 evidence');return h.read(root,p,limit)
 session=st.jsonobj(get('session.json',64<<10));st.need(session==identity and session['case']==CASE,'actual F04 session identity')
 stages={};seen=set();folder=None;prior=0;times={}
 for stage in st.STAGES:
  raw=get(stage+'.json',16<<20);v=st.jsonobj(raw);a=st.jsonobj(get(stage+'.ack.json',4096));st.need(set(v)=={'stage','session','request','requestEpoch','requestMtime','observedAt','snapshot'} and v['stage']==stage,'actual F04 state schema')
  sid=v['session'];st.need(type(sid) is str and sid.startswith('f04-native-'),'actual F04 runner session');h.uid(sid.removeprefix('f04-native-'))
  if folder is None:folder=sid
  st.need(sid==folder,'actual F04 runner session drift')
  q=st.jsonobj(st.decode(v['request'],1024));st.need(set(q)=={'name','nonce','time'} and q['name']==stage,'actual F04 request replay');token=h.uid(q['nonce']);st.need(token not in seen,'duplicate actual F04 replay nonce');seen.add(token)
  t=float(q['time']);st.need(t==v['requestEpoch'] and session['since']<=t and prior<t<=v['observedAt']<=a['observedAt'] and a['observedAt']-t<=75 and abs(v['requestMtime']-t)<=5,'actual F04 checkpoint chronology');prior=t
  st.need(set(a)=={'stage','ack','stateSHA256','observedAt'} and a['stage']==stage and a['stateSHA256']==st.sha(raw) and st.decode(a['ack'],128)==q['nonce'].encode(),'actual F04 ACK replay')
  st.need(set(v['snapshot'])==set(LIMITS),'actual F04 raw state inventory');stages[stage]={k:st.decode(x,LIMITS[k]) for k,x in v['snapshot'].items()};times[stage]=(t,v['observedAt'],a['observedAt'])
 return dict(st.validate_prefix(stages),checkpointEpochs=times)
