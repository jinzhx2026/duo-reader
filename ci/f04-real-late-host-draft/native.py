"""Live dedicated fresh simulator authority; no CLI/automatic invocation."""
import functools,hashlib,json,os,platform,plistlib,re,subprocess as sp,time,types,uuid
from pathlib import Path
from owned_fs import Tree,need,identity
BUNDLE='com.jin.duoreader';RUNNER=BUNDLE+'.uitests.xctrunner';DONORS=tuple('com.jin.f04late.'+x for x in 'abc')
CASE='DuoReaderUITests/F04LateEndpointTests/testRealFilesLateCitationEndpoint'
TYPE='com.apple.CoreSimulator.SimDeviceType.iPhone-17';RUNTIME='com.apple.CoreSimulator.SimRuntime.iOS-27-3'
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(s):return type(s) is str and re.fullmatch('[0-9a-f]{64}',s) is not None
def uid(s):
 need(type(s) is str and str(uuid.UUID(s)).upper()==s.upper(),'bad UUID');return s
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate field');d[k]=v
 return d
def remaining(deadline,maximum):
 left=deadline-time.monotonic();need(left>0,'owned deadline expired');return min(maximum,left)
@functools.lru_cache(maxsize=1)
def bounded_collector():
 repo=Path(__file__).resolve().parents[2];name='ci/exact-uuid-cleanup-v2-draft/cleanup.py';p=repo/name;raw=p.read_bytes()
 need(p.resolve()==p and p.stat().st_nlink==1 and sha(raw)=='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f' and raw==sp.check_output(['git','--no-replace-objects','-C',str(repo),'show','HEAD:'+name],timeout=5),'exact reviewed bounded command collector')
 m=types.ModuleType('f04_bounded_collector');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def command(args,deadline,maximum=5):
 # Exact reviewed collector caps both pipes during collection and kills only
 # the owned command child on timeout. No public raw diagnostics.
 m=bounded_collector();p=m.bounded_run(args,timeout=remaining(deadline,maximum),check=False,capture_output=True,text=True)
 need(p.returncode==0 and len(p.stdout)<=1<<20 and len(p.stderr)<=64<<10,'actual native command failed/bound')
 return p.stdout.decode('utf-8','strict').strip()
def inventory(deadline):
 v=json.loads(command(['xcrun','simctl','list','devices','-j'],deadline),object_pairs_hook=unique)
 need(type(v) is dict and type(v.get('devices')) is dict and all(type(a) is list and all(type(r) is dict for r in a) for a in v['devices'].values()),'actual inventory shape')
 return [(k,r) for k,items in v['devices'].items() for r in items]
def row(rows,name,u=None):
 hits=[(k,r) for k,r in rows if r.get('name')==name or (u is not None and r.get('udid')==u)]
 if not hits:return None
 need(len(hits)==1,'ambiguous owned lease')
 k,r=hits[0];need(k==RUNTIME and r.get('name')==name and r.get('deviceTypeIdentifier')==TYPE and (u is None or r.get('udid')==u),'refuse unrelated lease')
 need(uid(r.get('udid')).upper()==r['udid'],'canonical device UUID');return r
class Lease:
 def __init__(self):
  self.name='DuoF04Late-'+str(uuid.uuid4());self.udid=None;self.issued=False;self.created_epoch=None
 def create(self,deadline):
  need(platform.system()=='Darwin' and platform.machine()=='arm64','actual Apple Silicon host')
  need(not self.issued and row(inventory(deadline),self.name) is None,'fresh single lease')
  self.issued=True
  u=command(['xcrun','simctl','create',self.name,TYPE,RUNTIME],deadline,90)
  need(uid(u).upper()==u,'actual canonical create UUID');self.udid=u
  self.created_epoch=time.time()
  need(row(inventory(deadline),self.name,u) is not None,'actual created lease confirmation')
  return u
 def own(self,deadline,booted=False):
  need(self.issued and self.udid is not None and self.created_epoch is not None,'actual lease create required')
  r=row(inventory(deadline),self.name,self.udid);need(r is not None and (not booted or r.get('state')=='Booted'),'owned device not in expected state')
  return r
 def cleanup(self,deadline):
  if not self.issued:return dict(created=False,cleanupConfirmed=True)
  r=row(inventory(deadline),self.name,self.udid)
  if r is None:
   need(self.udid is not None,'unknown create outcome');return dict(created=True,cleanupConfirmed=True,udid=self.udid)
  self.udid=r['udid']
  if r.get('state')!='Shutdown':command(['xcrun','simctl','shutdown',self.udid],deadline,90)
  need(row(inventory(deadline),self.name,self.udid).get('state')=='Shutdown','actual shutdown unconfirmed')
  command(['xcrun','simctl','delete',self.udid],deadline,90)
  need(row(inventory(deadline),self.name,self.udid) is None,'actual deletion unconfirmed')
  return dict(created=True,cleanupConfirmed=True,udid=self.udid)
def proc_result(raw,pid,earliest,latest):
 r=json.loads(raw,object_pairs_hook=unique)
 need(type(r) is dict and set(r)=={'pid','status','pathBracketMatched','effectiveUIDMatchesHost','startSec','startUsec','bsdStatus','processState','userCPU','systemCPU'} and r['status']=='matched' and type(r['pid']) is int and r['pid']==pid and r['pathBracketMatched'] is True and r['effectiveUIDMatchesHost'] is True and r['processState']=='non-zombie','actual matched live process required')
 need(all(type(r[k]) is int and 0<=r[k]<1<<64 for k in ('startSec','startUsec','bsdStatus','userCPU','systemCPU')) and r['startSec']>0 and r['startUsec']<1000000,'actual process fields')
 need(earliest<=r['startSec']+r['startUsec']/1e6<=latest,'actual fresh process start')
 return (pid,r['startSec'],r['startUsec'])
class Native:
 # Only caller-created actual lease, exact preinstall binary pins and actual built
 # read-only process probe; no supplied bundle paths or request paths accepted.
 def __init__(self,lease,binaries,plugin,probe,probe_sha,since,deadline):
  need(type(lease) is Lease and lease.issued and lease.udid and type(since) in (float,int) and lease.created_epoch<=since<=time.time(),'actual owned lease/start')
  need(set(binaries)=={BUNDLE,RUNNER,*DONORS} and all(digest(v) for v in binaries.values()) and digest(plugin) and digest(probe_sha),'actual installed binary pins')
  self.lease=lease;self.binaries=dict(binaries);self.plugin=plugin;self.probe=Path(probe);self.probe_sha=probe_sha;self.since=since
  need(platform.system()=='Darwin' and platform.machine()=='arm64','actual Apple host')
  r=lease.own(deadline,True);self.root=self.root_of(r)
  need(command(['xcrun','simctl','getenv',lease.udid,'SIMULATOR_RUNTIME_VERSION'],deadline)=='27.3' and command(['xcrun','simctl','getenv',lease.udid,'SIMULATOR_MODEL_IDENTIFIER'],deadline)=='iPhone18,3','actual model/runtime')
  self.paths={}
  for b in (BUNDLE,RUNNER,*DONORS):
   self.paths[(b,'data')]=self.container(b,'data',deadline)
   self.paths[(b,'app')]=self.container(b,'app',deadline)
  self.data=None;self.runner=None
  try:
   self.data=Tree(self.paths[(BUNDLE,'data')]);self.runner=Tree(self.paths[(RUNNER,'data')])
   self.verify_plugin();self.probe_bytes();self.fresh=False
  except BaseException:self.close();raise
 def root_of(self,r):
  p=Path(r.get('dataPath',''));need(p.is_absolute() and p.resolve()==p and p.parts[-2:]==(self.lease.udid,'data'),'actual canonical device data root');return p
 def verify_lease(self,deadline,booted=True):
  need(self.root_of(self.lease.own(deadline,booted))==self.root,'owned device root moved')
  self.data.verify();self.runner.verify()
 def container(self,b,kind,deadline):
  p=Path(command(['xcrun','simctl','get_app_container',self.lease.udid,b,kind],deadline))
  need(p.is_absolute() and p.resolve()==p and p.is_relative_to(self.root),'actual container escaped')
  if kind=='data':
   need(p.parent==self.root/'Containers/Data/Application','wrong data container');uid(p.name)
   t=Tree(p)
   try:info=plistlib.loads(t.read(('.com.apple.mobile_container_manager.metadata.plist',),1<<20)[0]);need(info.get('MCMMetadataIdentifier')==b,'wrong data bundle')
   finally:t.close()
  else:
   need(p.parent.parent==self.root/'Containers/Bundle/Application','wrong app container');uid(p.parent.name)
   t=Tree(p)
   try:
    info=plistlib.loads(t.read(('Info.plist',),1<<20)[0]);exe=info.get('CFBundleExecutable');need(info.get('CFBundleIdentifier')==b and type(exe) is str and Path(exe).name==exe,'wrong executable bundle')
    need(sha(t.read((exe,),256<<20)[0])==self.binaries[b],'actual installed binary SHA');p=p/exe
   finally:t.close()
  return p
 def verify_plugin(self):
  p=self.paths[(RUNNER,'app')].parent/'PlugIns/DuoReaderUITests.xctest';t=Tree(p)
  try:
   info=plistlib.loads(t.read(('Info.plist',),1<<20)[0]);exe=info.get('CFBundleExecutable')
   need(info.get('CFBundleIdentifier')==BUNDLE+'.uitests' and type(exe) is str and Path(exe).name==exe and sha(t.read((exe,),256<<20)[0])==self.plugin,'actual runner plugin SHA')
  finally:t.close()
 def probe_bytes(self):
  t=Tree(self.probe.parent)
  try:
   raw,_=t.read((self.probe.name,),4<<20);need(raw[:4]==b'\xcf\xfa\xed\xfe' and sha(raw)==self.probe_sha,'actual signed-off probe artifact')
  finally:t.close()
 def observe(self,pid,deadline):
  need(type(pid) is int and 0<pid<=2147483647,'bounded claimed callback PID')
  self.probe_bytes();exe=self.paths[(BUNDLE,'app')]
  raw=command([str(self.probe),str(pid),str(exe)],deadline,2)
  return proc_result(raw,pid,self.since,time.time()+1)
 def preflight(self,deadline):
  self.bindings(deadline)
  p=self.paths[(BUNDLE,'data')]
  folder=p/'Library/Application Support/Collection'
  if folder.exists():
   entries=self.data.names(('Library','Application Support','Collection'))
   need(not any(Path(x).suffix.lower() in ('.txt','.epub','.pdf','.docx','.doc') for x in entries) and 'citation-decisions-v1.json' not in entries,'preexisting app originals/decisions')
   if 'index.json' in entries:
    row=json.loads(self.data.read(('Library','Application Support','Collection','index.json'),2<<20)[0],object_pairs_hook=unique);need(row.get('volumes')==[] and row.get('removed') in (None,[]),'preexisting catalog')
  pref=p/'Library/Preferences'/(BUNDLE+'.plist')
  if pref.exists():need(not any(k.startswith('owned.') for k in plistlib.loads(self.data.read(('Library','Preferences',BUNDLE+'.plist'),4<<20)[0])),'preexisting reading records')
  for tree in (self.data,self.runner):
   if (tree.path/'Documents').exists():need(not any(x.startswith('f04-late-') for x in tree.names(('Documents',))),'preexisting app/runner rendezvous')
  self.fresh=True
 def bindings(self,deadline):
  self.verify_lease(deadline)
  for b in (BUNDLE,RUNNER):
   for kind in ('app','data'):
    need(self.container(b,kind,deadline)==self.paths[(b,kind)],'actual app/runner identity drift')
  self.verify_plugin()
 def cleanup_binding(self,deadline):
  # Restoration can occur even if app/runner exited, but only while this exact
  # lease and same app data container remain readable and unchanged.
  need(self.root_of(self.lease.own(deadline,False))==self.root,'cleanup owned device root moved');self.data.verify()
  need(self.container(BUNDLE,'data',deadline)==self.paths[(BUNDLE,'data')],'cleanup app data identity drift')
 def close(self):
  for tree in (self.data,self.runner):
   if tree is not None:tree.close()
