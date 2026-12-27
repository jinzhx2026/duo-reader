"""Exact dormant R1 native sender, two original structural replay; no outer."""
import base64,hashlib,json,os,plistlib,re,shlex,signal,subprocess as sp,sys,time,types,uuid
from pathlib import Path
FREEZE='3d2e6f6cbc7784bb6a218994cfa323b8c69bbeaf';TREE='f3b6cd5530cf9b68febcb752432669bb8eb474a3'
DIR='ci/e06-r1-native-layout-draft';CASE='DuoReaderUITests/E06R1NativeLayoutTests/testFilesPassiveLayoutComparison'
BUNDLE='com.jin.duoreader';RUNNER=BUNDLE+'.uitests.xctrunner';DONOR='com.jin.orbitcourier';SIM=['xcrun','simctl']
STEMS={'baseline':'01-r1-baseline','probe':'02-r1-probe'}
PINS={
 DIR+'/prepare.py':'a61c6048a19ff9c9d4ac59682ab3c07c461fc87bb01f00e98838084dd0d1db39',
 DIR+'/capture.py':'e67dccee6f34396cb37a83d5967ee5bf2a484e8831d69f72db6efa67a3ed0808',
 DIR+'/UITail.swift.in':'3615801b163a65b975fabf65074e72244f82123f72418356954f624c0a1e9f69',
 'ci/e06-r1-compile-only-draft/scope.py':'b30598df2f320e0568467c809017df1b22c35872c2dcab03cca5e790286d4cc4',
 'ci/e07-consent-native-draft/lifecycle.py':'cb2a32a999181442161f916244ba8e665edc273d72235ea7809c79152cc5e876',
 'ci/archive-live-host-draft/host.py':'944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699',
 'ci/knowledge-two-files-host-draft/host.py':'4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07',
 'ci/archive-live-generated-v5-draft/structural.py':'a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317',
 'ci/a03-normal-launch-draft/checkpoints.py':'6c41e81e57a9887a7b72ea8526594d686c081ba574a5aec65da69f8e68bf515f',
 'ci/a03-normal-receipt-draft/setup.py':'91f43f2e30fe2d049e0ba6731fead28bee0002b8c7e1c19cab75817e86b15c3f',
 'ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',
 'ci/e06-r1-passive-layout-draft/verify_observation.py':'0ca141568d722c5e24ecc79d0b5326d55978bc2d848d1f639471158421eb2c40',
}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n):
 p=repo/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==PINS[n] and raw==git(repo,'show','HEAD:'+n)==git(repo,'show',FREEZE+':'+n),'exact frozen support '+n);return raw
def load(repo,n):
 m=types.ModuleType('e06_r1_native_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(exact(repo,n),m.__file__,'exec'),m.__dict__);return m
def modules(repo,ref):
 repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref and git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact R1 source freeze');git(repo,'merge-base','--is-ancestor',FREEZE,ref)
 for n in PINS:exact(repo,n)
 pre,cap,scope,life,h,g,tree,clock,setup,clean=[load(repo,n) for n in [DIR+'/prepare.py',DIR+'/capture.py','ci/e06-r1-compile-only-draft/scope.py','ci/e07-consent-native-draft/lifecycle.py','ci/archive-live-host-draft/host.py','ci/knowledge-two-files-host-draft/host.py','ci/archive-live-generated-v5-draft/structural.py','ci/a03-normal-launch-draft/checkpoints.py','ci/a03-normal-receipt-draft/setup.py','ci/exact-uuid-cleanup-v2-draft/cleanup.py']]
 tree.CASE=CASE
 return pre,cap,scope,life,h,g,tree,clock,setup,clean
def adapter(repo,life,h,stem):
 old=sys.modules.get('host');sys.modules['host']=h
 try:o=life.support(repo,'ci/archive-live-host-draft/original.py')
 finally:
  if old is None:sys.modules.pop('host',None)
  else:sys.modules['host']=old
 o.STEM=stem;previous=o.decoder_source
 def source(r):
  b=previous(r);need(b.count(b'"01-archive"')==1 and b.count(b'kCVPixelFormatType_32BGRA')==1,'exact decoder transform')
  return b.replace(b'"01-archive"',('"'+stem+'"').encode()).replace(b'kCVPixelFormatType_32BGRA',b'kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange')
 o.decoder_source=source;return o
def pack(x):
 if type(x) is bytes:return {'bytes':base64.b64encode(x).decode(),'sha256':sha(x)}
 if type(x) in (tuple,list):return [pack(v) for v in x]
 if type(x) is dict:return {k:pack(v) for k,v in x.items()}
 return x
def unpack(x):
 if type(x) is dict:
  if set(x)=={'bytes','sha256'}:
   b=base64.b64decode(x['bytes'],validate=True);need(sha(b)==x['sha256'],'raw evidence digest');return b
  return {k:unpack(v) for k,v in x.items()}
 if type(x) is list:return [unpack(v) for v in x]
 return x
def write(path,x):
 data=canon(pack(x));need(len(data)<=32<<20,'private report cap')
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
class Native:
 def __init__(self,g,lease,pins,plugin):
  self.g=g;self.udid=lease.udid;self.name=lease.name;self.binaries=pins;self.plugin=plugin
  self.root=g.Native.device(self);need(self.command('getenv',self.udid,'SIMULATOR_RUNTIME_VERSION')=='27.3' and self.command('getenv',self.udid,'SIMULATOR_MODEL_IDENTIFIER')=='iPhone18,3','exact actual device runtime/model')
 def command(self,*a):return self.g.Native.command(self,*a)
 def device(self):return self.g.Native.device(self)
 def app(self,bundle,kind):return self.g.Native.app(self,bundle,kind)
 def identity(self):
  exe=self.app(BUNDLE,'app');container=self.app(BUNDLE,'data')
  if hasattr(self,'fixed'):need(self.fixed==(exe,container),'actual same installed app and container')
  self.fixed=(exe,container)
  self.app(DONOR,'app')
  return exe,container
 def runner(self):
  exe=self.app(RUNNER,'app');root=exe.parent/'PlugIns/DuoReaderUITests.xctest'
  meta=plistlib.loads(self.g.safe(root/'Info.plist',1<<20,root));need(meta['CFBundleIdentifier']==BUNDLE+'.uitests','exact installed XCTest bundle')
  binary=meta['CFBundleExecutable'];need(Path(binary).name==binary and sha(self.g.safe(root/binary,256<<20,root))==self.plugin,'exact installed XCTest binary')
  r=self.app(RUNNER,'data')
  if hasattr(self,'runnerroot'):need(r==self.runnerroot,'actual same runner data')
  self.runnerroot=r;return r
class Sender:
 def __init__(self,cap,native,collector,test,out,start,stop,since,verify):
  self.c=cap;self.native=native;self.collector=collector;self.test=test;self.out=out;self.start=start;self.stop=stop;self.since=since;self.verify=verify;self.rows=[];self.folder=None
 def guard(self):need(self.test.poll() is None and time.time()<self.since+1800,'actual XCTest ended or deadline')
 def inspect(self,stage):
  self.guard()
  try:r=self.native.runner()
  except (FileNotFoundError,sp.CalledProcessError):
   if self.folder is not None:raise
   return
  docs=r/'Documents'
  if not docs.exists():return
  need(docs.resolve()==docs,'runner Documents identity')
  fs=list(docs.glob('e06-r1-*'));need(len(fs)<=1,'ambiguous native session')
  if not fs:return
  f=fs[0];need(f.is_dir() and f.resolve()==f and (self.folder is None or f==self.folder),'stable actual runner session')
  self.folder=f;nonce=self.c.ident(f.name.removeprefix('e06-r1-'));req=f/(stage+'.request')
  past={row['stage']+ext for row in self.rows for ext in ('.request','.ack')};names={p.name for p in f.iterdir()}
  need(past<=names<=past|{req.name},'unexpected actual request directory')
  for row in self.rows:
   n=row['stage'];need(self.c.safe(f/(n+'.request'),f,1024)[0]==row['request'] and self.c.safe(f/(n+'.ack'),f,128)[0]==row['ack'],'prior raw request/ACK drift')
  if not req.exists():return
  raw,mtime=self.c.safe(req,f,1024);v=self.c.obj(raw)
  need(set(v)=={'stage','nonce','epoch'} and (v['stage'],v['nonce'])==(stage,nonce) and self.c.num(v['epoch']) and self.since<=v['epoch']<=time.time() and abs(mtime-v['epoch'])<=3 and time.time()-v['epoch']<=48,'actual exact fresh request')
  return raw,mtime,v
 def run(self):
  try:
   for stage in self.c.STAGES:
    deadline=time.monotonic()+300;r=None
    while time.monotonic()<deadline:
     r=self.inspect(stage)
     if r is not None:break
     time.sleep(.2)
    need(r is not None,'actual request absent')
    raw,mtime,v=r;nonce=v['nonce'];exe,app=self.native.identity()
    # Process snapshots bracket reads and recorder start/stop; start/stop
    # must complete within the exact XCTest ACK timeout (otherwise red).
    a=self.c.process_observation(self.collector.bounded_run)
    s=self.c.state(app,stage,nonce);self.c.check_state(s,stage)
    if stage in ('baseline-start','probe-start'):self.start(stage.split('-')[0],v['epoch'])
    if stage in ('baseline-stop','probe-stop'):self.stop(stage.split('-')[0],v['epoch'])
    b=self.c.process_observation(self.collector.bounded_run)
    need(self.c.replay_process(a,self.native.root,exe)==self.c.replay_process(b,self.native.root,exe),'actual process drift during capture')
    need(self.inspect(stage)==r,'actual request changed before release')
    ack=self.folder/(stage+'.ack');epoch=time.time();data=nonce.encode();need(epoch<=v['epoch']+55,'actual ACK deadline')
    row=dict(stage=stage,request=raw,requestMtime=mtime,before=a,state=s,after=b,ackEpoch=epoch,ack=data)
    # Persist in private scratch BEFORE releasing native XCTest.
    write(self.out/(stage+'.json'),row);fd=os.open(ack,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    need(self.c.safe(ack,self.folder,128)[0]==data,'exact actual ACK written');self.rows.append(row)
   return self.c.replay(self.rows,nonce,self.native.root,exe,self.verify)
  finally:
   write(self.out/'session.json',dict(nonce=None if self.folder is None else self.folder.name.removeprefix('e06-r1-'),device=str(self.native.root),exe=None if not hasattr(self.native,'fixed') else str(self.native.fixed[0]),container=None if not hasattr(self.native,'fixed') else str(self.native.fixed[1]),runner=None if not hasattr(self.native,'runnerroot') else str(self.native.runnerroot),completedStages=[r['stage'] for r in self.rows]))
def marks(log,rows):
 times={}
 for line in log.decode('utf8','strict').splitlines():
  m=re.fullmatch(r'\s*E06_R1 (\S+) ([0-9.]+)\s*',line)
  if m:
   name,t=m[1],float(m[2]);need(name not in times,'duplicate actual marker');times[name]=t
 for r in rows:need(r['ackEpoch']<=times['ack-'+r['stage']]<=r['ackEpoch']+5,'actual ACK marker clock')
 by={r['stage']:r for r in rows};out={}
 for mode in STEMS:
  names=([ 'donor-saved','reader-select'] if mode=='baseline' else [])+[mode+'-first',mode+'-tall-clipped',mode+'-last',mode+'-returned',mode+'-disappeared']
  ts=[times[n] for n in names];release=by[mode+'-start']['ackEpoch'];end=json.loads(by[mode+'-stop']['request'])['epoch']
  need(release<=ts[0]<ts[-1]<=end and all(a<b for a,b in zip(ts,ts[1:])),'actual marker sequence and capture')
  need(times[mode+'-disappeared']<=json.loads(by[mode+'-closed']['request'])['epoch']<=by[mode+'-closed']['ackEpoch']<=end,'ordinary disappearance before capture stop')
  out[mode]=dict(release=release,end=end,first=ts[0],last=ts[-1])
 return out
def invocation(raw,uid):
 text=raw.decode('utf8','strict');commands=[]
 for line in text.splitlines():
  if re.search(r'(?:^|/)xcodebuild test-without-building(?: |$)',line.strip()):
   a=shlex.split(line.strip())
   if Path(a[0]).name=='xcodebuild' and a[1:2]==['test-without-building']:commands.append(a)
 need(len(commands)==1,'actual invocation');a=commands[0]
 need([x for x in a if x.startswith('-only-testing:')]==['-only-testing:'+CASE],'exact actual case')
 for k,v in (('-destination','platform=iOS Simulator,id='+uid),('-parallel-testing-enabled','NO')):need(a.count(k)==1 and a[a.index(k)+1]==v,'exact actual destination')
 for k,v in (('-xctestrun','DuoReader_iphonesimulator27.3-arm64.xctestrun'),('-resultBundlePath','Phone.xcresult')):need(a.count(k)==1 and Path(a[a.index(k)+1]).name==v,'exact actual invocation path')
 want='-[DuoReaderUITests.E06R1NativeLayoutTests testFilesPassiveLayoutComparison]'
 need(re.findall(r"(?m)^\s*Test Case '([^']+)' (started|passed|failed|skipped)[^\n]*$",text)==[(want,'started'),(want,'passed')],'actual sole native case start/pass')
def build_verify(scope,files,audit,manifest,root,e):
 need(e['manifest']==manifest and e['root']==str(root),'exact source/build manifest')
 scope.validate_generated(e['generated'],audit);scope.validate_lists(e['lists'],root,root/'build',manifest['sourceSHA256'],files);scope.validate_artifacts(e['artifacts'],root/'build')
def run(repo,ref,scratch,out):
 repo,scratch,out=map(lambda x:Path(x).resolve(),(repo,scratch,out));pre,c,scope,life,h,g,tree,clock,setup,clean=modules(repo,ref);_,_,files,audit=scope.inputs(repo)
 need(all(not p.exists() and not p.is_relative_to(repo) and not repo.is_relative_to(p) for p in (scratch,out)) and not out.is_relative_to(scratch) and not scratch.is_relative_to(out),'fresh disjoint private roots')
 h.private_dir(out.parent);out.mkdir(mode=0o700);events=[];commands=[];record=None;test=None;owned=None;lease=None;success=False;cleaned=False
 def event(kind,**kw):events.append(dict(kind=kind,epoch=time.time(),**kw))
 def cmd(label,a,limit,cwd=None):
  t=time.time();code=None;stdout=stderr=b''
  try:
   old=Path.cwd()
   try:
    if cwd is not None:os.chdir(cwd)
    p=clean.bounded_run(a,timeout=limit,check=False,capture_output=True,text=False)
   finally:os.chdir(old)
   code=p.returncode;stdout=p.stdout;stderr=p.stderr
   need(code==0,'actual command failed '+label);return stdout.decode('utf8','strict').strip()
  finally:
   need(max(len(stdout),len(stderr))<=8<<20,'bounded private tool logs')
   commands.append(dict(label=label,argv=a,cwd=str(cwd) if cwd else None,start=t,end=time.time(),rc=code,stdout=stdout,stderr=stderr))
 def attach(name,data):write(out/name,data)
 try:
  setup.run(repo,ref,out/'setup.json');life.tools();event('setup')
  manifest=pre.prepare(repo,ref,scratch);app=scratch/'app';donor=scratch/'donor';scope.source_guard(app,manifest['sourceSHA256'])
  adapters={m:adapter(repo,life,h,s) for m,s in STEMS.items()};db={}
  for mode,o in adapters.items():
   folder=scratch/('decoder-'+mode);db[mode]=life.precompile(repo,folder,h,o)
   (out/mode).mkdir(mode=0o700)
  attach('decoder-build.json',db);event('decoders')
  lease=h.DeviceLease();lease.name='DuoE06R1-'+str(uuid.uuid4());before=cmd('pre-inventory',[*SIM,'list','devices','-j'],30)
  need(h.own_row(h.inventory(),lease.name) is None,'fresh lease name');u=lease.create();need(clean.inventory_state(before,u) is None,'new exact owned UUID');owned=u
  after=cmd('created-inventory',[*SIM,'list','devices','-j'],30);need(clean.inventory_state(after,u)=='Shutdown','actual created UUID');event('created',udid=u,name=lease.name)
  args=['-destination','platform=iOS Simulator,id='+u,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES']
  cmd('generate-app',['xcodegen','generate'],120,app);scope.source_guard(app,manifest['sourceSHA256'],True);generated=scope.generated(app,audit)
  cmd('build-app',['xcodebuild','build-for-testing','-quiet','-project','DuoReader.xcodeproj','-scheme','DuoReader','-derivedDataPath','build',*args],1200,app)
  scope.source_guard(app,manifest['sourceSHA256'],True);need(scope.generated(app,audit)==generated,'generated plist drift')
  build=dict(manifest=manifest,root=str(app),generated=generated,lists=scope.filelists(app,app/'build',manifest['sourceSHA256'],files),artifacts=scope.artifacts(app/'build'));build_verify(scope,files,audit,manifest,app,build)
  for k,v in build['artifacts']['binaries'].items():need(cmd('arch-'+k,['xcrun','lipo','-archs',str(app/'build'/v['executable'])],30)=='arm64','actual binary architecture')
  def donor_guard():
   need({p.name for p in donor.iterdir() if p.is_file() or p.is_symlink()}==set(manifest['donor']) and all(sha(scope.regular(donor/n))==d for n,d in manifest['donor'].items()),'exact donor source')
  donor_guard();cmd('generate-donor',['xcodegen','generate'],120,donor)
  cmd('build-donor',['xcodebuild','build','-quiet','-project','OrbitCourier.xcodeproj','-scheme','OrbitCourier','-derivedDataPath','build',*args],600,donor);donor_guard()
  courier=donor/'build/Build/Products/Debug-iphonesimulator/OrbitCourier.app';info=scope.regular(courier/'Info.plist');meta=plistlib.loads(info);need(meta['CFBundleIdentifier']==DONOR and meta['CFBundleExecutable']=='OrbitCourier','exact donor identity')
  need(cmd('arch-donor',['xcrun','lipo','-archs',str(courier/'OrbitCourier')],30)=='arm64','actual donor arch')
  build['donor']=dict(info=info,binarySHA256=sha(scope.regular(courier/'OrbitCourier',256<<20)),fixtureSHA256=sha(scope.regular(courier/'valid.epub')),path=str(courier));need(build['donor']['fixtureSHA256']==c.FIXTURE,'exact built donor original')
  attach('build.json',build);event('built')
  cmd('boot',[*SIM,'boot',u],90);cmd('bootstatus',[*SIM,'bootstatus',u,'-b'],240);boot=cmd('boot-inventory',[*SIM,'list','devices','-j'],30);need(clean.inventory_state(boot,u)=='Booted','actual owned Booted')
  fresh=cmd('fresh-apps',[*SIM,'listapps',u],40);need(all(x not in fresh for x in (BUNDLE,RUNNER,DONOR)),'fresh app inventory')
  cmd('install-app',[*SIM,'install',u,str(app/'build'/scope.APP)],120);cmd('install-donor',[*SIM,'install',u,str(courier)],120)
  pins={k:build['artifacts']['binaries'][n]['binarySHA256'] for k,n in ((BUNDLE,'app'),(RUNNER,'runner'))};pins[DONOR]=build['donor']['binarySHA256'];native=Native(g,lease,pins,build['artifacts']['binaries']['xctest']['binarySHA256']);exe,container=native.identity()
  cat=container/'Library/Application Support/Collection/index.json'
  if cat.exists():need(c.obj(c.safe(cat,container,1<<20)[0]).get('volumes')==[],'fresh actual catalog')
  prefs=container/'Library/Preferences'/ (BUNDLE+'.plist')
  if prefs.exists():need(not any(k.startswith('owned.') for k in plistlib.loads(c.safe(prefs,container,2<<20)[0])),'no preseeded position')
  mapping=cmd('display',[*SIM,'io',u,'enumerate'],30);display=life.panel(mapping);phone=dict(udid=u,name=lease.name,case=CASE,model='iPhone18,3',ios='27.3',display=display,pixels=[1206,2622]);attach('phone.json',phone);event('booted')
  recordings={}
  def start(mode,request):
   nonlocal record
   need(record is None and mode not in recordings,'one recorder per phase')
   folder=out/mode;stem=STEMS[mode];movie=folder/(stem+'.mp4');a=[*SIM,'io',u,'recordVideo','--display='+display,'--codec=hevc',str(movie)]
   t=time.time()
   with (folder/'record.log').open('xb') as log:record=sp.Popen(a,stdout=log,stderr=sp.STDOUT,start_new_session=True,env=dict(os.environ,NSUnbufferedIO='YES'))
   recordings[mode]=dict(argv=a,request=request,started=t,pid=record.pid,ready=None)
   deadline=time.monotonic()+35
   while b'Recording started' not in life.active_log(folder/'record.log'):
    need(record.poll() is None and time.monotonic()<deadline,'actual recorder readiness');time.sleep(.1)
   recordings[mode]['ready']=time.time();time.sleep(.8);need(record.poll() is None,'recorder stopped before release')
  def stop(mode,request):
   nonlocal record
   need(record is not None and record.pid==recordings[mode]['pid'] and record.poll() is None,'actual original recorder stopped early')
   time.sleep(.8);pid=life.controlled_stop(record);record=None
   recordings[mode].update(endRequest=request,stopped=time.time(),exitCode=0,stopPID=pid,original=adapters[mode].identity(out/mode))
   attach(mode+'/recording.json',recordings[mode])
  command=['xcodebuild','test-without-building','-xctestrun',str(app/'build'/scope.PLAN),'-destination','platform=iOS Simulator,id='+u,'-parallel-testing-enabled','NO','-resultBundlePath',str(out/'Phone.xcresult'),'-only-testing:'+CASE]
  since=time.time()
  with (out/'xctest.log').open('xb') as log:test=sp.Popen(command,cwd=app,stdout=log,stderr=sp.STDOUT,start_new_session=True)
  event('test-start',pid=test.pid,argv=command)
  sender=Sender(c,native,clean,test,out,start,stop,since,exact(repo,'ci/e06-r1-passive-layout-draft/verify_observation.py'));result=sender.run()
  need(test.wait(timeout=150)==0 and record is None,'actual XCTest/recorder failed');event('test-exit',status=0)
  log=h.read(out,out/'xctest.log',32<<20);invocation(log,u);times=marks(log,sender.rows)
  for k in ('summary','tests'):attach('native-'+k+'.json',json.loads(cmd('xcresult-'+k,['xcrun','xcresulttool','get','test-results',k,'--path',str(out/'Phone.xcresult')],60)))
  tree.actual_tests(canon(unpack(c.obj((out/'native-tests.json').read_bytes()))),unpack(c.obj((out/'native-summary.json').read_bytes())),phone)
  need(life.panel(cmd('display-final',[*SIM,'io',u,'enumerate'],30))==display,'actual display mapping drift')
  native.identity();native.runner();scope.source_guard(app,manifest['sourceSHA256'],True)
  need(scope.generated(app,audit)==generated and scope.filelists(app,app/'build',manifest['sourceSHA256'],files)==build['lists'] and scope.artifacts(app/'build')==build['artifacts'],'actual final build/source drift');donor_guard()
  samples={}
  for mode,o in adapters.items():
   folder=out/mode;r=recordings[mode];execution=life.decode(repo,folder,scratch/('decoder-'+mode),h,o,db[mode],r['original']);attach(mode+'/decoder-execution.json',execution)
   sample=o.verify_samples(repo,folder,recorded_identity=r['original']);t=times[mode]
   span=clock.original_span(o.rows(h.read(folder,folder/'pts.txt',64<<20)),r['started'],r['ready'],t['release'],t['first'],t['last'],t['end'],r['stopped']);samples[mode]=dict(sample=sample,span=span)
  attach('replay.json',dict(capture=result,originals=samples,visual='not-evaluated'));event('replayed');success=True
 finally:
  try:
   if test is not None and test.poll() is None:life.stop(test)
  finally:
   try:
    if record is not None and record.poll() is None:life.stop(record,True)
   finally:
    try:
     if owned is not None:
      report=clean.cleanup(owned);attach('cleanup.json',dict(udid=owned,name=lease.name,report=report));need(report['cleanupConfirmed'] is True,'exact UUID cleanup failed');need(clean.inventory_state(cmd('final-inventory',[*SIM,'list','devices','-j'],30),owned) is None,'actual final whole-inventory absence');cleaned=True
     elif lease is not None and lease.issued:raise ValueError('ambiguous create with no owned UUID')
    finally:
     attach('commands.json',commands);attach('lifecycle.json',dict(schema='E06-R1-NATIVE-SENDER-1',commit=ref,case=CASE,events=events,complete=success and cleaned,visual='not-evaluated'))
def evaluate(repo,ref,out):
 repo,out=map(lambda p:Path(p).resolve(),(repo,out));pre,c,scope,life,h,g,tree,clock,setup,clean=modules(repo,ref);_,_,files,audit=scope.inputs(repo);h.private_dir(out)
 def raw(n,limit=32<<20):return h.read(out,out/n,limit)
 def obj(n,limit=32<<20):return unpack(c.obj(raw(n,limit)))
 v=obj('lifecycle.json');need(set(v)=={'schema','commit','case','events','complete','visual'} and (v['schema'],v['commit'],v['case'],v['complete'],v['visual'])==('E06-R1-NATIVE-SENDER-1',ref,CASE,True,'not-evaluated'),'actual successful structural-only sender')
 ev=v['events'];need([x['kind'] for x in ev]==['setup','decoders','created','built','booted','test-start','test-exit','replayed'] and all(c.num(x['epoch']) for x in ev) and all(a['epoch']<b['epoch'] for a,b in zip(ev,ev[1:])),'exact lifecycle')
 events={x['kind']:x for x in ev};setup.verify(repo,ref,obj('setup.json'))
 phone=obj('phone.json');uid=phone['udid'];name=phone['name'];need(str(uuid.UUID(uid)).upper()==uid and name.startswith('DuoE06R1-') and (phone['case'],phone['model'],phone['ios'],phone['pixels'])==(CASE,'iPhone18,3','27.3',[1206,2622]) and (events['created']['udid'],events['created']['name'])==(uid,name),'exact owned phone')
 cleanrow=obj('cleanup.json');need((cleanrow['udid'],cleanrow['name'])==(uid,name) and cleanrow['report']['cleanupConfirmed'] is True and cleanrow['report']['cleanupAbsenceConfirmed'] is True and cleanrow['report']['deleteConfirmed'] is True,'actual strict cleanup')
 cmds=obj('commands.json');labels=['pre-inventory','created-inventory','generate-app','build-app','arch-app','arch-share','arch-runner','arch-xctest','generate-donor','build-donor','arch-donor','boot','bootstatus','boot-inventory','fresh-apps','install-app','install-donor','display','xcresult-summary','xcresult-tests','display-final','final-inventory']
 need([x['label'] for x in cmds]==labels,'exact native command inventory')
 for x in cmds:need(set(x)=={'label','argv','cwd','start','end','rc','stdout','stderr'} and type(x['rc']) is int and x['rc']==0 and c.num(x['start']) and c.num(x['end']) and x['start']<=x['end'] and all(type(x[k]) is bytes and len(x[k])<=1<<20 for k in ('stdout','stderr')),'exact actual bounded command row')
 need(all(a['end']<=b['start'] for a,b in zip(cmds,cmds[1:])),'ordered actual commands')
 by={x['label']:x for x in cmds}
 for label,state in (('pre-inventory',None),('created-inventory','Shutdown'),('boot-inventory','Booted'),('final-inventory',None)):
  r=by[label];need(r['argv']==[*SIM,'list','devices','-j'] and clean.inventory_state(r['stdout'].decode(),uid)==state,'exact whole-inventory '+label)
  items=[(rt,d) for rt,ds in c.obj(r['stdout'])['devices'].items() for d in ds]
  need((h.own_row(items,name,uid) is None)==(state is None),'actual device name/UUID binding')
 for label,args in (('boot',['boot',uid]),('bootstatus',['bootstatus',uid,'-b']),('fresh-apps',['listapps',uid]),('display',['io',uid,'enumerate']),('display-final',['io',uid,'enumerate'])):need(by[label]['argv']==[*SIM,*args],'exact native argument '+label)
 need(all(k not in by['fresh-apps']['stdout'].decode() for k in (BUNDLE,RUNNER,DONOR)) and life.panel(by['display']['stdout'].decode())==phone['display']==life.panel(by['display-final']['stdout'].decode()),'fresh actual apps/display')
 _,_,manifest=pre.reconstruct(repo,ref);build=obj('build.json');root=Path(build['root']);need(root.is_absolute() and root.name=='app','exact disposable root');build_verify(scope,files,audit,manifest,root,build)
 donor=build['donor'];donorroot=root.parent/'donor';courier=donorroot/'build/Build/Products/Debug-iphonesimulator/OrbitCourier.app'
 info=plistlib.loads(donor['info']);need(info['CFBundleIdentifier']==DONOR and info['CFBundleExecutable']=='OrbitCourier' and donor['fixtureSHA256']==c.FIXTURE and donor['path']==str(courier) and re.fullmatch('[0-9a-f]{64}',donor['binarySHA256']),'exact built donor')
 args=['-destination','platform=iOS Simulator,id='+uid,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES']
 for mode,folder,scheme,verb in (('app',root,'DuoReader','build-for-testing'),('donor',donorroot,'OrbitCourier','build')):
  need(by['generate-'+mode]['argv']==['xcodegen','generate'] and by['generate-'+mode]['cwd']==str(folder),'actual generator arguments')
  need(by['build-'+mode]['argv']==['xcodebuild',verb,'-quiet','-project',scheme+'.xcodeproj','-scheme',scheme,'-derivedDataPath','build',*args] and by['build-'+mode]['cwd']==str(folder),'actual exact build arguments')
 for k,row in build['artifacts']['binaries'].items():need(by['arch-'+k]['argv']==['xcrun','lipo','-archs',str(root/'build'/row['executable'])] and by['arch-'+k]['stdout'].strip()==b'arm64','actual target arch')
 need(by['arch-donor']['argv']==['xcrun','lipo','-archs',str(courier/'OrbitCourier')] and by['arch-donor']['stdout'].strip()==b'arm64','actual donor arch')
 need(by['install-app']['argv']==[*SIM,'install',uid,str(root/'build'/scope.APP)] and by['install-donor']['argv']==[*SIM,'install',uid,str(courier)],'actual exact install targets')
 for k in ('summary','tests'):
  r=by['xcresult-'+k];need(r['argv'][:5]==['xcrun','xcresulttool','get','test-results',k] and r['argv'][5:6]==['--path'] and Path(r['argv'][6]).name=='Phone.xcresult' and c.obj(r['stdout'])==obj('native-'+k+'.json'),'actual raw xcresult query')
 tree.actual_tests(canon(obj('native-tests.json')),obj('native-summary.json'),phone);log=raw('xctest.log');invocation(log,uid)
 testrow=events['test-start'];argv=testrow['argv'];need(type(testrow['pid']) is int and testrow['pid']>0 and events['test-exit']['status']==0 and argv[:3]==['xcodebuild','test-without-building','-xctestrun'] and argv[3]==str(root/'build'/scope.PLAN) and argv[4:9]==['-destination','platform=iOS Simulator,id='+uid,'-parallel-testing-enabled','NO','-resultBundlePath'] and Path(argv[9]).name=='Phone.xcresult' and argv[10:]==['-only-testing:'+CASE],'actual exact test process command')
 session=obj('session.json');need(session['completedStages']==list(c.STAGES),'exact completed session')
 dev,exe,container,runner=map(Path,(session['device'],session['exe'],session['container'],session['runner']))
 need(dev.parts[-2:]==(uid,'data') and container.parent==runner.parent==dev/'Containers/Data/Application' and container!=runner and all(str(uuid.UUID(p.name)).upper()==p.name for p in (container,runner)),'actual owned container paths')
 rows=[obj(n+'.json') for n in c.STAGES];result=c.replay(rows,session['nonce'],dev,exe,exact(repo,'ci/e06-r1-passive-layout-draft/verify_observation.py'));times=marks(log,rows);db=obj('decoder-build.json');samples={}
 for mode,stem in STEMS.items():
  folder=out/mode;o=adapter(repo,life,h,stem);r=obj(mode+'/recording.json');de=obj(mode+'/decoder-execution.json');t=times[mode];d=db[mode]
  need(r['argv'][:-1]==[*SIM,'io',uid,'recordVideo','--display='+phone['display'],'--codec=hevc'] and Path(r['argv'][-1]).name==stem+'.mp4' and type(r['pid']) is int and r['pid']>0 and r['stopPID']==r['pid'] and r['exitCode']==0 and b'Recording started' in raw(mode+'/record.log',1<<20),'actual controlled original recorder')
  startrow=rows[c.STAGES.index(mode+'-start')];stoprow=rows[c.STAGES.index(mode+'-stop')]
  need(r['request']==c.obj(startrow['request'])['epoch']<=r['started']<=r['ready']<=t['release'] and r['endRequest']==t['end']<=r['stopped']<=stoprow['ackEpoch'],'actual original request/stop timing')
  ledger=raw(mode+'/pts.txt',64<<20);need(d['architecture']=='arm64' and d['toolchain']==life.TOOLCHAIN and d['sourceSHA256']==sha(o.decoder_source(repo)) and d['started']<=d['finished']<=events['decoders']['epoch'] and de['binarySHA256']==d['binarySHA256'] and de['sourceSHA256']==d['sourceSHA256'] and r['stopped']<=de['started']<=de['finished']<=events['replayed']['epoch'] and de['original']==r['original'] and de['ledgerSHA256']==sha(ledger),'actual decoder provenance')
  samples[mode]=dict(sample=o.verify_samples(repo,folder,recorded_identity=r['original']),span=clock.original_span(o.rows(ledger),r['started'],r['ready'],t['release'],t['first'],t['last'],t['end'],r['stopped']))
 report=dict(capture=result,originals=samples,visual='not-evaluated');need(obj('replay.json')==report,'independent raw replay mismatch')
 return dict(report,commit=ref,case=CASE,device=uid,strictCleanup=True,actualLayoutObservation=True,actualNativeTest=True,visualParityProven=False,sourceRangeProof=False,readingProof=False,chapterEndProof=False,offerProof=False,formalIntegration=False)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('run','replay'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--scratch',type=Path);a=p.parse_args();os.umask(0o077)
 if a.mode=='run':
  need(a.scratch is not None and os.environ.get('GITHUB_SHA')==a.ref and re.fullmatch('[1-9][0-9]*',os.environ.get('GITHUB_RUN_ID','')),'explicit exact CI identity required');run(a.repo,a.ref,a.scratch,a.out);evaluate(a.repo,a.ref,a.out)
 else:print(json.dumps(evaluate(a.repo,a.ref,a.out),sort_keys=True))
