"""Dormant dual-build real Files migration structural diagnostic; no outer."""
import os,platform,plistlib,re,shlex,signal,subprocess as sp,sys,time
from pathlib import Path
import build as b,bridge as h
SCHEMA='F02-F03-FILES-MIGRATION-NATIVE-STATE-1'
SCOPE='actual-ordinary-phone-files-migration-structural-state-only-no-optical'
XCODEGEN_SHA='4d9e34b62172d645eed6457cac13fc222569974098ef4ee9c3368bedf0196806'
def exact_tests(tree,summary,case,udid,name,start,finish):
 leaves=[]
 def walk(node,inside=False,depth=0):
  h.need(type(node) is dict and depth<12,'bad XCTest tree');inside=inside or (node.get('nodeType')=='UI test bundle' and node.get('name')=='DuoReaderUITests')
  if node.get('nodeType')=='Test Case':leaves.append((inside,node.get('nodeIdentifier'),node.get('result')))
  children=node.get('children',[]);h.need(type(children) is list and len(children)<100,'bad XCTest children')
  for x in children:walk(x,inside,depth+1)
 roots=tree.get('testNodes');h.need(type(roots) is list and 0<len(roots)<10,'bad XCTest root')
 for n in roots:walk(n)
 want=case.split('/',1)[1];h.need(len(leaves)==1 and leaves[0][0] and leaves[0][1] in (want,want+'()') and leaves[0][2]=='Passed','exact actual case')
 counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
 h.need(summary.get('result')=='Passed' and all(type(summary.get(k)) is int and summary[k]==n for k,n in dict(counts,totalTestCount=1).items()),'actual XCTest outcome')
 cfg=summary.get('devicesAndConfigurations');h.need(type(cfg) is list and len(cfg)==1 and all(type(cfg[0].get(k)) is int and cfg[0][k]==n for k,n in counts.items()),'actual device summary')
 d=cfg[0]['device'];h.need(h.uid(d['deviceId'])==udid and d.get('deviceName')==name and d.get('architecture')=='arm64' and d.get('osBuildNumber')=='24C64' and d.get('osVersion')=='27.3' and d.get('platform')=='iOS Simulator' and d.get('modelName') in ('iPhone','iPhone 17'),'actual test device')
 h.need(start-2<=h.num(summary['startTime'])<=h.num(summary['finishTime'])<=finish+2,'actual test chronology')
def invocation(raw,case,udid):
 text=raw.decode('utf8','strict');commands=[]
 for line in text.splitlines():
  if re.search(r'(?:^|/)xcodebuild test-without-building(?: |$)',line.strip()):
   a=shlex.split(line.strip())
   if Path(a[0]).name=='xcodebuild' and a[1:2]==['test-without-building']:commands.append(a)
 h.need(len(commands)==1,'actual test invocation missing');a=commands[0]
 h.need([x for x in a if x.startswith('-only-testing:')]==['-only-testing:'+case],'actual exact selector')
 for k,v in (('-destination','platform=iOS Simulator,id='+udid),('-parallel-testing-enabled','NO')):h.need(a.count(k)==1 and a[a.index(k)+1]==v,'actual invocation device')
 for k,v in (('-xctestrun','DuoReader_iphonesimulator27.3-arm64.xctestrun'),('-resultBundlePath','Phone.xcresult')):h.need(a.count(k)==1 and Path(a[a.index(k)+1]).name==v,'actual invocation path')
 klass,method=case.split('/')[1:];expected='-[DuoReaderUITests.'+klass+' '+method+']'
 actual=re.findall(r"(?m)^\s*Test Case '([^']+)' (started|passed|failed|skipped)[^\n]*$",text);h.need(actual==[(expected,'started'),(expected,'passed')],'actual exact start/pass')
def launch_markers(raw,phase):
 lines=re.findall(r'(?m)^\s*F23M '+phase+r' normal-launch-(\d+) ([0-9.]+)\s*$',raw.decode('utf8','strict'))
 want=['1'] if phase=='legacy' else ['1','2'];h.need([x[0] for x in lines]==want,'actual normal launch marker inventory')
 return [h.num(float(x[1])) for x in lines]
def group_absent(pid):
 try:os.killpg(pid,0)
 except ProcessLookupError:return True
 return False
def stop_group(proc):
 if proc is None:return True
 for sig in (signal.SIGTERM,signal.SIGKILL):
  if group_absent(proc.pid):break
  try:os.killpg(proc.pid,sig)
  except ProcessLookupError:break
  deadline=time.monotonic()+15
  while time.monotonic()<deadline:
   proc.poll()
   if group_absent(proc.pid):break
   time.sleep(.1)
 proc.wait(timeout=2);return group_absent(proc.pid)
def stream(raw):
 h.need(type(raw) is bytes and len(raw)<=1<<20,'bounded tool stream')
 tail=raw[-(16<<10):];return dict(bytes=len(raw),sha256=h.sha(raw),tail=h.blob(tail))
def execute_build(repo,root,out,mods,lease,manifest,buildlog):
 pre,contract,scope,v,metal,fl,audit,collector,host=mods
 def command(label,args,timeout=60,cwd=None,allow=False):
  prior=Path.cwd()
  try:
   if cwd is not None:os.chdir(cwd)
   p=collector.bounded_run(args,timeout=timeout,check=False,capture_output=True,text=True)
  finally:os.chdir(prior)
  buildlog.append(dict(label=label,argv=args,cwd=str(cwd) if cwd else None,rc=p.returncode,stdout=stream(p.stdout),stderr=stream(p.stderr)))
  if not allow:h.need(p.returncode==0,'actual build/tool command failed')
  return p
 def output(label,args,timeout=60,cwd=None):return command(label,args,timeout,cwd).stdout.decode('utf8','strict').strip()
 h.need(os.environ.get('DEVELOPER_DIR')==v.DEVELOPER and output('xcode',['xcodebuild','-version'])==v.XCODE,'exact selected Xcode27.3')
 developer=output('developer',[sys.executable,'-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER])
 sdk=output('sdk',['xcrun','--sdk','iphonesimulator','--show-sdk-path'])
 h.need(v.developer_valid(developer) and sdk==developer+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk' and output('sdk-version',['xcrun','--sdk','iphonesimulator','--show-sdk-version'])=='27.3','exact iOS SDK')
 h.need(v.swift_valid(output('swift-version',['xcrun','--sdk','iphonesimulator','swiftc','--version'])),'actual Apple arm64 Swift')
 runtimes=h.obj(output('runtimes',[*h.SIM,'list','runtimes','-j']))['runtimes'];hits=[r for r in runtimes if r.get('identifier')==h.RT];h.need(len(hits)==1 and hits[0].get('isAvailable') is True and hits[0].get('version')=='27.3' and hits[0].get('buildversion')=='24C64','exact available runtime; no download')
 # One exact missing-component install only; no generic retry.
 def status(p):return metal.metal_status(p.returncode,p.stdout.decode('utf8','strict'),p.stderr.decode('utf8','strict'))
 state=status(command('metal-probe',metal.PROBE,45,allow=True))
 if state=='missing':
  command('metal-install',metal.INSTALL,540);h.need(status(command('metal-post-install',metal.PROBE,45,allow=True))=='ready','actual Metal postprobe')
 else:h.need(state=='ready','unknown Metal state')
 probe=out/'probe.metal';probe.write_text('#include <metal_stdlib>\nusing namespace metal;\nkernel void probe(device uint *v [[buffer(0)]]) { v[0]=1u; }\n')
 command('metal-compile',['xcrun','--sdk','iphonesimulator','metal','-c','-target','air64-apple-ios27.3-simulator',str(probe),'-o',str(out/'probe.air')],60)
 command('metal-link',['xcrun','--sdk','iphonesimulator','metallib',str(out/'probe.air'),'-o',str(out/'probe.metallib')],60);scope.regular(out/'probe.metallib')
 zipfile=out/'xcodegen.zip';dist=out/'xcodegen-dist'
 command('generator-fetch',['/usr/bin/curl','--fail','--silent','--location','--proto','=https','--proto-redir','=https','--max-time','90','--max-filesize','60000000','https://github.com/yonaskolb/XcodeGen/releases/download/2.46.0/xcodegen.zip','-o',str(zipfile)],95)
 h.need(b.sha(scope.regular(zipfile,60000000))==XCODEGEN_SHA,'exact generator archive')
 command('generator-unzip',['/usr/bin/ditto','-x','-k',str(zipfile),str(dist)],60);gen=dist/'xcodegen/bin/xcodegen';h.need(gen.is_file() and re.fullmatch(r'(?:Version: )?2\.46\.0',output('generator-version',[str(gen),'--version'])),'exact XcodeGen')
 builds={};donors={}
 for phase in b.CASES:
  folder=root/phase;scope.source_guard(folder,manifest[phase]);command('generate-'+phase,[str(gen),'generate','--spec','project.yml'],90,folder)
  scope.source_guard(folder,manifest[phase],True);before=scope.generated(folder,audit)
  command('build-'+phase,b.build_args(folder,lease.udid),1200,folder)
  scope.source_guard(folder,manifest[phase],True);h.need(scope.generated(folder,audit)==before,'generated source drift')
  derived=folder/'build';lists=scope.filelists(folder,derived,manifest[phase],fl);art=scope.artifacts(derived)
  for k,x in art['binaries'].items():h.need(output('arch-'+phase+'-'+k,['xcrun','lipo','-archs',str(derived/x['executable'])])=='arm64','actual app binary arch')
  builds[phase]=dict(root=str(folder),derived=str(derived),generated=before,filelists=lists,artifacts=art)
 b.donor_guard(root,manifest,scope)
 for key,bundle in zip(('txt','epub'),b.DONORS):
  folder=root/'donors'/key;command('generate-donor-'+key,[str(gen),'generate','--spec','project.yml'],90,folder)
  command('build-donor-'+key,b.build_args(folder,lease.udid,True),600,folder);app,pin=b.donor_artifact(folder,bundle,scope)
  h.need(output('arch-donor-'+key,['xcrun','lipo','-archs',str(app/'OrbitCourier')])=='arm64','actual donor arch')
  donors[bundle]=dict(root=str(folder),app=str(app),**pin)
 b.donor_guard(root,manifest,scope)
 return builds,donors
def verify_build(scope,fl,audit,folder,manifest,evidence):
 scope.source_guard(folder,manifest,True)
 h.need(scope.generated(folder,audit)==evidence['generated'] and scope.filelists(folder,folder/'build',manifest,fl)==evidence['filelists'] and scope.artifacts(folder/'build')==evidence['artifacts'],'actual diagnostic build source/artifact drift')
def pin_map(build,donors):
 bins=build['artifacts']['binaries'];return {b.BUNDLE:bins['app']['binarySHA256'],b.RUNNER:bins['runner']['binarySHA256'],**{k:x['binarySHA256'] for k,x in donors.items()}}
def run_phase(repo,mods,phase,folder,caseout,lease,native,container,exe,processes,baseline,prior_events):
 pre,c,scope,v,metal,fl,audit,collector,host=mods;caseout.mkdir(mode=0o700);proc=None;runner=None;result=dict(phase=phase,case=b.CASES[phase],complete=False)
 try:
  plan=folder/'build'/scope.PLAN;cmd=b.test_command(folder,caseout,phase,lease.udid,scope)
  start=time.time();result['start']=start
  with (caseout/'xctest.log').open('xb') as f:proc=sp.Popen(cmd,cwd=folder,stdout=f,stderr=sp.STDOUT,start_new_session=True)
  runner=h.Host(repo,c,c.specs(repo)[1],native,phase,container,exe,processes,proc,time.monotonic()+1500,baseline,prior_events)
  live=runner.run();h.need(proc.wait(timeout=120)==0,'actual selected XCTest failed');finish=time.time()
  raw=host.safe(caseout/'xctest.log',2<<20,caseout);invocation(raw,b.CASES[phase],lease.udid);launches=launch_markers(raw,phase)
  xc=caseout/'Phone.xcresult'
  def xcresult(kind):
   p=collector.bounded_run(['xcrun','xcresulttool','get','test-results',kind,'--path',str(xc)],timeout=60,check=False,capture_output=True,text=True)
   h.need(p.returncode==0,'actual xcresult query failed');return p.stdout
  tree,summary=xcresult('tests'),xcresult('summary');exact_tests(h.obj(tree),h.obj(summary),b.CASES[phase],lease.udid,lease.name,start,finish)
  result.update(finish=finish,rows=live['rows'],transitions=live['transitions'],launches=launches,xctest=h.blob(raw),tree=h.blob(tree),summary=h.blob(summary),complete=True)
 except Exception as e:
  result['blocker']=type(e).__name__
  if runner is not None:result.update(rows=runner.rows,transitions=runner.transitions)
  try:
   if (caseout/'xctest.log').is_file():result['xctest']=h.blob(host.safe(caseout/'xctest.log',2<<20,caseout))
  except Exception:pass
 finally:
  try:result['testGroupCleaned']=stop_group(proc)
  except Exception:result['testGroupCleaned']=False
 return result
def snapshot_row(native,container,exe,stage):
 before=h.process(native,exe);h.need(h.process_ids(before,native.root,exe)==[],'closed app process absent')
 state=native.state(container,exe,True);time.sleep(.2);h.need(native.state(container,exe,True)==state,'stable closed database')
 after=h.process(native,exe);h.need(h.process_ids(after,native.root,exe)==[],'closed app remains absent')
 meta=native.host.safe(container/'.com.apple.mobile_container_manager.metadata.plist',1<<20,container)
 return dict(stage=stage,device=native.lease.udid,appContainer=str(container),appExecutable=str(exe),appBinarySHA256=native.binaries[b.BUNDLE],appDataMetadata=h.blob(meta),observedAt=time.time(),processBefore=before,processAfter=after,state=h.encode_state(state))
def install(lease,path):
 start=time.time();lease.cmd('install',lease.udid,str(path),timeout=120)
 return dict(argv=[*h.SIM,'install',lease.udid,str(path)],rc=0,start=start,end=time.time())
def diagnostic(repo,root,out,run,commit):
 repo,root,out=map(lambda x:Path(x).resolve(),(repo,root,out));h.need(platform.system()=='Darwin' and platform.machine()=='arm64','native Apple Silicon only')
 h.need(not root.exists() and not out.exists() and all(not x.is_relative_to(y) for x in (repo,root,out) for y in (repo,root,out) if x!=y),'fresh disjoint locations')
 h.need(re.fullmatch(r'[1-9][0-9]{0,19}',run) and re.fullmatch(r'[a-f0-9]{40}',commit) and os.environ.get('GITHUB_RUN_ID')==run and os.environ.get('GITHUB_SHA')==commit and b.git(repo,'rev-parse','HEAD').decode().strip()==commit,'actual event identity')
 mods=b.modules(repo);pre,c,scope,v,metal,fl,audit,collector,host=mods
 os.umask(0o077);out.mkdir(mode=0o700);lease=h.Lease(collector)
 report=dict(schema=SCHEMA,run=run,commit=commit,scope=SCOPE,productEvidence=False,recordingAttempted=False,visual='not-evaluated',diagnosticCompleted=False,buildLog=[],phases=[])
 try:
  manifest=b.prepare(repo,root,mods);u=lease.create()
  builds,donors=execute_build(repo,root,out,mods,lease,manifest,report['buildLog']);report.update(source=manifest,builds=builds,donors=donors)
  lease.boot();apps=lease.cmd('listapps',u);h.need(all(n not in apps for n in (b.BUNDLE,b.RUNNER,*b.DONORS)),'fresh dedicated device apps')
  report.update(device=u,name=lease.name,preflight=dict(before=h.blob(lease.before),created=h.blob(lease.created),booted=h.blob(lease.booted),appsBefore=h.blob(apps.encode()),model='iPhone18,3',runtime='27.3'))
  report['donorInstalls']={bundle:install(lease,Path(donors[bundle]['app'])) for bundle in b.DONORS}
  old=builds['legacy'];new=builds['candidate'];oldapp=Path(old['derived'])/scope.APP;newapp=Path(new['derived'])/scope.APP
  report['legacyInstall']=install(lease,oldapp);since=time.time();native=h.Native(lease,host,pin_map(old,donors),old['artifacts']['binaries']['xctest']['binarySHA256'],since)
  container=native.app(b.BUNDLE,'data');exe=native.app(b.BUNDLE,'app');processes={str(exe):b.BUNDLE}
  for bundle in b.DONORS:processes[str(native.app(bundle,'app'))]=bundle;native.app(bundle,'data')
  # Fresh product app never launched and no old catalog/cache/owned keys.
  h.need(h.process_ids(h.process(native,exe),native.root,exe)==[],'fresh legacy app already running')
  col=container/'Library/Application Support/Collection';pref=container/'Library/Preferences'/(b.BUNDLE+'.plist')
  h.need(not col.exists() and (not pref.exists() or not any(k.startswith('owned.') for k in plistlib.loads(host.safe(pref,4<<20,container)))),'fresh no product source/cache/owned keys')
  report.update(start=since,deviceRoot=str(native.root),container=str(container),legacyExecutable=str(exe),callbackProcesses=processes)
  verify_build(scope,fl,audit,root/'legacy',manifest['legacy'],old)
  legacy=run_phase(repo,mods,'legacy',root/'legacy',out/'legacy',lease,native,container,exe,processes,None,None);report['phases'].append(legacy)
  h.need(legacy['complete'] and legacy['testGroupCleaned'],'actual legacy phase incomplete')
  verify_build(scope,fl,audit,root/'legacy',manifest['legacy'],old)
  baseline=h.decode_state(legacy['rows'][-1]['state']);check=snapshot_row(native,container,exe,'legacy-post-test-closed')
  h.need(h.decode_state(check['state'])==baseline,'legacy state changed after actual test');report['legacyPostTest']=check
  timing=install(lease,newapp);report['candidateInstall']=timing
  native2=h.Native(lease,host,pin_map(new,donors),new['artifacts']['binaries']['xctest']['binarySHA256'],since)
  candidate_exe=native2.app(b.BUNDLE,'app');h.need(native2.app(b.BUNDLE,'data')==container,'same app data UUID across actual install')
  installed=snapshot_row(native2,container,candidate_exe,'installed-before-launch');installed_state=h.decode_state(installed['state'])
  h.closed_check(repo,c,c.specs(repo)[1],installed_state,baseline,False,True)
  report.update(candidateExecutable=str(candidate_exe),installed=installed)
  previous=h.events(h.unblob(legacy['rows'][-1]['callbacks']),processes,since)
  verify_build(scope,fl,audit,root/'candidate',manifest['candidate'],new)
  candidate=run_phase(repo,mods,'candidate',root/'candidate',out/'candidate',lease,native2,container,candidate_exe,processes,baseline,previous);report['phases'].append(candidate)
  h.need(candidate['complete'] and candidate['testGroupCleaned'],'actual candidate phase incomplete')
  verify_build(scope,fl,audit,root/'candidate',manifest['candidate'],new)
  report['finish']=time.time();report['diagnosticCompleted']=True
 except Exception as exc:report.update(blocker=type(exc).__name__,diagnosticCompleted=False)
 finally:
  try:report['cleanup']=lease.cleanup();report['finalInventory']=h.blob(lease.final) if lease.final is not None else None
  except Exception as exc:report['cleanup']=dict(cleanupConfirmed=False,error=type(exc).__name__)
  if report['cleanup']!=h.STRICT:report['diagnosticCompleted']=False
 if report['diagnosticCompleted']:
  try:
   import replay
   replay.replay(repo,report)
  except Exception as exc:report.update(diagnosticCompleted=False,blocker=type(exc).__name__)
 raw=b.canon(report);h.need(len(raw)<=8<<20,'bounded private structural report')
 with (out/'checks.json').open('xb') as f:f.write(raw)
 return 2 # state-only diagnostic, never silently promote optical/full product acceptance
