"""Dormant actual D04 two-container synthetic purge persistence, no media."""
import argparse,itertools,os,platform,re,signal,subprocess as sp,time
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bridge as b
PINS={'ci/e07-consent-native-draft/lifecycle.py':'cb2a32a999181442161f916244ba8e665edc273d72235ea7809c79152cc5e876','ci/archive-live-generated-v5-draft/generated.py':'4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802','ci/strict-swift-filelist-draft/filelist.py':'920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d','ci/knowledge-two-files-lifecycle-draft/prepare_build.py':'4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7'}
SDK=['Xcode 27.3','Build version 27C47','27.3'];SCOPE='synthetic-purge-normal-stop-relaunch-state-only'
def command(v,args,timeout=60):
 p=v.bounded_run(args,timeout=timeout,check=False,capture_output=True,text=True);b.need(p.returncode==0,'native command failed');return v.decode(p.stdout)
def support(repo):return {n:b.module(repo,n,p) for n,p in PINS.items()}
def exact_tests(tree,summary,case,uid,name,start,finish):
 leaves=[]
 def walk(node,inside=False,depth=0):
  b.need(type(node) is dict and depth<12,'bad XCTest tree');inside=inside or (node.get('nodeType')=='UI test bundle' and node.get('name')=='DuoReaderUITests')
  if node.get('nodeType')=='Test Case':leaves.append((inside,node.get('nodeIdentifier'),node.get('result')))
  children=node.get('children',[]);b.need(type(children) is list and len(children)<100,'bad XCTest children')
  for x in children:walk(x,inside,depth+1)
 roots=tree.get('testNodes');b.need(type(roots) is list and 0<len(roots)<10,'bad XCTest root')
 for n in roots:walk(n)
 want=case.split('/',1)[1];b.need(len(leaves)==1 and leaves[0][0] and leaves[0][1] in (want,want+'()') and leaves[0][2]=='Passed','wrong exact actual case')
 counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
 b.need(summary.get('result')=='Passed' and all(type(summary.get(k)) is int and summary[k]==n for k,n in dict(counts,totalTestCount=1).items()),'actual XCTest outcome')
 cfg=summary.get('devicesAndConfigurations');b.need(type(cfg) is list and len(cfg)==1 and all(type(cfg[0].get(k)) is int and cfg[0][k]==n for k,n in counts.items()),'actual device summary counts')
 d=cfg[0]['device'];b.need(b.uid(d['deviceId'])==uid and d.get('deviceName')==name and d.get('architecture')=='arm64' and d.get('osBuildNumber')=='24C64' and d.get('osVersion')=='27.3' and d.get('platform')=='iOS Simulator' and d.get('modelName') in ('iPhone','iPhone 17'),'actual test device')
 b.need(start-2<=b.num(summary['startTime'])<=b.num(summary['finishTime'])<=finish+2,'summary case chronology')
def invocation(raw,case,uid):
 import shlex
 text=raw.decode('utf8','strict');cmds=[]
 for line in text.splitlines():
  if re.search(r'(?:^|/)xcodebuild test-without-building(?: |$)',line.strip()):
   a=shlex.split(line.strip())
   if Path(a[0]).name=='xcodebuild' and a[1:2]==['test-without-building']:cmds.append(a)
 b.need(len(cmds)==1,'actual invocation missing');a=cmds[0]
 b.need([x for x in a if x.startswith('-only-testing:')]==['-only-testing:'+case],'actual invocation case')
 for k,v in (('-destination','platform=iOS Simulator,id='+uid),('-parallel-testing-enabled','NO')):b.need(a.count(k)==1 and a[a.index(k)+1]==v,'actual invocation device')
 for k,v in (('-xctestrun','DuoReader_iphonesimulator27.3-arm64.xctestrun'),('-resultBundlePath','Phone.xcresult')):b.need(a.count(k)==1 and Path(a[a.index(k)+1]).name==v,'actual invocation path')
 klass,method=case.split('/')[1:];expected='-[DuoReaderUITests.'+klass+' '+method+']'
 actual=re.findall(r"(?m)^\s*Test Case '([^']+)' (started|passed|failed|skipped)[^\n]*$",text);b.need(actual==[(expected,'started'),(expected,'passed')],'actual XCTest start/pass')
def scope(repo,build,rows,g,generated=False):
 allowed=set(g.EXPECTED) if generated else set();b.need(not set(rows)&set(g.EXPECTED),'unexpected generated source')
 for n,h in rows.items():b.need(b.sha(g.regular(build,n,32<<20))==h,'actual source drift '+n)
 for n in ('DuoReader','DuoReaderUITests','Config','Share'):
  root=build/n;expect={p for p in set(rows)|allowed if p.startswith(n+'/')};dirs={str(x) for p in expect for x in Path(p).parents if str(x).startswith(n+'/')}
  b.need(root.resolve()==root and root.is_dir() and {str(x.relative_to(build)) for x in root.rglob('*') if not x.is_dir() or x.is_symlink()}==expect and {str(x.relative_to(build)) for x in root.rglob('*') if x.is_dir() and not x.is_symlink()}==dirs,'actual prepared scope drift')
 if generated:
  audit=g.load_audit(repo);pbx=g.regular(build,'DuoReader.xcodeproj/project.pbxproj',g.MAX_PBX);g.refs(pbx);plists={}
  for n in g.EXPECTED:
   raw=g.regular(build,n,32768);g.plist_bytes(n,raw,audit);plists[n]=b.blob(raw)
  return dict(plists=plists,pbx=b.blob(pbx))
def targets(source):
 swift={n for n in source if n.endswith('.swift')}
 result={'DuoReader':sorted(x for x in swift if x.startswith('DuoReader/') or x=='Config/Inbox.swift'),'DuoReaderUITests':sorted(x for x in swift if x.startswith('DuoReaderUITests/')),'BookShare':sorted(x for x in swift if x.startswith('Share/') or x=='Config/Inbox.swift')}
 b.need(all(result.values()) and len(result['BookShare'])==2,'exact full compiler source scope');return result
def records(raw,root,want,fl):
 actual=fl.records(raw);lines=[x for x in raw.replace(b'\r\n',b'\n').split(b'\n') if x]
 b.need(len(lines)==len(actual),'duplicate compiler records')
 prefix=os.fsencode(str(root)+'/');expected={prefix+os.fsencode(n) for n in want}
 formal={x for x in actual if any(x.startswith(prefix+p) for p in (b'DuoReader/',b'DuoReaderUITests/',b'Config/',b'Share/'))}
 b.need(formal==expected,'exact full target filelist');return len(expected)
def files(build,changed,source,fl):
 inter=build/'build/Build/Intermediates.noindex';b.need(inter.is_dir() and inter.resolve()==inter,'actual intermediates')
 summary=fl.verify(build,set(changed),inter);b.need({k:v['required'] for k,v in summary.items()}=={'DuoReader':35,'DuoReaderUITests':2},'exact strict changed compiler counts')
 raw={};want=targets(source)
 for target,expected in want.items():
  paths=list(itertools.islice(inter.rglob(target+'.build/Objects-normal/arm64/*.SwiftFileList'),fl.MAX_LISTS+1));b.need(0<len(paths)<=fl.MAX_LISTS,'exact compiler filelist count');found={}
  for p in paths:
   b.need(p.resolve()==p,'unsafe actual filelist');data=fl.regular(p);d=b.sha(data)
   if target in summary and d not in summary[target]['matchingFileSHA256']:continue
   try:records(data,build,expected,fl)
   except ValueError:continue
   found[d]=b.blob(data)
  b.need(found and (target not in summary or set(found)==set(summary[target]['matchingFileSHA256'])),'exact full target compiler filelist evidence');raw[target]=found
 result=dict(buildRoot=str(build),summary=summary,targets=raw,fullCounts={n:len(v) for n,v in want.items()});b.need(len(b.canon(result))<=8<<20,'filelist evidence cap');return result
def artifacts(repo,build,e,p):
 paths,plan,pins=e.artifacts(repo,build);share=p.bundle_executable(paths[b.BUNDLE]/'PlugIns/BookShare.appex',b.BUNDLE+'.share',build)
 b.need(e.command(['xcrun','lipo','-archs',str(share)])=='arm64','actual Share binary architecture');pins['shareSHA256']=b.sha(share.read_bytes());return paths,plan,pins
def group_absent(pid):
 try:os.killpg(pid,0)
 except ProcessLookupError:return True
 return False
def cleanup_test(test):
 if test is None:return True
 pid=test.pid
 for sig in (signal.SIGTERM,signal.SIGKILL):
  if group_absent(pid):break
  try:os.killpg(pid,sig)
  except ProcessLookupError:break
  end=time.monotonic()+15
  while time.monotonic()<end:
   test.poll()
   if group_absent(pid):break
   time.sleep(.10)
 test.wait(timeout=2);return group_absent(pid)
def run_case(repo,build,caseout,lease,kind,pre,f,seed,v,h,g,pins,paths,plan):
 case=pre.CASES[kind];caseout.mkdir(mode=0o700);native=None;test=None;report=dict(kind=kind,case=case,syntheticSeed=True,complete=False)
 logpath=caseout/'xctest.log'
 try:
  u=lease.udid or lease.create();report.update(udid=u,name=lease.name)
  b.need(lease.row()['state']=='Shutdown','fresh dedicated device shutdown')
  lease.cmd('boot',u,timeout=90);lease.cmd('bootstatus',u,'-b',timeout=240);b.need(lease.row()['state']=='Booted','actual device boot');booted=lease.lastRaw
  before=lease.cmd('listapps',u);b.need(all(x not in before for x in pins['apps']),'preexisting app')
  model=lease.cmd('getenv',u,'SIMULATOR_MODEL_IDENTIFIER').strip();runtime=lease.cmd('getenv',u,'SIMULATOR_RUNTIME_VERSION').strip()
  b.need(model=='iPhone18,3' and runtime=='27.3','actual model/runtime')
  report['preflight']=dict(before=b.blob(lease.beforeRaw),created=b.blob(lease.createdRaw),booted=b.blob(booted),createReturn=lease.createReturn,appsBefore=b.blob(before.encode()),model=model,runtime=runtime)
  lease.cmd('install',u,str(paths[b.BUNDLE]),timeout=120)
  native=b.native_class(g,h)(lease,pins['apps'],pins['pluginSHA256'],time.time());container=native.app(b.BUNDLE,'data');executable=native.app(b.BUNDLE,'app')
  beforeSeed=b.process(native,executable);b.need(b.process_ids(beforeSeed,native.root,executable)==[],'actual prelaunch target already running')
  prelaunch=seed.seed_fresh(native,lease,kind);afterSeed=b.process(native,executable);b.need(b.process_ids(afterSeed,native.root,executable)==[],'target ran during synthetic seed')
  report.update(seed=b.rawset(prelaunch),appContainer=container.name,appExecutable=str(executable),deviceRoot=str(native.root),seedProcess=dict(before=beforeSeed,after=afterSeed))
  bundle=caseout/'Phone.xcresult';cmd=['xcodebuild','test-without-building','-xctestrun',str(plan),'-destination','platform=iOS Simulator,id='+u,'-parallel-testing-enabled','NO','-resultBundlePath',str(bundle),'-only-testing:'+case]
  start=time.time()
  with logpath.open('xb') as log:test=sp.Popen(cmd,cwd=build,stdout=log,stderr=sp.STDOUT,start_new_session=True)
  host=b.Host(h,f,native,kind,container,executable,caseout,test,time.monotonic()+1500);rows=host.run()
  b.need(test.wait(timeout=120)==0,'actual case failed');finish=time.time();report.update(start=start,finish=finish,rows=rows)
  raw=h.read(caseout,logpath,16<<20);invocation(raw,case,u)
  summary=command(v,['xcrun','xcresulttool','get','test-results','summary','--path',str(bundle)]).encode();tree=command(v,['xcrun','xcresulttool','get','test-results','tests','--path',str(bundle)]).encode()
  exact_tests(b.obj(tree),b.obj(summary),case,u,lease.name,start,finish);b.replay(f,kind,rows,start,finish,native.root,executable,report['seedProcess'],container.name)
  report.update(summary=b.blob(summary),tree=b.blob(tree),xctest=b.blob(raw),complete=True)
 except Exception as exc:report['blocker']=type(exc).__name__
 finally:
  try:report['testGroupCleaned']=cleanup_test(test)
  except Exception:report['testGroupCleaned']=False
  try:report['cleanup']=lease.cleanup()
  except Exception:report['cleanup']={'cleanupConfirmed':False}
 return report
def diagnostic(repo,build,out):
 repo,build,out=map(lambda x:Path(x).resolve(),(repo,build,out))
 b.need(platform.system()=='Darwin' and platform.machine()=='arm64','native Mac only')
 b.need(len({repo,build,out})==3 and not build.exists() and not out.exists() and all(not x.is_relative_to(y) for x in (repo,build,out) for y in (repo,build,out) if x!=y),'fresh disjoint paths')
 pre,f,seed,v,h,g=b.modules(repo);s=support(repo);e=s['ci/e07-consent-native-draft/lifecycle.py'];gen=s['ci/archive-live-generated-v5-draft/generated.py'];fl=s['ci/strict-swift-filelist-draft/filelist.py'];p=s['ci/knowledge-two-files-lifecycle-draft/prepare_build.py']
 out.mkdir(mode=0o700);report=dict(kind='d04-synthetic-purge-durability-diagnostic-v1',scope=SCOPE,productEvidence=False,recordingAttempted=False,visual='not-evaluated',crashConsistency='not-evaluated',syntheticSeed=True,diagnosticCompleted=False,cases=[])
 lease=None
 try:
  tools=command(v,['xcodebuild','-version']).strip().splitlines()+[command(v,['xcrun','--sdk','iphonesimulator','--show-sdk-version']).strip()];b.need(tools==SDK,'actual Xcode SDK')
  h.store(out,out/'toolchain.txt',('\n'.join(tools)+'\n').encode(),1024)
  runtimes=b.obj(command(v,[*b.SIM,'list','runtimes','-j']))['runtimes'];hits=[r for r in runtimes if r.get('identifier')==b.RT];b.need(len(hits)==1 and hits[0].get('isAvailable') is True and hits[0].get('version')=='27.3' and hits[0].get('buildversion')=='24C64','actual exact runtime unavailable')
  types=b.obj(command(v,[*b.SIM,'list','devicetypes','-j']))['devicetypes'];b.need(len([r for r in types if r.get('identifier')==b.TYPE and r.get('name')=='iPhone 17'])==1,'actual iPhone17 unavailable')
  ref=b.git(repo,'rev-parse','HEAD').decode().strip();rows,m=pre.render(repo,ref);manifest=pre.prepare(repo,ref,build);source={n:b.sha(raw) for n,raw in rows.items()}
  b.need(manifest['allSourceSHA256']==pre.mapsha(source) and manifest['changed']==m,'exact source preparation');scope(repo,build,source,gen)
  lease=b.Lease(v);u=lease.create()
  logpath=out/'build.log'
  with logpath.open('xb') as log:
   sp.run(['xcodegen','generate'],cwd=build,stdout=log,stderr=sp.STDOUT,check=True,timeout=120)
   before=scope(repo,build,source,gen,True)
   sp.run(['xcodebuild','build-for-testing','-quiet','-project','DuoReader.xcodeproj','-scheme','DuoReader','-derivedDataPath','build','-destination','platform=iOS Simulator,id='+u,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES'],cwd=build,stdout=log,stderr=sp.STDOUT,check=True,timeout=900)
  after=scope(repo,build,source,gen,True);b.need(before['plists']==after['plists'],'actual plist drift')
  paths,plan,pins=artifacts(repo,build,e,p);filelists=files(build,m,source,fl)
  report.update(sourceCommit=ref,source=manifest,generatedBefore=before,generatedAfter=after,binaryPins=pins,filelists=filelists)
  prior=[]
  for kind in f.KINDS:
   if lease is None:lease=b.Lease(v,prior)
   b.need(artifacts(repo,build,e,p)[2]==pins and files(build,m,source,fl)==filelists and scope(repo,build,source,gen,True)==after,'actual source/binary drift before case')
   case=run_case(repo,build,out/kind,lease,kind,pre,f,seed,v,h,g,pins,paths,plan);report['cases'].append(case)
   if lease.udid:prior.append(lease.udid)
   lease=None
   b.need(case.get('complete') is True and case.get('testGroupCleaned') is True and b.canon(case.get('cleanup'))==b.canon(b.STRICT),'actual case/strict cleanup incomplete')
   b.need(artifacts(repo,build,e,p)[2]==pins and files(build,m,source,fl)==filelists and scope(repo,build,source,gen,True)==after,'actual source/binary drift after case')
  report['diagnosticCompleted']=True
 except Exception as exc:report['blocker']=type(exc).__name__
 finally:
  if lease is not None:
   try:report['partialCleanup']=lease.cleanup()
   except Exception:report['partialCleanup']={'cleanupConfirmed':False}
 # Only these flat files are intended for existing D09 fail-only sealing.
 raw=b.canon(report);b.need(len(raw)<=32<<20,'diagnostic size cap');h.store(out,out/'checks.json',raw,32<<20)
 h.store(out,out/'run.log',b'D04 synthetic normal stop/relaunch diagnostic; no film, crash consistency or product pass.\n',1024)
 return 2
