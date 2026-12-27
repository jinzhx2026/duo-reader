"""A03 normal-only native request/ACK sender and independent transcript replay.

No simulator lifecycle, workflow or receipt activation by importing this module.
"""
import hashlib,json,os,plistlib,re,stat,subprocess as sp,sys,time,types
from pathlib import Path
FREEZE='04c3432358d6cd2717ce492d5415764a160a8deb'
TREE='1a7a959b0725070f93b4bc1acd082e7b9dfb2a24'
DIR='ci/a03-normal-launch-draft'
PINS={DIR+'/checkpoints.py':'6c41e81e57a9887a7b72ea8526594d686c081ba574a5aec65da69f8e68bf515f',
 DIR+'/build_scope.py':'273e0267859f329a5dcf964f0c285bd217a23937374d5bbafbb348c272c1a227',
 DIR+'/A03NormalLaunchUITests.swift':'22d0a9a6f324208cea4c55a430d544e01b08446229d3dbc89cfc0775ad06d85f',
 'ci/archive-live-host-draft/host.py':'944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699',
 'ci/knowledge-two-files-host-draft/host.py':'4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07'}
BUNDLE='com.jin.duoreader';RUNNER=BUNDLE+'.uitests.xctrunner'
PHASES=('fixed-before','fixed-after','flow-before','flow-after','fixed-returned')
REQUESTS=('record-start',*PHASES,'record-end')
MARKS=('normal-enter','normal-book','fixed-open','flow-hidden','normal-final')
CASE='DuoReaderUITests/A03NormalLaunchUITests/testNormalFixedContinuousAnchorRoundTrip'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120)
def exact(repo,ref,n,pin):
 p=repo/n;s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1,'unsafe pinned source')
 raw=p.read_bytes();need(sha(raw)==pin and git(repo,'show',ref+':'+n)==raw,'exact source '+n);return raw
def load(repo,ref,n,pin):
 m=types.ModuleType('a03_normal_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(exact(repo,ref,n,pin),m.__file__,'exec'),m.__dict__);return m
def modules(repo,ref):
 need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'official A03 normal freeze');git(repo,'merge-base','--is-ancestor',FREEZE,ref)
 need(re.fullmatch('[0-9a-f]{40}',ref) and git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact sender checkout')
 for n,d in PINS.items():need(sha(git(repo,'show',FREEZE+':'+n))==d,'frozen support pin');exact(repo,ref,n,d)
 return [load(repo,ref,n,PINS[n]) for n in (DIR+'/checkpoints.py','ci/archive-live-host-draft/host.py','ci/knowledge-two-files-host-draft/host.py')]
class MissingRecord(ValueError):pass
class UniqueDict(dict):
 def __setitem__(self,k,v):
  need(k not in self,'duplicate plist key');super().__setitem__(k,v)
def read_record(raw,key):
 p=plistlib.loads(raw,dict_type=UniqueDict);need(type(p) is UniqueDict,'actual preferences plist')
 v=p.get(key)
 if v is None:raise MissingRecord('sample record not yet persisted')
 need(type(v) is bytes and 0<len(v)<=1<<20,'exact bounded actual sample record');return v
def uuid(x):
 need(type(x) is str and re.fullmatch(r'[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}',x),'exact native UUID');return x
def native_class(h,g,c):
 class Native(g.Native):
  def __init__(self,lease,since,binaries,plugin):
   need(lease.issued and lease.name.startswith('DuoA03Normal-') and uuid(lease.udid)==lease.udid,'dedicated native lease')
   uuid(lease.name.removeprefix('DuoA03Normal-').upper());self.udid=lease.udid;self.name=lease.name;self.since=since;self.binaries=binaries;self.plugin=plugin
   need(set(binaries)=={BUNDLE,RUNNER} and all(h.digest(x) for x in (*binaries.values(),plugin)),'built binary pins')
   self.root=self.device();need(self.command('getenv',self.udid,'SIMULATOR_RUNTIME_VERSION')=='27.3' and self.command('getenv',self.udid,'SIMULATOR_MODEL_IDENTIFIER')=='iPhone18,3','actual runtime/model')
  def runner(self):
   exe=self.app(RUNNER,'app');root=exe.parent/'PlugIns/DuoReaderUITests.xctest';h.exact_path(root,self.root)
   info=plistlib.loads(h.read(root,root/'Info.plist',1<<20));need(info['CFBundleIdentifier']==BUNDLE+'.uitests','exact XCTest plugin')
   binary=info['CFBundleExecutable'];need(Path(binary).name==binary and h.sha(h.read(root,root/binary,256<<20))==self.plugin,'exact installed plugin hash')
   return self.app(RUNNER,'data')
  def appdata(self):
   self.app(BUNDLE,'app');root=self.app(BUNDLE,'data');uuid(root.name)
   if hasattr(self,'data_root'):need(self.data_root==root,'actual app data container drift')
   self.data_root=root;return root
  def preflight(self):
   root=self.appdata();p=root/'Library/Preferences'/(BUNDLE+'.plist');h.exact_path(p,root)
   prefs=plistlib.loads(h.read(root,p,4<<20),dict_type=UniqueDict) if p.exists() else {}
   need(c.KEY not in prefs,'preseeded actual sample record')
  def snapshot(self):
   root=self.appdata();p=root/'Library/Preferences'/(BUNDLE+'.plist');h.exact_path(p,root)
   return root.name,read_record(h.read(root,p,4<<20),c.KEY)
 return Native
def request(c,raw,phase,mtime,since,now):
 q=c.parse(raw);need(type(q) is dict and set(q)=={'epoch','phase'} and q['phase']==phase,'exact actual request schema')
 t=c.finite(q['epoch']);need(since<=t<=now and now-t<52 and abs(mtime-t)<=5,'stale actual request');return t
def transition(c,phase,raw,prior):
 state=c.state(raw,phase.startswith('flow-'))
 if phase=='fixed-after':need(state==prior['fixed-before'],'fixed cycle changed actual record')
 if phase=='flow-after':need(state==prior['flow-before'],'flow cycle changed actual record')
 if phase=='fixed-returned':need(state.get('flowPosition')==prior['flow-after'].get('flowPosition'),'fixed return changed flow anchor')
 return state
class Sender:
 def __init__(self,c,h,native,out,test,record,deadline,start,finish):
  self.c=c;self.h=h;self.native=native;self.out=out;self.test=test;self.record=record;self.deadline=deadline;self.start=start;self.finish=finish
  self.folder=None;self.requests={};self.rows=[];self.states={};self.last=0.
 def guard(self,stopped=False):
  need(self.test.poll() is None and (stopped or self.record is None or self.record.poll() is None) and time.monotonic()<self.deadline,'native process/recording stopped')
 def inspect(self,phase):
  self.guard();root=self.native.runner();docs=root/'Documents';self.h.exact_path(docs,root)
  fs=list(docs.glob('a03-normal-*'));need(len(fs)<=1,'ambiguous native runner folder')
  if not fs:return None
  folder=fs[0];self.h.exact_path(folder,root);uuid(folder.name.removeprefix('a03-normal-'));need(folder.is_dir() and (self.folder is None or self.folder==folder),'native runner folder drift');self.folder=folder
  past={n+x for n in self.requests for x in ('.json','.ack')};p=folder/(phase+'.json');names={x.name for x in folder.iterdir()}
  need(past<=names<=past|{p.name},'unexpected native request inventory')
  for n,row in self.requests.items():
   need(self.h.read(folder,folder/(n+'.json'),1024)==row['raw'] and self.h.read(folder,folder/(n+'.ack'),128)==row['ack'],'past native request changed')
  if p.name not in names:return None
  raw=self.h.read(folder,p,1024);mtime=p.stat().st_mtime;t=request(self.c,raw,phase,mtime,self.native.since,time.time());need(t>=self.last,'reordered native request')
  return p,raw,mtime,t
 def ack(self,phase,r,stopped=False):
  p,raw,mtime,t=r;self.guard(stopped);need(self.h.read(p.parent,p,1024)==raw and p.stat().st_mtime==mtime,'actual request changed before ACK')
  a=p.with_suffix('.ack');self.h.exact_path(a,p.parent);data=sha(raw).encode()
  # The test waits only for existence. Record the pre-create epoch as the
  # release boundary; never backdate it using the later observed XCTest ACK.
  epoch=time.time();fd=os.open(a,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  need(self.h.read(a.parent,a,128)==data,'actual ACK bytes')
  self.requests[phase]=dict(raw=raw,ack=data,requestEpoch=t,requestMtime=mtime,ackEpoch=epoch)
  self.last=epoch;return epoch
 def capture(self,phase,r):
  p,raw,mtime,t=r;end=min(self.deadline,time.monotonic()+20)
  while time.monotonic()<end:
   self.guard();a=time.time()
   try:container,first=self.native.snapshot();b=time.time();time.sleep(.25);d=time.time();other,second=self.native.snapshot();e=time.time()
   except (FileNotFoundError,MissingRecord):time.sleep(.25);continue
   need(container==other,'actual app data container drift')
   if first==second:
    try:state=transition(self.c,phase,first,self.states)
    except ValueError:pass
    else:break
   time.sleep(.25)
  else:raise ValueError('actual stable sample state not observed')
  self.guard();need(self.inspect(phase)==r,'actual phase request changed before ACK')
  epoch=self.ack(phase,r);self.states[phase]=state
  self.rows.append(dict(phase=phase,device=self.native.udid,container=container,key=self.c.KEY,requestEpoch=t,firstReadStart=a,firstReadEnd=b,secondReadStart=d,secondReadEnd=e,ackEpoch=epoch,first=self.c.blob(first),second=self.c.blob(second)))
 def persist(self):
  req={n:dict(request=self.c.blob(v['raw']),ack=v['ack'].decode(),requestEpoch=v['requestEpoch'],requestMtime=v['requestMtime'],ackEpoch=v['ackEpoch']) for n,v in self.requests.items()}
  # Partial evidence is retained distinctly by lifecycle's failure verdict.
  self.h.store(self.out,self.out/'checkpoints.json',canonical(dict(version='A03-NORMAL-CHECKPOINT-1',case=CASE,device=self.native.udid,session=None if self.folder is None else self.folder.name,container=getattr(self.native,'data_root',Path('unknown')).name,since=self.native.since,requests=req,rows=self.rows)),16<<20)
 def run(self):
  try:
   for phase in REQUESTS:
    r=None;end=min(self.deadline,time.monotonic()+300)
    while time.monotonic()<end:
     try:r=self.inspect(phase)
     except (FileNotFoundError,sp.CalledProcessError):
      if self.folder is not None:raise
     if r is not None:break
     time.sleep(.2)
    need(r is not None,'actual phase request missing')
    if phase=='record-start':self.record=self.start(r[3]);self.guard();self.ack(phase,r)
    elif phase=='record-end':self.finish(self.record,r[3]);self.ack(phase,r,stopped=True);self.record=None
    else:self.capture(phase,r)
  finally:self.persist()
def replay(c,value,log,uid,release,end,stop):
 need(type(value) is dict and set(value)=={'version','case','device','session','container','since','requests','rows'} and (value['version'],value['case'],value['device'])==('A03-NORMAL-CHECKPOINT-1',CASE,uid),'actual checkpoint envelope')
 uuid(uid);uuid(value['container']);need(type(value['session']) is str and value['session'].startswith('a03-normal-'),'actual runner session');uuid(value['session'].removeprefix('a03-normal-'))
 req=value['requests'];need(type(req) is dict and set(req)==set(REQUESTS),'all seven exact native request/ACKs')
 acks=[];marks=[];taps=[]
 for line in log.decode('utf8','strict').splitlines():
  if line.startswith(('A03_NORMAL_ACK ','A03_NORMAL_UI ','A03_NORMAL_TAP ')):
   s=line.split();need(len(s)==3,'native exact marker');t=c.finite(float(s[2]));({'A03_NORMAL_ACK':acks,'A03_NORMAL_UI':marks,'A03_NORMAL_TAP':taps}[s[0]]).append((s[1],t))
 need([n for n,t in acks]==list(REQUESTS) and [n for n,t in marks]==list(MARKS),'exact actual UI/ACK marker order')
 need([n for n,t in taps]==['controls','目录','jump-2','controls','controls','controls','controls','目录','flow-start','flow-restore','flow-focus','flow-restore','flow-original'] or [n for n,t in taps]==['controls','目录','jump-2','controls','controls','controls','目录','flow-start','flow-restore','flow-focus','flow-restore','flow-original'],'actual intended tap sequence')
 last=c.finite(value['since']);ack=dict(acks);times={}
 for phase in REQUESTS:
  row=req[phase];need(type(row) is dict and set(row)=={'request','ack','requestEpoch','requestMtime','ackEpoch'},'exact actual request row')
  raw=c.decode(row['request']);t=request(c,raw,phase,row['requestMtime'],last,row['ackEpoch']);need(t==row['requestEpoch'] and row['ack']==sha(raw) and t<=row['ackEpoch']<=ack[phase],'request/ACK bytes or epoch drift');last=ack[phase];times[phase]=t
 need(req['record-start']['ackEpoch']==release and times['record-end']==end and end<=stop<=req['record-end']['ackEpoch'],'actual recorder release/end/stop binding')
 rows=[]
 need(type(value['rows']) is list and len(value['rows'])==5,'exact five checkpoint rows')
 for phase,row in zip(PHASES,value['rows']):
  need(row['phase']==phase and row['requestEpoch']==times[phase] and row['ackEpoch']==req[phase]['ackEpoch'],'actual native checkpoint/request binding')
  rows.append(dict(row,uiAckEpoch=ack[phase]))
 allmarks=marks+taps;need(all(release<t<end for n,t in allmarks) and all(a[1]<b[1] for a,b in zip(marks,marks[1:])) and all(a[1]<b[1] for a,b in zip(taps,taps[1:])),'actual UI action timing')
 by=dict(marks);need(ack['record-start']<=by['normal-enter']<by['normal-book']<times['fixed-before'] and ack['fixed-before']<=by['fixed-open']<times['fixed-after'] and ack['flow-before']<=by['flow-hidden']<times['flow-after'] and ack['fixed-returned']<=by['normal-final']<end,'actual UI/checkpoint ordering')
 return dict(c.validate(rows,uid,value['container'],release,end),firstUI=min(t for n,t in allmarks),lastUI=max(t for n,t in allmarks))
