"""Dormant B02 actual decoder-failure lifecycle; no activation or receipt."""
import argparse,contextlib,hashlib,itertools,json,os,platform,plistlib,re,stat,subprocess as sp,sys,time,types,uuid
from pathlib import Path
sys.dont_write_bytecode=True
FREEZE='bb26af69f7f53bdfa35d9466b4a5927585afd72f';TREE='3204dc78a0853af9bc4f113009e8b717e556d378'
SRC='ci/b02-real-canopy-failure-draft';LIFE='ci/e07-consent-native-draft/lifecycle.py'
HOST='ci/archive-live-host-draft/host.py';GEN='ci/archive-live-generated-v5-draft/generated.py'
STRUCT='ci/archive-live-generated-v5-draft/structural.py';FL='ci/strict-swift-filelist-draft/filelist.py'
CLEAN='ci/exact-uuid-cleanup-v2-draft/cleanup.py';BH='ci/knowledge-two-files-lifecycle-draft/prepare_build.py'
PINS={SRC+'/prepare.py':'5fc86fd72da166f7782d8c42851540cd95d4d3b338dd2a5a08585ba6157c985b',SRC+'/evidence.py':'aa73a967f3dcf7361802fe5f13f5c6c5c172f637dab85b30022f6625f2549495',SRC+'/adapter.py':'b64ff77ee62950baa97027196995e041694aa234ada351c9269212017376fb50',SRC+'/B02RealCanopyFailureUITests.swift':'bfbab703322c37c070680405718fc77092339f88d02d777b908c66cd77e8e5bf',LIFE:'cb2a32a999181442161f916244ba8e665edc273d72235ea7809c79152cc5e876',HOST:'944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699',GEN:'4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802',STRUCT:'a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317',FL:'920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d',CLEAN:'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',BH:'4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7'}
CASE='DuoReaderUITests/B02RealCanopyFailureUITests/testNormalLaunchRealCanopyFailure';STEM='01-b02-canopy'
BUNDLE='com.jin.duoreader';RUNNER=BUNDLE+'.uitests.xctrunner';PREFIX='DuoB02Canopy-'
SIM=['xcrun','simctl'];SCOPE=('DuoReader','DuoReaderUITests','Config','Share','project.yml')
EXPECTED=('toolchain','decoder-built','created','built','booted','installed','record-request','record-ready','test-start','gate-accepted','test-exit','record-stop','structural-replay')
STRICT={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
GATE_FILES={'launch.json':4096,'gate.json':4096,'audit-before.tsv':2<<20,'audit-gate.tsv':2<<20,'canopy-rest.png':24<<20,'tap.json':4096,'end.json':4096,'audit-final.tsv':2<<20,'gate.ack.json':4096,'accept.json':4096,'finish.json':4096}
CAPS={**GATE_FILES,'lifecycle.json':1<<20,'toolchain.json':4096,'runtime-inventory.json':1<<20,'type-inventory.json':1<<20,'pre-inventory.json':1<<20,'created-inventory.json':1<<20,'boot-inventory.json':1<<20,'fresh-apps.txt':1<<20,'phone.json':4096,'build-evidence.json':8<<20,'binary-pins.json':4096,'build.log':32<<20,'xctest.log':32<<20,'native-summary.json':2<<20,'native-tests.json':2<<20,'displays.txt':64<<10,'displays-final.txt':64<<10,'cleanup.json':4096,'installed-before.json':4096,'installed-gate.json':4096,'installed-final.json':4096,'built-genesis.bin':64,'installed-genesis.bin':64,'record.log':1<<20,STEM+'.mp4':1<<30,'pts.txt':64<<20,'decoder.json':4096,'decoder-build.json':4096,'decoder-execution.json':4096,'sample-check.json':1<<20}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=180,umask=0o022)
def unique(rows):
 out={}
 for k,v in rows:need(k not in out,'duplicate JSON');out[k]=v
 return out
def obj(raw):return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def load(repo,ref,n):
 p=repo/n;s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1,'unsafe pinned support')
 raw=p.read_bytes();need(sha(raw)==PINS[n] and raw==git(repo,'show',ref+':'+n)==git(repo,'show',FREEZE+':'+n),'exact frozen support '+n)
 m=types.ModuleType('b02_'+p.stem);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def modules(repo,ref):
 need(re.fullmatch('[a-f0-9]{40}',ref) and git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact runner checkout')
 need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'official B02 source freeze');git(repo,'merge-base','--is-ancestor',FREEZE,ref)
 need(git(repo,'ls-tree','-r',ref,'--',SRC)==git(repo,'ls-tree','-r',FREEZE,'--',SRC),'exact B02 frozen source package')
 old={n:sys.modules.get(n) for n in ('prepare','evidence','host')};m={}
 try:
  for n in ('prepare','evidence'):
   m[n]=load(repo,ref,SRC+'/'+n+'.py');sys.modules[n]=m[n]
  m['adapter']=load(repo,ref,SRC+'/adapter.py')
  for k,n in (('life',LIFE),('h',HOST),('gen',GEN),('tree',STRUCT),('fl',FL),('clean',CLEAN),('bh',BH)):m[k]=load(repo,ref,n)
  h=m['h'];life=m['life'];m['tree'].CASE=CASE;sys.modules['host']=h
  o=life.support(repo,'ci/archive-live-host-draft/original.py');o.STEM=STEM;base=o.decoder_source
  def decoder(r):
   b=base(r);need(b.count(b'"01-archive"')==b.count(b'kCVPixelFormatType_32BGRA')==1,'exact decoder transform')
   return b.replace(b'"01-archive"',b'"01-b02-canopy"').replace(b'kCVPixelFormatType_32BGRA',b'kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange')
  o.decoder_source=decoder;m['original']=o
 finally:
  for n,v in old.items():
   if v is None:sys.modules.pop(n,None)
   else:sys.modules[n]=v
 return types.SimpleNamespace(**m)
def names(raw):return set(os.fsdecode(x) for x in raw.split(b'\0') if x)
@contextlib.contextmanager
def frozen_source_context(root):
 # Historical first compiler's imports are explicitly cwd-dependent.
 # Keep the original package unmodified and isolate its name cache.
 oldcwd=Path.cwd();oldpath=sys.path[:];mods={n:sys.modules.get(n) for n in ('gate','audit')}
 try:
  os.chdir(root)
  for n in mods:sys.modules.pop(n,None)
  yield
 finally:
  os.chdir(oldcwd);sys.path[:]=oldpath
  for n,v in mods.items():
   if v is None:sys.modules.pop(n,None)
   else:sys.modules[n]=v
def prepare_candidate(root,ref,m):
 with frozen_source_context(root):m.prepare.prepare(root,ref)
def source(repo,ref,m):
 p=m.prepare
 with frozen_source_context(repo):
  old,follow,g,overlay=p.load(repo,ref);initial,final=overlay.reconstruct(repo,ref)
 hashes={n:sha(b) for n,b in final.items()}
 need(p.mapsha(hashes)==p.NATIVE_MAP and len(hashes)==39,'exact audited native map')
 baseline=names(git(repo,'ls-tree','-r','--name-only','-z',ref,'--',*SCOPE))
 swift={n for n in baseline|set(final) if n.endswith('.swift')}
 targets={'DuoReader':sorted(n for n in swift if n.startswith('DuoReader/') or n=='Config/Inbox.swift'),'BookShare':sorted(n for n in swift if n.startswith('Share/') or n=='Config/Inbox.swift'),'DuoReaderUITests':sorted(n for n in swift if n.startswith('DuoReaderUITests/'))}
 need({k:len(v) for k,v in targets.items()}=={'DuoReader':82,'BookShare':2,'DuoReaderUITests':17},'exact full compiler source scope')
 return dict(initial=initial,final=hashes,targets=targets,baseline=baseline)
def build_scope(repo,build,ref,m,s,generated=False):
 old={n for n,v in s['initial'].items() if v is not None};new=set(s['initial'])-old
 extra=set(m.gen.EXPECTED) if generated else set()
 need(names(git(build,'diff','--no-ext-diff','--name-only','-z',ref,'--',*SCOPE))==old,'exact changed tracked product sources')
 need(names(git(build,'ls-files','--others','-z','--',*SCOPE))==new|extra,'exact new test/helper/generated scope')
 for n,d in s['final'].items():
  p=build/n;need(sha(p.read_bytes())==d and p.resolve()==p and p.stat().st_nlink==1 and stat.S_IMODE(p.lstat().st_mode)==0o644,'prepared source changed '+n)
 need(sha(m.gen.regular(build,'project.yml',1<<20))==m.gen.SPEC,'exact project spec')
 if not generated:return
 audit=m.gen.load_audit(repo);plists={}
 for n in sorted(extra):
  raw=m.gen.regular(build,n,32768);m.gen.plist_bytes(n,raw,audit);plists[n]=m.gen.blob(raw)
 pbx=m.gen.regular(build,'DuoReader.xcodeproj/project.pbxproj',m.gen.MAX_PBX);m.gen.refs(pbx)
 need(b'B02RealCanopyFailureUITests.swift' in pbx and b'Genesis.mp4' in pbx,'generated test or resource missing')
 return dict(plists=plists,pbx=m.gen.blob(pbx))
def records(raw,root,target,wanted,fl):
 actual=fl.records(raw);lines=[x for x in raw.replace(b'\r\n',b'\n').split(b'\n') if x]
 need(len(lines)==len(actual),'duplicate compiler records')
 prefix=os.fsencode(str(root)+'/');expected={prefix+os.fsencode(n) for n in wanted}
 formal={v for v in actual if any(v.startswith(prefix+p) for p in (b'DuoReader/',b'DuoReaderUITests/',b'Config/',b'Share/'))}
 need(formal==expected,'exact full target filelist '+target)
 return dict(required=len(expected),sha256=sha(raw))
def filelists(build,m,s):
 inter=build/'build/Build/Intermediates.noindex';need(inter.is_dir() and inter.resolve()==inter,'actual intermediates')
 result={}
 for target,wanted in s['targets'].items():
  paths=list(itertools.islice(inter.rglob(target+'.build/Objects-normal/arm64/*.SwiftFileList'),65));need(0<len(paths)<=64,'bounded actual filelist candidates')
  matches=[]
  for p in paths:
   need(p.resolve()==p,'unsafe filelist');b=m.fl.regular(p)
   try:records(b,build,target,wanted,m.fl)
   except ValueError:continue
   matches.append(b)
  need(matches,'complete actual target compiler list '+target);result[target]=m.gen.blob(min(matches,key=sha))
 return result
def validate_build(repo,ref,m,x):
 s=source(repo,ref,m)
 need(type(x) is dict and set(x)=={'version','commit','case','sourceMap','sourceRoot','before','after','filelists','resourceSHA256'} and (x['version'],x['commit'],x['case'],x['sourceMap'],x['resourceSHA256'])==('B02-CANOPY-BUILD-1',ref,CASE,m.prepare.NATIVE_MAP,m.prepare.BAD_SHA),'actual source build identity')
 root=x['sourceRoot'];need(type(root) is str and root.startswith('/') and str(Path(root))==root and '..' not in Path(root).parts and '\n' not in root and '\r' not in root,'canonical actual build root')
 need(x['before']==x['after'] and set(x['before'])=={'plists','pbx'} and set(x['before']['plists'])==set(m.gen.EXPECTED),'generated evidence drift')
 audit=m.gen.load_audit(repo)
 for n,v in x['before']['plists'].items():m.gen.plist_bytes(n,m.gen.decode_blob(v,32768),audit)
 pbx=m.gen.decode_blob(x['before']['pbx'],m.gen.MAX_PBX);m.gen.refs(pbx);need(b'B02RealCanopyFailureUITests.swift' in pbx and b'Genesis.mp4' in pbx,'generated test/resource missing')
 need(set(x['filelists'])==set(s['targets']),'all actual compiler targets')
 return {k:records(m.gen.decode_blob(x['filelists'][k],m.fl.LIMIT),root,k,w,m.fl) for k,w in s['targets'].items()}
def binaries(repo,build,m):
 paths,plan,pins=m.life.artifacts(repo,build);app=paths[BUNDLE];share=m.bh.bundle_executable(app/'PlugIns/BookShare.appex',BUNDLE+'.share',build)
 need(m.life.command(['xcrun','lipo','-archs',str(share)])=='arm64','actual Share architecture')
 resource=m.h.read(build,app/'Genesis.mp4',64);need(resource==m.prepare.BAD,'actual built malformed resource')
 return paths,plan,dict(pins,shareSHA256=sha(m.h.read(build,share,256<<20)),resourceSHA256=sha(resource)),resource
def install_view(m,device,u,pins,runner=False):
 def container(bundle,kind):
  p=Path(m.life.command([*SIM,'get_app_container',u,bundle,kind],12))
  m.h.exact_path(p,device);need(p.is_dir(),'actual container')
  if kind=='app':
   need(p.parent.parent==device/'Containers/Bundle/Application','actual bundle path');m.h.uid(p.parent.name)
  else:
   need(p.parent==device/'Containers/Data/Application','actual data path');m.h.uid(p.name)
   raw=m.h.read(p,p/'.com.apple.mobile_container_manager.metadata.plist',1<<20);need(plistlib.loads(raw).get('MCMMetadataIdentifier')==bundle,'actual data metadata')
  return p
 app=container(BUNDLE,'app');data=container(BUNDLE,'data');exe=m.bh.bundle_executable(app,BUNDLE,device);share=m.bh.bundle_executable(app/'PlugIns/BookShare.appex',BUNDLE+'.share',device)
 res=m.h.read(device,app/'Genesis.mp4',64)
 row=dict(appContainer=m.h.uid(data.name).lower(),bundleContainer=m.h.uid(app.parent.name).lower(),apps={BUNDLE:sha(m.h.read(device,exe,256<<20))},shareSHA256=sha(m.h.read(device,share,256<<20)),resourceSHA256=sha(res))
 need(res==m.prepare.BAD and all(row[k]==pins[k] for k in ('shareSHA256','resourceSHA256')) and row['apps'][BUNDLE]==pins['apps'][BUNDLE],'installed app exact build/resource')
 if runner:
  ra=container(RUNNER,'app');rd=container(RUNNER,'data');rexe=m.bh.bundle_executable(ra,RUNNER,device);plug=m.bh.bundle_executable(ra/'PlugIns/DuoReaderUITests.xctest',BUNDLE+'.uitests',device)
  row.update(runnerContainer=m.h.uid(rd.name).lower(),runnerBundle=m.h.uid(ra.parent.name).lower(),pluginSHA256=sha(m.h.read(device,plug,256<<20)));row['apps'][RUNNER]=sha(m.h.read(device,rexe,256<<20))
  need(row['apps']==pins['apps'] and row['pluginSHA256']==pins['pluginSHA256'] and len({row[k] for k in ('appContainer','bundleContainer','runnerContainer','runnerBundle')})==4,'actual runner/plugin exact identity')
 return row,res,data
def wait_gate(m,device,u,test,record,start):
 end=time.monotonic()+180
 while time.monotonic()<end:
  need(test.poll() is None and record.poll() is None,'actual test/record stopped before gate')
  try:raw=m.life.command([*SIM,'get_app_container',u,RUNNER,'data'],8)
  except sp.CalledProcessError:time.sleep(.2);continue
  runner=Path(raw);m.h.exact_path(runner,device);need(runner.parent==device/'Containers/Data/Application' and runner.is_dir(),'actual runner data container')
  docs=runner/'Documents'
  if not docs.exists():time.sleep(.2);continue
  m.h.exact_path(docs,runner);folders=list(itertools.islice(docs.glob('b02-canopy-*'),2));need(len(folders)<=1,'ambiguous actual test session')
  if not folders:time.sleep(.2);continue
  f=folders[0];m.h.exact_path(f,runner);need(f.is_dir(),'actual gate directory');m.h.uid(f.name.removeprefix('b02-canopy-'))
  n={x.name for x in f.iterdir()};need(n<={'launch.json','gate.json'},'unexpected pre-ACK runner files')
  if n=={'launch.json','gate.json'}:
   r=m.evidence.marker(m.h.read(f,f/'gate.json',4096),('epoch','width','height'));need(start<=r['epoch']<=time.time()<r['epoch']+55,'fresh actual request')
   return f
  time.sleep(.15)
 raise ValueError('actual gate request deadline')
def invocation(m,raw,u):
 import shlex
 lines=raw.decode('utf8','strict').splitlines();cmds=[]
 for l in lines:
  l=l.strip()
  if re.search(r'(?:^|/)xcodebuild test-without-building(?: |$)',l):
   v=shlex.split(l)
   if Path(v[0]).name=='xcodebuild' and v[1:2]==['test-without-building']:cmds.append(v)
 need(len(cmds)==1,'exact actual XCTest invocation');v=cmds[0]
 need([x for x in v if x.startswith('-only-testing:')]==['-only-testing:'+CASE],'actual sole test case')
 for k,w in (('-destination','platform=iOS Simulator,id='+u),('-parallel-testing-enabled','NO')):need(v.count(k)==1 and v[v.index(k)+1]==w,'actual test destination')
 for k,w in (('-xctestrun','DuoReader_iphonesimulator27.3-arm64.xctestrun'),('-resultBundlePath','Phone.xcresult')):need(v.count(k)==1 and Path(v[v.index(k)+1]).name==w,'actual test path')
 expected='-[DuoReaderUITests.B02RealCanopyFailureUITests testNormalLaunchRealCanopyFailure]'
 rows=re.findall(r"(?m)^\s*Test Case '([^']+)' (started|passed|failed|skipped)[^\n]*$",raw.decode())
 need(rows==[(expected,'started'),(expected,'passed')],'actual exact XCTest started/passed')
def inventory(m,raw,name,u,wanted):
 need(m.clean.inventory_state(raw,u)==wanted,'actual exact full inventory')
 rows=[(r,d) for r,ds in obj(raw)['devices'].items() for d in ds];row=m.h.own_row(rows,name,u)
 need(row is None if wanted is None else row is not None and row['state']==wanted and row.get('isAvailable') is True,'actual owned name, type, state')
 return row
def setup(m):
 life=m.life
 need(os.environ.get('DEVELOPER_DIR')=='/Applications/Xcode_27.3.app/Contents/Developer','exact selected Xcode')
 life.tools();metal=life.command(['xcrun','--sdk','iphonesimulator','metal','--version'],45)
 need(re.search(r'(?im)^Apple (?:metal|LLVM) version [0-9]',metal),'actual Metal available')
 xg=life.command(['xcodegen','--version']);need(re.fullmatch(r'(?:Version: )?2\.46\.0',xg),'exact XcodeGen')
 return dict(version=life.TOOLCHAIN,metal=metal,xcodegen=xg)
def runtime(m,r,t):
 rt=[x for x in obj(r)['runtimes'] if x.get('identifier')==m.h.RUNTIME];ty=[x for x in obj(t)['devicetypes'] if x.get('identifier')==m.h.TYPE]
 need(len(rt)==len(ty)==1 and rt[0].get('isAvailable') is True and rt[0].get('version')=='27.3' and rt[0].get('buildversion')=='24C64' and ty[0].get('name')=='iPhone 17','actual exact runtime/type')
def span(m,pts,ev,launch,request,cap,tap,end):
 start=ev['record-request']['epoch'];ready=ev['record-ready']['epoch'];test=ev['test-start']['epoch'];exit=ev['test-exit']['epoch'];stop=ev['record-stop']['epoch']
 need(start<ready<test<=launch<=request<=cap<=tap<=end<=exit<stop,'actual original capture/test/audit chronology')
 duration=pts[-1]-pts[0];need(exit-test-2<=duration<=stop-start+2,'original full span coverage')
 return dict(scope='full-media-span-not-optical-sync',span=duration,toleranceSeconds=2,visual='not-evaluated')
def diagnostic(repo,ref,scratch,out):
 repo,scratch,out=map(lambda p:Path(p).resolve(),(repo,scratch,out));m=modules(repo,ref);h=m.h;life=m.life;o=m.original
 need(not os.path.lexists(out) and not os.path.lexists(scratch) and all(not a.is_relative_to(b) for a in (repo,scratch,out) for b in (repo,scratch,out) if a!=b) and len({repo,scratch,out})==3,'fresh disjoint private roots')
 h.private_dir(out.parent);h.private_dir(scratch.parent);out.mkdir(mode=0o700)
 events=[];lease=None;owned=None;record=test=None;pre=None;gateout=folder=None;completed=cleaned=False;phase='toolchain';reason=None
 def save(n,v):h.store(out,out/n,canon(v),CAPS[n])
 def keep(n,v):h.store(out,out/n,v,CAPS[n])
 def event(n,**kw):events.append(dict(event=n,epoch=time.time(),**kw))
 try:
  save('toolchain.json',setup(m));r=life.command([*SIM,'list','runtimes','-j']).encode();t=life.command([*SIM,'list','devicetypes','-j']).encode();runtime(m,r,t);keep('runtime-inventory.json',r);keep('type-inventory.json',t);event('toolchain')
  phase='source';s=source(repo,ref,m)
  git(repo,'clone','-q','--shared','--no-checkout',str(repo),str(scratch));git(scratch,'checkout','-q','--detach',ref)
  prepare_candidate(scratch,ref,m);build_scope(repo,scratch,ref,m,s)
  phase='decoder';dbfolder=out.parent/'b02-canopy-decoder';db=life.precompile(repo,dbfolder,h,o);save('decoder-build.json',db);event('decoder-built')
  phase='create';lease=h.DeviceLease();lease.name=PREFIX+str(uuid.uuid4())
  pre=life.command([*SIM,'list','devices','-j']).encode();keep('pre-inventory.json',pre);need(h.own_row(h.inventory(),lease.name) is None,'owned name collision')
  u=lease.create();need(h.uid(u)==u,'exact native owned UUID')
  # The helper sets its UUID only from actual successful create output;
  # record ownership immediately after return, before subsequent gates.
  need(m.clean.inventory_state(pre,u) is None,'fresh native UUID already existed');owned=u
  created=life.command([*SIM,'list','devices','-j']).encode();keep('created-inventory.json',created);inventory(m,created,lease.name,u,'Shutdown');event('created',udid=u,name=lease.name)
  phase='build'
  args=['-destination','platform=iOS Simulator,id='+u,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES']
  with (out/'build.log').open('xb') as log:
   sp.run(['xcodegen','generate'],cwd=scratch,stdout=log,stderr=sp.STDOUT,check=True,timeout=120)
   before=build_scope(repo,scratch,ref,m,s,True)
   buildcmd=['xcodebuild','build-for-testing','-quiet','-project','DuoReader.xcodeproj','-scheme','DuoReader','-derivedDataPath','build',*args]
   built=sp.run(buildcmd,cwd=scratch,stdout=log,stderr=sp.STDOUT,check=True,timeout=900)
  after=build_scope(repo,scratch,ref,m,s,True);lists=filelists(scratch,m,s)
  evidence=dict(version='B02-CANOPY-BUILD-1',commit=ref,case=CASE,sourceMap=m.prepare.NATIVE_MAP,sourceRoot=str(scratch),before=before,after=after,filelists=lists,resourceSHA256=m.prepare.BAD_SHA)
  validate_build(repo,ref,m,evidence);save('build-evidence.json',evidence)
  paths,plan,pins,res=binaries(repo,scratch,m);save('binary-pins.json',pins);keep('built-genesis.bin',res);event('built',command=buildcmd,status=built.returncode)
  phase='boot';life.command([*SIM,'boot',u],90);life.command([*SIM,'bootstatus',u,'-b'],240)
  boot=life.command([*SIM,'list','devices','-j']).encode();keep('boot-inventory.json',boot);row=inventory(m,boot,lease.name,u,'Booted')
  device=Path(row['dataPath']);need(device.is_absolute() and device.resolve()==device and device.parts[-2:]==(u,'data'),'owned exact device data root')
  apps=life.command([*SIM,'listapps',u]).encode();keep('fresh-apps.txt',apps);need(all(x.encode() not in apps for x in pins['apps']),'preexisting candidate app')
  model=life.command([*SIM,'getenv',u,'SIMULATOR_MODEL_IDENTIFIER']);ios=life.command([*SIM,'getenv',u,'SIMULATOR_RUNTIME_VERSION']);need((model,ios)==('iPhone18,3','27.3'),'actual exact ordinary phone')
  mapping=life.command([*SIM,'io',u,'enumerate'],40);display=life.panel(mapping);keep('displays.txt',mapping.encode());phone=dict(udid=u,name=lease.name,case=CASE,model=model,ios=ios,display=display,pixels=[1206,2622]);save('phone.json',phone);event('booted')
  phase='install';life.command([*SIM,'install',u,str(paths[BUNDLE])],120)
  initial,res,appdata=install_view(m,device,u,pins);need(not os.path.lexists(appdata/'tmp/shelf-events.tsv'),'preexisting passive shelf audit');save('installed-before.json',initial);keep('installed-genesis.bin',res);event('installed')
  need(binaries(repo,scratch,m)[2]==pins and filelists(scratch,m,s)==lists and build_scope(repo,scratch,ref,m,s,True)==after,'actual pretest build drift')
  phase='record';movie=out/(STEM+'.mp4');request=time.time()
  with (out/'record.log').open('xb') as log:record=sp.Popen([*SIM,'io',u,'recordVideo','--display='+display,'--codec=hevc',str(movie)],stdout=log,stderr=sp.STDOUT,start_new_session=True,env=dict(os.environ,NSUnbufferedIO='YES'))
  events.append(dict(event='record-request',epoch=request,pid=record.pid,codec='hevc',display=display))
  deadline=time.monotonic()+35
  while b'Recording started' not in life.active_log(out/'record.log'):
   need(record.poll() is None and time.monotonic()<deadline,'actual recorder not ready');time.sleep(.1)
  event('record-ready');time.sleep(.8);need(record.poll() is None,'actual recorder stopped before test')
  phase='test';gateout=out/'gate';gateout.mkdir(mode=0o700);start=time.time()
  cmd=['xcodebuild','test-without-building','-xctestrun',str(plan),'-destination','platform=iOS Simulator,id='+u,'-parallel-testing-enabled','NO','-resultBundlePath',str(out/'Phone.xcresult'),'-only-testing:'+CASE]
  with (out/'xctest.log').open('xb') as log:test=sp.Popen(cmd,cwd=scratch,stdout=log,stderr=sp.STDOUT,start_new_session=True)
  event('test-start',pid=test.pid,case=CASE)
  folder=wait_gate(m,device,u,test,record,start)
  host=m.adapter.Host(repo,u,device,display,start,gateout)
  # Actual screenshot/audit and installed malformed resource gates are inside
  # the frozen Host; it never primes the app or simulates a failure callback.
  accept=host.accept(folder/'gate.json',test);need(record.poll() is None,'original stopped before actual gate')
  gate,res,_=install_view(m,device,u,pins,True);need(all(gate[k]==initial[k] for k in ('appContainer','bundleContainer','shareSHA256','resourceSHA256')),'actual prelaunch/gate container drift')
  need(all(gate[k]==accept[k] for k in ('appContainer','runnerContainer','bundleContainer')),'actual gate/installed container mismatch')
  save('installed-gate.json',gate)
  # Capture actual native runner ACK bytes, never reconstruct from returned data.
  ack=h.read(folder,folder/'gate.ack.json',4096);h.store(gateout,gateout/'gate.ack.json',ack,4096)
  h.store(gateout,gateout/'accept.json',canon(accept),4096);event('gate-accepted')
  deadline=time.monotonic()+240
  while not (folder/'end.json').is_file():
   need(test.poll() is None and record.poll() is None and time.monotonic()<deadline,'actual end marker missing');time.sleep(.2)
  finish=host.finish();h.store(gateout,gateout/'finish.json',canon(finish),4096)
  final,res,_=install_view(m,device,u,pins,True);need(gate==final,'actual installed final identity drift');save('installed-final.json',final)
  need(h.read(folder,folder/'gate.ack.json',4096)==ack,'actual final ACK changed')
  need(set(x.name for x in gateout.iterdir())==set(GATE_FILES),'exact gate outputs')
  for n,lim in GATE_FILES.items():keep(n,h.read(gateout,gateout/n,lim))
  need(test.wait(timeout=120)==0 and record.poll() is None,'actual sole XCTest or original recorder failed');event('test-exit',status=0)
  time.sleep(.8);pid=life.controlled_stop(record);record=None;recorded=o.identity(out);event('record-stop',pid=pid,exitCode=0,controlledStop=True,original=recorded)
  phase='replay';result=out/'Phone.xcresult'
  summary=life.command(['xcrun','xcresulttool','get','test-results','summary','--path',str(result)],60).encode();tree=life.command(['xcrun','xcresulttool','get','test-results','tests','--path',str(result)],60).encode();keep('native-summary.json',summary);keep('native-tests.json',tree);m.tree.actual_tests(tree,obj(summary),phone)
  invocation(m,h.read(out,out/'xctest.log',CAPS['xctest.log']),u)
  mapping=life.command([*SIM,'io',u,'enumerate'],40);keep('displays-final.txt',mapping.encode());need(life.panel(mapping)==display,'actual LCD mapping drift')
  need(binaries(repo,scratch,m)[2]==pins and filelists(scratch,m,s)==lists and build_scope(repo,scratch,ref,m,s,True)==after,'actual final build drift')
  de=life.decode(repo,out,dbfolder,h,o,db,recorded);save('decoder-execution.json',de);samples=o.verify_samples(repo,out,recorded_identity=recorded);save('sample-check.json',samples)
  phase='complete';event('structural-replay');completed=True
 except Exception as exc:
  reason=dict(phase=phase,type=type(exc).__name__,message=str(exc)[:512])
  # A failure retains only already observed, bounded allowlisted bytes.
  # Never reconstruct an absent ACK or any missing screenshot.
  if gateout is not None:
   for n,lim in GATE_FILES.items():
    if os.path.lexists(out/n):continue
    candidate=gateout/n
    if n=='gate.ack.json' and not os.path.lexists(candidate) and folder is not None:candidate=folder/n
    if os.path.lexists(candidate):
     try:keep(n,h.read(candidate.parent,candidate,lim))
     except (OSError,ValueError):pass
 finally:
  try:
   if test is not None and test.poll() is None:life.stop(test)
  finally:
   try:
    if record is not None and record.poll() is None:life.stop(record,True)
   finally:
    try:
     # A failed create inventory can still leave an exact returned UUID
     # recorded by DeviceLease. Never recover through name-only selection.
     if owned is None and lease is not None and lease.udid is not None and pre is not None and m.clean.inventory_state(pre,lease.udid) is None:
      owned=lease.udid
     if owned is not None:
      report=m.clean.cleanup(owned);save('cleanup.json',dict(udid=owned,name=lease.name,report=report));cleaned=report==STRICT
     elif lease is not None and lease.issued:reason=reason or dict(phase='cleanup',type='AmbiguousCreate',message='no exact owned UUID')
    finally:
     result=dict(version='B02-CANOPY-LIFECYCLE-1',case=CASE,commit=ref,events=events,diagnosticCompleted=completed and cleaned and reason is None,acceptance='not-evaluated')
     if not result['diagnosticCompleted']:result['failure']=reason or dict(phase='cleanup',type='StrictCleanupFailed',message='exact cleanup not confirmed')
     save('lifecycle.json',result)
 need(completed and cleaned and reason is None,'B02 native diagnostic did not complete')
 try:return evaluate(repo,ref,out)
 except Exception as exc:
  # Local final replay is a required gate; atomically demote a candidate
  # lifecycle if independent replay fails. Receiver also replays raw bytes.
  result['diagnosticCompleted']=False;result['failure']=dict(phase='final-replay',type=type(exc).__name__,message=str(exc)[:512])
  tmp=out/'lifecycle.invalid.tmp';h.store(out,tmp,canon(result),CAPS['lifecycle.json']);os.replace(tmp,out/'lifecycle.json')
  raise
def evaluate(repo,ref,out):
 """Only local raw replay after authenticated extraction; no native invocation."""
 repo,out=map(lambda p:Path(p).resolve(),(repo,out));m=modules(repo,ref);h=m.h;h.private_dir(out)
 def raw(n):return h.read(out,out/n,CAPS[n])
 def read(n):return obj(raw(n))
 l=read('lifecycle.json')
 need(type(l) is dict and set(l)=={'version','case','commit','events','diagnosticCompleted','acceptance'} and (l['version'],l['case'],l['commit'],l['diagnosticCompleted'],l['acceptance'])==('B02-CANOPY-LIFECYCLE-1',CASE,ref,True,'not-evaluated'),'successful actual B02 lifecycle required')
 events=l['events'];need(type(events) is list and tuple(x['event'] for x in events)==EXPECTED,'exact lifecycle event sequence');ev={x['event']:x for x in events};ts=[m.evidence.num(x['epoch']) for x in events];need(all(a<b for a,b in zip(ts,ts[1:])),'ordered lifecycle events')
 shapes={'created':{'udid','name'},'built':{'command','status'},'record-request':{'pid','codec','display'},'test-start':{'pid','case'},'test-exit':{'status'},'record-stop':{'pid','exitCode','controlledStop','original'}}
 need(all(set(x)=={'event','epoch'}|shapes.get(x['event'],set()) for x in events),'exact lifecycle event shapes')
 tool=read('toolchain.json');need(set(tool)=={'version','metal','xcodegen'} and tool['version']==m.life.TOOLCHAIN and re.search(r'(?im)^Apple (?:metal|LLVM) version [0-9]',tool['metal']) and re.fullmatch(r'(?:Version: )?2\.46\.0',tool['xcodegen']),'actual toolchain')
 runtime(m,raw('runtime-inventory.json'),raw('type-inventory.json'))
 phone=read('phone.json');need(set(phone)=={'udid','name','case','model','ios','display','pixels'} and (phone['case'],phone['model'],phone['ios'],phone['pixels'])==(CASE,'iPhone18,3','27.3',[1206,2622]),'actual ordinary phone')
 u=phone['udid'];name=phone['name'];need(m.h.uid(u)==u and name.startswith(PREFIX) and m.h.uid(name.removeprefix(PREFIX)).lower()==name.removeprefix(PREFIX),'exact native lease identity')
 need(ev['created']['udid']==u and ev['created']['name']==name,'actual creation binding')
 expected_build=['xcodebuild','build-for-testing','-quiet','-project','DuoReader.xcodeproj','-scheme','DuoReader','-derivedDataPath','build','-destination','platform=iOS Simulator,id='+u,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES']
 need(ev['built']['command']==expected_build and type(ev['built']['status']) is int and ev['built']['status']==0,'actual exact signed build invocation')
 for n,w in (('pre-inventory.json',None),('created-inventory.json','Shutdown'),('boot-inventory.json','Booted')):inventory(m,raw(n),name,u,w)
 need(read('cleanup.json')==dict(udid=u,name=name,report=STRICT),'strict owned UUID cleanup')
 pins=read('binary-pins.json');need(set(pins)=={'apps','pluginSHA256','planSHA256','shareSHA256','resourceSHA256'} and set(pins['apps'])=={BUNDLE,RUNNER} and all(h.digest(x) for x in (*pins['apps'].values(),pins['pluginSHA256'],pins['planSHA256'],pins['shareSHA256'])) and pins['resourceSHA256']==m.prepare.BAD_SHA,'exact binary resource pins')
 need(raw('built-genesis.bin')==raw('installed-genesis.bin')==m.prepare.BAD,'exact actual separate malformed movie resource')
 need(all(x.encode() not in raw('fresh-apps.txt') for x in pins['apps']),'fresh candidate app absence')
 raw('build.log');build=validate_build(repo,ref,m,read('build-evidence.json'))
 before,gate,final=(read(n) for n in ('installed-before.json','installed-gate.json','installed-final.json'))
 basekeys={'appContainer','bundleContainer','apps','shareSHA256','resourceSHA256'};other={'runnerContainer','runnerBundle','pluginSHA256'}
 need(set(before)==basekeys and set(gate)==set(final)==basekeys|other and gate==final and before['apps']=={BUNDLE:pins['apps'][BUNDLE]} and gate['apps']==pins['apps'],'actual installed application/runner identities')
 need(all(before[k]==gate[k] for k in basekeys-{'apps'}) and all(gate[k]==pins[k] for k in ('pluginSHA256','shareSHA256','resourceSHA256')),'actual installed same binary/resource identity')
 ids=(gate['appContainer'],gate['bundleContainer'],gate['runnerContainer'],gate['runnerBundle']);need(len(set(ids))==4 and all(h.uid(x).lower()==x for x in ids),'exact installed container UUIDs')
 need(m.life.panel(raw('displays.txt').decode())==m.life.panel(raw('displays-final.txt').decode())==phone['display'],'actual same integrated LCD')
 m.tree.actual_tests(raw('native-tests.json'),read('native-summary.json'),phone);invocation(m,raw('xctest.log'),u)
 need(ev['test-start']['case']==CASE and type(ev['test-start']['pid']) is int and ev['test-start']['pid']>0 and ev['test-exit']['status']==0,'actual sole test process')
 rr,st=ev['record-request'],ev['record-stop'];need(rr['codec']=='hevc' and rr['display']==phone['display'] and type(rr['pid']) is int and rr['pid']>0 and rr['pid']!=ev['test-start']['pid'] and st['pid']==rr['pid'] and st['exitCode']==0 and st['controlledStop'] is True and b'Recording started' in raw('record.log'),'actual controlled original recorder')
 e=m.evidence;launch=e.marker(raw('launch.json'),('epoch',))['epoch'];req=e.marker(raw('gate.json'),('epoch','width','height'));tap=e.marker(raw('tap.json'),('epoch',))['epoch'];end=e.marker(raw('end.json'),('epoch',))['epoch']
 need(req['height']>req['width']>0,'actual portrait marker')
 a=read('accept.json');f=read('finish.json');need(set(a)=={'pid','failureEpoch','completeEpoch','auditSHA256','restMAE','bookMAE','downsampleTop','pixels','snapshotSHA256','udid','appContainer','runnerContainer','bundleContainer','resourceSHA256','captureStart','captureEnd','ackStart','ackEnd'},'exact actual acceptance row')
 need(a['udid']==u.lower() and all(a[k]==gate[k] for k in ('appContainer','runnerContainer','bundleContainer','resourceSHA256')),'actual gate identity')
 ab=raw('audit-before.tsv');ag=raw('audit-gate.tsv');af=raw('audit-final.tsv');need(e.prefix(ab,ag),'actual append-only gate')
 e.gate(ab,launch,req['epoch'],a['captureStart'],a['captureStart']);gg=e.gate(ag,launch,req['epoch'],a['captureStart'],a['captureEnd'])
 pv=e.poster(raw('canopy-rest.png'),h.read(repo,repo/m.prepare.REST,16<<20),h.read(repo,repo/m.prepare.BOOK,16<<20));need(all(a[k]==v for k,v in {**gg,**pv}.items()),'actual independent screenshot/audit replay')
 ack=read('gate.ack.json');need(ack==dict(requestEpoch=req['epoch'],captureEnd=a['captureEnd'],snapshotSHA256=pv['snapshotSHA256'],auditSHA256=gg['auditSHA256']),'actual raw ACK exact')
 # ACK publication is bounded by the original request, and the gate event
 # records only completion of host-side checks, possibly after actual tap.
 need(a['captureEnd']<=a['ackStart']<=a['ackEnd']<=req['epoch']+55 and a['ackEnd']<=tap and a['ackEnd']<=ev['gate-accepted']['epoch']<=ev['test-exit']['epoch'],'actual fresh ACK chronology')
 need(f==e.final(ag,af,launch,a['ackEnd'],tap,end),'actual final same PID/tap replay')
 db=read('decoder-build.json');de=read('decoder-execution.json');ledger=raw('pts.txt');o=m.original
 need(db['sourceSHA256']==sha(o.decoder_source(repo)) and db['architecture']=='arm64' and db['toolchain']==m.life.TOOLCHAIN and h.digest(db['binarySHA256']) and db['started']<=db['finished']<=ev['decoder-built']['epoch'] and de['binarySHA256']==db['binarySHA256'] and de['sourceSHA256']==db['sourceSHA256'] and st['epoch']<=de['started']<=de['finished']<=ev['structural-replay']['epoch'] and de['original']==st['original'] and de['ledgerSHA256']==sha(ledger),'actual exact decoder provenance')
 samples=o.verify_samples(repo,out,recorded_identity=st['original']);need(samples==read('sample-check.json'),'actual original sample replay')
 coverage=span(m,o.rows(ledger),ev,launch,req['epoch'],a['captureEnd'],tap,end)
 return dict(version='B02-CANOPY-1',commit=ref,case=CASE,device=u,build=build,gate=a,final=f,span=coverage,strictCleanup=True,visual='static-poster-only',motion='not-evaluated',formalIntegration=False)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('diagnostic','replay'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--scratch',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();os.umask(0o077)
 if a.mode=='diagnostic':
  need(a.scratch is not None and os.environ.get('GITHUB_SHA')==a.ref and re.fullmatch('[1-9][0-9]*',os.environ.get('GITHUB_RUN_ID','')),'actual authorized CI only')
  diagnostic(a.repo,a.ref,a.scratch,a.out);print('B02_CANOPY_NATIVE_STRUCTURAL_OK',flush=True)
 else:print(canon(evaluate(a.repo,a.ref,a.out)).decode())
