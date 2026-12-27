"""Owned-device read-only migration bridge and exclusive runner ACKs."""
import base64,datetime as dt,math,os,plistlib,re,subprocess as sp,tempfile,time,uuid
from pathlib import Path
import build as b
SIM=['xcrun','simctl'];RT='com.apple.CoreSimulator.SimRuntime.iOS-27-3';TYPE='com.apple.CoreSimulator.SimDeviceType.iPhone-17';PREFIX='DuoF23M-'
PS=['/bin/ps','-ww','-axo','pid=,comm=']
STRICT={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
def need(ok,msg):b.need(ok,msg)
def sha(raw):return b.sha(raw)
def canon(v):return b.canon(v)
def uid(v):need(type(v) is str and str(uuid.UUID(v)).upper()==v,'canonical native UUID');return v
def num(v):need(type(v) in (int,float) and math.isfinite(v),'finite native clock');return v
def unique(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate key');d[k]=v
 return d
def obj(raw):
 import json
 return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def blob(raw):
 need(type(raw) is bytes and len(raw)<=16<<20,'bounded private blob')
 return dict(bytes=len(raw),sha256=sha(raw),base64=base64.b64encode(raw).decode())
def unblob(x,limit=16<<20):
 need(type(x) is dict and set(x)=={'bytes','sha256','base64'} and type(x['bytes']) is int and 0<=x['bytes']<=limit and type(x['base64']) is str and len(x['base64'])==4*((x['bytes']+2)//3),'bounded encoded evidence')
 raw=base64.b64decode(x['base64'],validate=True);need(blob(raw)==x,'actual raw evidence SHA');return raw
def inventory(raw,v):
 rows={}
 dev=obj(raw)['devices'];need(type(dev) is dict and RT in dev,'complete device inventory')
 for runtime,entries in dev.items():
  need(type(runtime) is str and type(entries) is list,'device inventory shape')
  for r in entries:
   u=v.identity(r['udid']);need(u not in rows and r.get('state') in v.STATES and type(r.get('name')) is str,'ambiguous device inventory');rows[u]=(runtime,r)
 return rows
class Lease:
 def __init__(self,v):
  self.v=v;self.name=PREFIX+str(uuid.uuid4());self.udid=None;self.issued=False;self.before=None;self.created=None;self.booted=None;self.final=None
 def cmd(self,*args,timeout=45):
  p=self.v.bounded_run([*SIM,*args],timeout=timeout,check=False,capture_output=True,text=True)
  need(p.returncode==0,'actual simctl command failed');return self.v.decode(p.stdout)
 def inv(self):
  raw=self.cmd('list','devices','-j').encode();return raw,inventory(raw,self.v)
 def row(self,state=None):
  need(self.udid is not None,'no owned device');raw,rows=self.inv();rt,r=rows[self.udid.lower()]
  need(rt==RT and r.get('name')==self.name and r.get('deviceTypeIdentifier')==TYPE and r.get('isAvailable') is True and (state is None or r.get('state')==state),'exact owned simulator identity');return raw,r
 def create(self):
  self.before,rows=self.inv();need(all(r['name']!=self.name for _,r in rows.values()),'fresh owned name collision');self.issued=True
  out=self.cmd('create',self.name,TYPE,RT,timeout=90).strip();u=uid(out);need(u.lower() not in rows,'nonfresh returned UUID');self.udid=u
  self.created,_=self.row('Shutdown');return u
 def boot(self):
  self.row('Shutdown');self.cmd('boot',self.udid,timeout=90);self.cmd('bootstatus',self.udid,'-b',timeout=240);self.booted,_=self.row('Booted')
  need(self.cmd('getenv',self.udid,'SIMULATOR_MODEL_IDENTIFIER').strip()=='iPhone18,3' and self.cmd('getenv',self.udid,'SIMULATOR_RUNTIME_VERSION').strip()=='27.3','owned model/runtime')
 def cleanup(self):
  if self.udid is None:return dict(cleanupConfirmed=False,creationAttempted=self.issued)
  report=self.v.cleanup(self.udid)
  if report.get('cleanupConfirmed') is True:
   self.final,rows=self.inv();need(self.udid.lower() not in rows,'actual final UUID still present')
  return report
def target_executable(device,exe):
 device,exe=Path(device),Path(exe)
 need(device.is_absolute() and device.name=='data' and exe.is_absolute() and exe.parts[-2:]==('DuoReader.app','DuoReader') and exe.parent.parent.parent==device/'Containers/Bundle/Application','exact owned target executable path')
 uid(exe.parent.parent.name);return str(exe)
def filtered_processes(raw,device,exe):
 path=target_executable(device,exe);rows=[];seen=set()
 for line in raw.decode('utf8','strict').splitlines():
  match=re.fullmatch(r'\s*(\d+)[ \t]+([^\n]+)',line);need(match is not None,'unparseable actual process inventory')
  pid=int(match[1]);value=match[2];need(pid>0 and pid not in seen,'ambiguous process inventory');seen.add(pid)
  if value.startswith(str(device)+'/') and value.endswith('/DuoReader.app/DuoReader'):
   need(value==path,'unexpected owned target executable');rows.append(dict(pid=pid,executable=value))
 return sorted(rows,key=lambda x:x['pid'])
def process(native,exe):
 start=time.time();r=native.lease.v.bounded_run(PS,timeout=5,check=False,capture_output=True,text=False)
 need(r.returncode==0 and not r.stderr and type(r.stdout) is bytes and 0<len(r.stdout)<=1<<20,'actual bounded process inventory command')
 return dict(command=PS,rc=0,start=start,end=time.time(),ownedRows=filtered_processes(r.stdout,native.root,exe))
def process_ids(record,device,exe):
 need(type(record) is dict and set(record)=={'command','rc','start','end','ownedRows'} and record['command']==PS and type(record['rc']) is int and record['rc']==0 and num(record['start'])<=num(record['end']) and record['end']-record['start']<=8,'actual process observation')
 path=target_executable(device,exe);rows=record['ownedRows'];need(type(rows) is list and len(rows)<=1,'ambiguous owned target process')
 for r in rows:need(type(r) is dict and set(r)=={'pid','executable'} and type(r['pid']) is int and r['pid']>0 and r['executable']==path,'exact owned process row')
 return [x['pid'] for x in rows]
class Native:
 def __init__(self,lease,host,pins,plugin,since):
  self.lease=lease;self.host=host;self.binaries=pins;self.plugin=plugin;self.since=since;self.root=None;self.refresh()
 def refresh(self):
  _,r=self.lease.row('Booted');root=Path(r['dataPath']);need(root.parts[-2:]==(self.lease.udid,'data') and root.resolve()==root and root.is_dir(),'exact owned device root')
  need(self.root is None or self.root==root,'owned data root drift');self.root=root
 def command(self,*args):return self.lease.cmd(*args).strip()
 def app(self,bundle,kind):
  root=self.root;p=Path(self.command('get_app_container',self.lease.udid,bundle,kind))
  self.host.confined(p,root)
  if kind=='data':
   need(p.parent==root/'Containers/Data/Application','actual app data root');uid(p.name)
   meta=plistlib.loads(self.host.safe(p/'.com.apple.mobile_container_manager.metadata.plist',1<<20,p));need(meta.get('MCMMetadataIdentifier')==bundle,'actual app data metadata');return p
  need(p.parent.parent==root/'Containers/Bundle/Application','actual bundle root');uid(p.parent.name)
  v=plistlib.loads(self.host.safe(p/'Info.plist',1<<20,p));need(v.get('CFBundleIdentifier')==bundle,'actual installed bundle')
  name=v['CFBundleExecutable'];need(type(name) is str and Path(name).name==name,'actual executable name')
  exe=p/name;need(sha(self.host.safe(exe,256<<20,root))==self.binaries[bundle],'actual installed executable SHA');return exe
 def runner(self):
  exe=self.app(b.RUNNER,'app');plug=exe.parent/'PlugIns/DuoReaderUITests.xctest'
  v=plistlib.loads(self.host.safe(plug/'Info.plist',1<<20,plug));name=v['CFBundleExecutable']
  need(v.get('CFBundleIdentifier')==b.BUNDLE+'.uitests' and type(name) is str and Path(name).name==name and sha(self.host.safe(plug/name,256<<20,plug))==self.plugin,'actual runner plugin SHA')
  return self.app(b.RUNNER,'data')
 def state(self,container,exe,closed):
  self.refresh();need(self.app(b.BUNDLE,'app')==exe and self.app(b.BUNDLE,'data')==container,'actual same app/container')
  folder=container/'Library/Application Support/Collection';self.host.confined(folder,container)
  cat=self.host.safe(folder/'index.json',2<<20,container)
  pref=container/'Library/Preferences'/(b.BUNDLE+'.plist')
  prefs=self.host.safe(pref,4<<20,container) if pref.exists() else b''
  originals={p.name:self.host.safe(p,8<<20,container) for p in folder.iterdir() if p.suffix.lower() in ('.txt','.epub','.pdf','.docx')}
  if not closed:return dict(catalog=cat,prefs=prefs,originals=originals)
  dbroot=folder/'PassageCache';self.host.confined(dbroot,container)
  need(dbroot.is_dir() and {p.name for p in dbroot.iterdir()}=={'index.sqlite'},'actual closed cache sidecar/inventory')
  return dict(catalog=cat,prefs=prefs,originals=originals,database=self.host.safe(dbroot/'index.sqlite',16<<20,container),sidecars=[])
 def callback_raw(self):
  start=dt.datetime.fromtimestamp(self.since-1).strftime('%Y-%m-%d %H:%M:%S')
  return self.command('spawn',self.lease.udid,'log','show','--style','json','--start',start,'--predicate','subsystem == "com.jin.migration.probe" AND category == "callback"').encode()
def events(raw,processes,since):
 rows=obj(raw);need(type(rows) is list and len(rows)<=6,'exact callback row bound');out=[]
 for r in rows:
  msg=r.get('eventMessage','');parts=msg.split('|');path=r.get('processImagePath')
  need(len(parts)==4 and parts[0]=='F23M' and type(path) is str and path in processes,'actual attributed callback path/message')
  t=dt.datetime.fromisoformat(r['timestamp']).timestamp();need(t>=since,'stale callback')
  out.append(dict(bundle=processes[path],event=parts[1],file=parts[2],digest=parts[3],time=t))
 return out
def expected_events(values):
 names=('OrbitHarbor.txt','PocketOrbit.epub')
 return [(b.DONORS[i],e,names[i],sha(values[i][0])) for i in range(2) for e in ('export','reopen')]+[(b.BUNDLE,'import',names[i],'-') for i in range(2)]
def event_prefix(actual,values,count,previous,t,since):
 want=expected_events(values)[:count];need(len(actual)==count and len(previous)<=count and actual[:len(previous)]==previous,'exact cumulative callback prefix')
 lower=since
 for r,e in zip(actual,want):need((r['bundle'],r['event'],r['file'],r['digest'])==e and lower<=r['time']<=t+2,'callback identity/time');lower=r['time']
def imports(contract,values,raw,n):
 obj0=obj(raw['catalog']);rows=obj0['volumes'];need(type(rows) is list and len(rows)==n and obj0.get('removed') in (None,[]),'fresh actual imported catalog')
 expected={}
 for data,title,ext,paras in values[:n]:
  d=sha(data);file=d+ext;expected[file]=data
  hits=[r for r in rows if r.get('id')==d or r.get('title')==title]
  need(len(hits)==1 and all(hits[0].get(k)==v for k,v in dict(id=d,title=title,file=file,source=None).items()),'exact actual import identity')
 need(raw['originals']==expected,'exact actual imported original bytes')
 if raw['prefs']:need(not any(k.startswith('owned.') for k in plistlib.loads(raw['prefs'])),'preexisting reading keys before actual source read')
def closed_check(repo,contract,values,state,baseline,migrated,installed=False):
 source=contract.specs(repo)[0];record=source.check_snapshot(repo,state['catalog'],state['prefs'],state['originals'],(1,8));keys=contract.owned_keys(state['prefs'],values)
 need(state['sidecars']==[],'actual closed sidecars');facts=contract.database(state['database'],values,migrated)
 if baseline is not None:
  old=baseline;need(state['catalog']==old['catalog'] and keys==contract.owned_keys(old['prefs'],values) and state['originals']==old['originals'],'actual catalog/reading/original continuity')
  if installed:need(state['prefs']==old['prefs'] and state['database']==old['database'],'exact closed legacy bytes before candidate launch')
 return facts
def encode_state(state):
 return {n:({k:blob(v) for k,v in x.items()} if n=='originals' else x if n=='sidecars' else blob(x)) for n,x in state.items()}
def decode_state(state):
 return {n:({k:unblob(v,8<<20) for k,v in x.items()} if n=='originals' else x if n=='sidecars' else unblob(x)) for n,x in state.items()}
class Host:
 def __init__(self,repo,contract,values,native,phase,container,exe,processes,test,deadline,baseline=None,prior_events=None):
  self.repo=repo;self.contract=contract;self.values=values;self.native=native;self.phase=phase;self.container=container;self.exe=exe;self.processes=processes;self.test=test;self.deadline=deadline;self.baseline=baseline
  self.prior={};self.nonces=set();self.folder=None;self.events=prior_events or [];self.rows=[];self.transitions=[];self.lastids=None
 def guard(self):need(self.test.poll() is None and time.monotonic()<self.deadline,'actual test ended/deadline')
 def monitor(self):
  self.guard();r=process(self.native,self.exe);ids=process_ids(r,self.native.root,self.exe)
  if ids!=self.lastids:self.transitions.append(r);self.lastids=ids
  return r
 def inspect(self,stage):
  self.guard();runner=self.native.runner();docs=runner/'Documents';self.native.host.confined(docs,runner)
  prefix='f02-f03-files-migration-'+self.phase+'-';folders=list(docs.glob(prefix+'*'))
  need(len(folders)<=1,'ambiguous runner phase folder')
  if not folders:return None
  folder=folders[0];self.native.host.confined(folder,runner);uid(folder.name.removeprefix(prefix));need(folder.is_dir() and (self.folder is None or folder==self.folder),'runner phase session drift');self.folder=folder
  expected={n+x for n in self.prior for x in ('.request','.ack')};path=folder/(stage+'.request');names={p.name for p in folder.iterdir()}
  need(expected<=names<=expected|{path.name},'unexpected/stale/missing request/ACK')
  for n,(raw,nonce) in self.prior.items():need(self.native.host.safe(folder/(n+'.request'),1024,folder)==raw and self.native.host.safe(folder/(n+'.ack'),128,folder)==nonce.encode(),'prior request/ACK drift')
  if path.name not in names:return None
  raw=self.native.host.safe(path,1024,folder);r=obj(raw);need(set(r)=={'phase','name','nonce','time'} and (r['phase'],r['name'])==(self.phase,stage) and type(r['time']) is str,'actual request shape')
  nonce=uid(r['nonce']);t=float(r['time']);mtime=path.stat().st_mtime
  need(nonce not in self.nonces and self.native.since<=t<=time.time()+2 and time.time()-t<=75 and abs(mtime-t)<=5,'fresh actual request');return path,raw,nonce,t,mtime
 def capture(self,stage,req):
  self.guard();path,raw,nonce,t,mtime=req;self.native.refresh();need(self.native.app(b.BUNDLE,'app')==self.exe and self.native.app(b.BUNDLE,'data')==self.container,'actual same installed app/container')
  before=self.monitor();ids=process_ids(before,self.native.root,self.exe)
  closed=stage.endswith('-closed');export=stage.endswith('-export-confirmed')
  need(ids==[] if closed or export else len(ids)==1,'actual app process state at checkpoint')
  state=None if export else self.native.state(self.container,self.exe,closed)
  time.sleep(.2);need(state==(None if export else self.native.state(self.container,self.exe,closed)),'stable actual source/cache/preferences')
  after=self.monitor();need(process_ids(after,self.native.root,self.exe)==ids,'actual process changed during raw read')
  callback_raw=self.native.callback_raw();observed=events(callback_raw,self.processes,self.native.since)
  count={'txt-export-confirmed':2,'epub-export-confirmed':4,'txt-import-returned':5,'epub-import-returned':6}.get(stage,6)
  event_prefix(observed,self.values,count,self.events,t,self.native.since)
  if stage.endswith('-import-returned'):imports(self.contract,self.values,state,1 if stage.startswith('txt') else 2)
  if closed:
   closed_check(self.repo,self.contract,self.values,state,self.baseline,self.phase=='candidate')
   if self.phase=='legacy':self.baseline=state
  observed_at=time.time();self.guard();need(self.inspect(stage)==req and state==(None if export else self.native.state(self.container,self.exe,closed)),'actual request/raw state drift before ACK')
  again=self.native.callback_raw();need(events(again,self.processes,self.native.since)==observed,'callback drift before ACK')
  final=self.monitor();need(process_ids(final,self.native.root,self.exe)==ids and time.time()-t<85,'actual process/ACK cutoff')
  meta=self.native.host.safe(self.container/'.com.apple.mobile_container_manager.metadata.plist',1<<20,self.container)
  ack=path.with_suffix('.ack');self.native.host.confined(ack,path.parent);fd,tmp=tempfile.mkstemp(prefix='.ack-',dir=path.parent)
  try:
   with os.fdopen(fd,'wb') as f:f.write(nonce.encode());f.flush();os.fsync(f.fileno())
   os.link(tmp,ack,follow_symlinks=False)
  finally:os.unlink(tmp)
  actual=self.native.host.safe(ack,128,path.parent);need(actual==nonce.encode(),'actual exclusive ACK')
  ack_at=time.time()
  self.rows.append(dict(phase=self.phase,stage=stage,device=self.native.lease.udid,appContainer=str(self.container),appExecutable=str(self.exe),appBinarySHA256=self.native.binaries[b.BUNDLE],appDataMetadata=blob(meta),runnerBinarySHA256=self.native.binaries[b.RUNNER],runnerPluginSHA256=self.native.plugin,directory=path.parent.name,runnerContainer=path.parent.parent.parent.name,request=blob(raw),mtime=mtime,observedAt=observed_at,ack=blob(actual),ackAt=ack_at,processBefore=before,processAfter=after,processFinal=final,state=None if state is None else encode_state(state),callbacks=blob(again)))
  self.nonces.add(nonce);self.prior[stage]=(raw,nonce);self.events=observed
 def run(self):
  for phase,stage in self.contract.REQUESTS:
   if phase!=self.phase:continue
   limit=min(time.monotonic()+300,self.deadline)
   while time.monotonic()<limit:
    self.monitor()
    try:req=self.inspect(stage)
    except (FileNotFoundError,sp.CalledProcessError):
     if self.folder is not None:raise
     req=None
    if req is not None:break
    time.sleep(.25)
   else:raise TimeoutError('actual migration request not observed')
   self.capture(stage,req)
  return dict(rows=self.rows,transitions=self.transitions)
