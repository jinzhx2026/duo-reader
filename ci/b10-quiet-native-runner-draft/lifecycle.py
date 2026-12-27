"""Dormant B10 one real ordinary-phone state diagnostic; no recording."""
import itertools,os,platform,plistlib,re,signal,subprocess as sp,sys,time,types,uuid
from pathlib import Path
import prepare as p,state_replay as sr
PINS={'ci/d10-startup-catalog-native-draft/bridge.py':'d2526cedb7d781e395b6c3db89c7d8219c7e00fbd98a09f52503ec5232ee10b0','ci/d10-startup-catalog-native-draft/lifecycle.py':'507e5988fddbc073728aa44df953fe9dce069ed80b4dcaef22e774059675c4e5','ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f','ci/knowledge-two-files-host-draft/host.py':'4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07','ci/archive-live-host-draft/host.py':'944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699','ci/b10-quiet-native-draft/bridge.py':'494b84b1b38b0c766382ae73ffc704359c60263b4070d4af04a8e9a097902871','ci/b10-quiet-native-draft/adapter.py':'e22a89a479418ffc33b0ad85be94fd5af35c1e60ff7eb149709ccaedf5bc5ee3'}
SDK=['Xcode 27.3','Build version 27C47','27.3'];SCOPE='ordinary-phone-cover-policy-00-01-only';KIND='b10-phone-cover-policy-diagnostic-v1';BUNDLE='com.jin.duoreader';RUNNER=BUNDLE+'.uitests.xctrunner';PREFIX='DuoB10Quiet-'
def load(repo,ref,n):
 raw=p.pinned(repo,ref,n,PINS[n]);m=types.ModuleType('b10_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def modules(repo,ref):
 path=list(sys.path);old=sys.modules.get('bridge')
 try:
  b=load(repo,ref,'ci/d10-startup-catalog-native-draft/bridge.py');sys.modules['bridge']=b
  life=load(repo,ref,'ci/d10-startup-catalog-native-draft/lifecycle.py')
  qb=load(repo,ref,'ci/b10-quiet-native-draft/bridge.py');sys.modules['bridge']=qb
  qa=load(repo,ref,'ci/b10-quiet-native-draft/adapter.py')
 finally:
  sys.path[:]=path
  if old is None:sys.modules.pop('bridge',None)
  else:sys.modules['bridge']=old
 v=load(repo,ref,'ci/exact-uuid-cleanup-v2-draft/cleanup.py');g=load(repo,ref,'ci/knowledge-two-files-host-draft/host.py');h=load(repo,ref,'ci/archive-live-host-draft/host.py');s=life.support(repo)
 return b,life,qb,qa,v,g,h,s['ci/e07-consent-native-draft/lifecycle.py'],s['ci/archive-live-generated-v5-draft/generated.py'],s['ci/strict-swift-filelist-draft/filelist.py'],s['ci/knowledge-two-files-lifecycle-draft/prepare_build.py']
def filelists(build,changed,fl,b):
 inter=build/'build/Build/Intermediates.noindex';summary=fl.verify(build,set(changed),inter)
 p.need({k:v['required'] for k,v in summary.items()}=={'DuoReader':1,'DuoReaderUITests':1},'exact strict source counts')
 raw={}
 for target,_ in fl.TARGETS:
  paths=list(itertools.islice(inter.rglob(target+'.build/Objects-normal/arm64/*.SwiftFileList'),fl.MAX_LISTS+1));p.need(0<len(paths)<=fl.MAX_LISTS,'bounded filelists');found={}
  for path in paths:
   data=fl.regular(path);d=p.sha(data)
   if d in summary[target]['matchingFileSHA256']:found[d]=b.blob(data)
  p.need(set(found)==set(summary[target]['matchingFileSHA256']),'exact filelist records');raw[target]=found
 result=dict(buildRoot=str(build),summary=summary,targets=raw);p.need(len(p.canon(result))<=8<<20,'filelist evidence cap');return result
def installed(native,pins,buildhelper,h):
 native.refresh();app=native.app(BUNDLE,'app');runner=native.app(RUNNER,'app');rdata=native.runner();adata=native.app(BUNDLE,'data')
 plug=buildhelper.bundle_executable(runner.parent/'PlugIns/DuoReaderUITests.xctest',BUNDLE+'.uitests',native.root)
 share=buildhelper.bundle_executable(app.parent/'PlugIns/BookShare.appex',BUNDLE+'.share',native.root)
 out=dict(apps={BUNDLE:p.sha(h.read(native.root,app,256<<20)),RUNNER:p.sha(h.read(native.root,runner,256<<20))},pluginSHA256=p.sha(h.read(native.root,plug,256<<20)),shareSHA256=p.sha(h.read(native.root,share,256<<20)))
 p.need(out=={k:pins[k] for k in out},'actual installed executable/extension/plugin mismatch');return adata,rdata,out
def requests(host,native,pins,helper,h,qb,test,logpath,deadline,report):
 folder=None;prior={};runner=None
 for arm,stage in qb.ORDER:
  name=arm+'.'+stage;request=None
  while time.monotonic()<deadline:
   p.need(test.poll() is None and logpath.stat().st_size<=4<<20,'native XCTest exited or log bound')
   if runner is None:
    try:runner=native.runner()
    except sp.CalledProcessError:time.sleep(.5);continue
   docs=runner/'Documents';h.exact_path(docs,runner)
   if not docs.exists():time.sleep(.1);continue
   p.need(docs.is_dir(),'runner Documents')
   folders=list(itertools.islice(docs.glob('b10-cover-*'),2));p.need(len(folders)<=1,'ambiguous native session')
   if not folders:time.sleep(.1);continue
   f=folders[0];h.exact_path(f,runner);p.need(f.is_dir() and f.name.startswith('b10-cover-') and sr.uid(f.name.removeprefix('b10-cover-')) and folder in (None,f),'actual session identity');folder=f
   past={n+suffix for n in prior for suffix in ('','.ack')};names={x.name for x in folder.iterdir()};p.need(past<=names<=past|{name},'unexpected current request/ACK inventory')
   for n,raw in prior.items():p.need(h.read(folder,folder/n,64)==h.read(folder,folder/(n+'.ack'),64)==raw,'prior nonce/ACK drift')
   if name not in names:time.sleep(.1);continue
   request=folder/name;break
  p.need(request is not None,'actual request deadline')
  raw=h.read(folder,request,64);mtime=request.stat().st_mtime;epoch=sr.num(float(raw));p.need(abs(mtime-epoch)<=2 and epoch<=time.time()<epoch+55,'actual current request timestamp')
  adata,rdata,exes=installed(native,pins,helper,h);p.need(rdata==runner and folder.parent==rdata/'Documents','actual runner container drift')
  p.need(h.read(folder,request,64)==raw,'native request changed before ACK');host.accept(request)
  snap=host.snapshots[-1];ack=h.read(folder,request.with_name(name+'.ack'),64)
  p.need(snap['request']==raw==ack and snap['appContainer']==sr.uid(adata.name) and snap['runnerContainer']==sr.uid(rdata.name),'actual request/ACK/container mismatch')
  report['snapshots'].append(sr.pack(dict(snap,session=folder.name,requestMtime=mtime,ack=ack,installed=exes)));prior[name]=raw
 return folder
def fail_log(out,h,b):
 result={}
 for name in ('build.log','xctest.log'):
  path=out/name
  try:result[name]=dict(status='retained',content=b.blob(h.read(out,path,4<<20)))
  except FileNotFoundError:result[name]=dict(status='absent')
  except Exception:result[name]=dict(status='unavailable')
 return result
def diagnostic(repo,build,out):
 repo,build,out=map(lambda x:Path(x).resolve(),(repo,build,out));p.need(platform.system()=='Darwin' and platform.machine()=='arm64' and os.environ.get('DEVELOPER_DIR')=='/Applications/Xcode_27.3.app/Contents/Developer','exact native host')
 p.need(len({repo,build,out})==3 and not build.exists() and not out.exists() and all(not x.is_relative_to(y) for x in (repo,build,out) for y in (repo,build,out) if x!=y),'fresh disjoint paths')
 ref=p.git(repo,'rev-parse','HEAD').decode().strip();b,life,qb,qa,v,g,h,e,gen,fl,bh=modules(repo,ref)
 out.mkdir(mode=0o700);report=dict(kind=KIND,scope=SCOPE,productEvidence=False,recordingAttempted=False,opticalEvidence=False,physicalDeviceEvidence=False,systemSettingChanged=False,diagnosticCompleted=False,sourceCommit=ref,snapshots=[]);lease=None;test=None;phase='toolchain'
 try:
  tools=life.command(v,['xcodebuild','-version']).strip().splitlines()+[life.command(v,['xcrun','--sdk','iphonesimulator','--show-sdk-version']).strip()];p.need(tools==SDK,'exact toolchain')
  h.store(out,out/'toolchain.txt',('\n'.join(tools)+'\n').encode(),1024)
  p.need(re.fullmatch(r'(?:Version: )?2\.46\.0',life.command(v,['xcodegen','--version']).strip()),'exact XcodeGen')
  runtime=life.command(v,[*b.SIM,'list','runtimes','-j']);types_=life.command(v,[*b.SIM,'list','devicetypes','-j']);hits=[r for r in b.obj(runtime)['runtimes'] if r.get('identifier')==b.RT];p.need(len(hits)==1 and hits[0].get('isAvailable') is True and hits[0].get('version')=='27.3' and hits[0].get('buildversion')=='24C64','exact runtime');p.need(len([r for r in b.obj(types_)['devicetypes'] if r.get('identifier')==b.TYPE and r.get('name')=='iPhone 17'])==1,'exact iPhone17 type')
  report.update(runtimeList=b.blob(runtime.encode()),typeList=b.blob(types_.encode()));phase='source';rows,m=p.render(repo,ref);p.need(p.prepare(repo,ref,build)==m,'exact prepared manifest');source={n:p.sha(raw) for n,raw in rows.items()};life.scope(repo,build,source,gen);report['source']=m
  phase='create';lease=b.Lease(v);lease.name=PREFIX+str(uuid.uuid4());u=lease.create();report.update(udid=u,name=lease.name)
  phase='build';logpath=out/'build.log';cmd=['xcodebuild','build-for-testing','-quiet','-project','DuoReader.xcodeproj','-scheme','DuoReader','-derivedDataPath','build','-destination','platform=iOS Simulator,id='+u,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES']
  with logpath.open('xb') as log:
   sp.run(['xcodegen','generate'],cwd=build,stdout=log,stderr=sp.STDOUT,check=True,timeout=120);before=life.scope(repo,build,source,gen,True)
   sp.run(cmd,cwd=build,stdout=log,stderr=sp.STDOUT,check=True,timeout=900)
  after=life.scope(repo,build,source,gen,True);p.need(before==after,'generated raw drift');paths,plan,pins=life.artifacts(repo,build,e,bh);lists=filelists(build,m['changed'],fl,b)
  report.update(generatedBefore=before,generatedAfter=after,binaryPins=pins,filelists=lists,buildCommand=cmd,buildExit=0);phase='boot'
  lease.cmd('boot',u,timeout=90);lease.cmd('bootstatus',u,'-b',timeout=240);row=lease.row();p.need(row['state']=='Booted','owned actual boot');booted=lease.lastRaw
  apps=lease.cmd('listapps',u);p.need(all(n not in apps for n in pins['apps']),'preexisting app');model=lease.cmd('getenv',u,'SIMULATOR_MODEL_IDENTIFIER').strip();ios=lease.cmd('getenv',u,'SIMULATOR_RUNTIME_VERSION').strip();p.need(model=='iPhone18,3' and ios=='27.3','actual model/runtime')
  mapping=lease.cmd('io',u,'enumerate');display=e.panel(mapping)
  report['preflight']=dict(before=b.blob(lease.beforeRaw),created=b.blob(lease.createdRaw),booted=b.blob(booted),createReturn=lease.createReturn,appsBefore=b.blob(apps.encode()),model=model,runtime=ios,mapping=b.blob(mapping.encode()),display=display,deviceRoot=row['dataPath']);phase='install'
  lease.cmd('install',u,str(paths[BUNDLE]),timeout=120);native=b.native_class(g,h)(lease,pins['apps'],pins['pluginSHA256'],time.time());native.app(BUNDLE,'app');app=native.app(BUNDLE,'data');prefs=app/'Library/Preferences/com.jin.duoreader.plist'
  initial=h.read(app,prefs,256<<10) if os.path.lexists(prefs) else None
  if initial is not None:p.need(not {'reader.sample.mist','desk.quiet'}&set(plistlib.loads(initial)),'preexisting test state')
  report['prelaunch']=None if initial is None else sr.blob(initial,256<<10);report['appContainer']=app.name
  p.need(life.artifacts(repo,build,e,bh)[2]==pins and filelists(build,m['changed'],fl,b)==lists and life.scope(repo,build,source,gen,True)==after,'actual build source drift before test');phase='test'
  bundle=out/'Phone.xcresult';cmd=['xcodebuild','test-without-building','-xctestrun',str(plan),'-destination','platform=iOS Simulator,id='+u,'-parallel-testing-enabled','NO','-resultBundlePath',str(bundle),'-only-testing:'+p.CASE];start=time.time();logpath=out/'xctest.log'
  with logpath.open('xb') as log:test=sp.Popen(cmd,cwd=build,stdout=log,stderr=sp.STDOUT,start_new_session=True)
  host=qa.Host(repo,u,native.root,start);folder=requests(host,native,pins,bh,h,qb,test,logpath,time.monotonic()+900,report);p.need(test.wait(timeout=120)==0,'actual XCTest failed');finish=time.time();raw=h.read(out,logpath,4<<20)
  host.finish(raw.decode('utf8','strict'))
  for snap in report['snapshots']:
   n=snap['arm']+'.'+snap['stage'];p.need(h.read(folder,folder/n,64)==h.read(folder,folder/(n+'.ack'),64)==sr.unblob(snap['request'],64),'final nonce/ACK changed')
  summary=life.command(v,['xcrun','xcresulttool','get','test-results','summary','--path',str(bundle)]).encode();tree=life.command(v,['xcrun','xcresulttool','get','test-results','tests','--path',str(bundle)]).encode();life.exact_tests(b.obj(tree),b.obj(summary),p.CASE,u,lease.name,start,finish);life.invocation(raw,p.CASE,u)
  result=sr.replay(report['snapshots'],u,start,finish,raw.decode('utf8','strict'),qb,pins);p.need(life.artifacts(repo,build,e,bh)[2]==pins and filelists(build,m['changed'],fl,b)==lists and life.scope(repo,build,source,gen,True)==after,'actual build source drift after test')
  report.update(start=start,finish=finish,invocation=cmd,xctest=b.blob(raw),summary=b.blob(summary),tree=b.blob(tree),observation=result);phase='complete'
 except Exception as exc:
  report.update(blocker=type(exc).__name__,phase=phase,failure=dict(phase=phase,type=type(exc).__name__,message=str(exc)[:512]),failureLogs=fail_log(out,h,b))
 finally:
  try:
   if test is not None and test.poll() is None:
    try:os.killpg(test.pid,signal.SIGTERM);test.wait(timeout=15)
    except sp.TimeoutExpired:os.killpg(test.pid,signal.SIGKILL);test.wait(timeout=15)
    except ProcessLookupError:pass
  except Exception as exc:report['terminationError']=type(exc).__name__
  finally:
   if lease is not None:
    try:report['cleanup']=lease.cleanup()
    except Exception:report['cleanup']={'cleanupConfirmed':False}
 report['diagnosticCompleted']=phase=='complete' and 'blocker' not in report and 'terminationError' not in report and report.get('cleanup')==b.STRICT
 encoded=p.canon(report);p.need(len(encoded)<=32<<20,'diagnostic cap');h.store(out,out/'checks.json',encoded,32<<20);h.store(out,out/'run.log',b'B10 diagnostic only; no optical, product or OS-on pass.\n',1024)
 return 2
