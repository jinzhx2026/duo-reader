"""Dormant actual K2 state-only native diagnostic; no activation."""
import os,platform,plistlib,re,subprocess as sp,time
from pathlib import Path
import support as s,build_exec,host
SCHEMA='K2-MOUNTED-NOTE-SOURCE-STATE-1';SCOPE='actual-files-mounted-note-background-invalidation-structural-state-only'
PREFIX='DuoK2Note-'
def command(folder,out,uid,scope,h):
 return ['xcodebuild','test-without-building','-xctestrun',str(folder/'build'/scope.PLAN),'-destination','platform=iOS Simulator,id='+uid,'-parallel-testing-enabled','NO','-resultBundlePath',str(out/'Phone.xcresult'),'-only-testing:'+s.CASE]
def build_guard(root,m,mods,app,donor):
 _,_,b,h,life,r,scope,v,metal,fl,audit,collector,hs=mods;folder=root/'app';derived=folder/'build'
 scope.source_guard(folder,m['app'],True)
 s.need(scope.generated(folder,audit)==app['generated'] and scope.filelists(folder,derived,m['app'],fl)==app['filelists'] and scope.artifacts(derived)==app['artifacts'],'actual app build source/artifact drift')
 s.donor_guard(root,m,scope);path,pin=b.donor_artifact(root/'donor',s.DONOR,scope)
 s.need(str(path)==donor['app'] and all(donor[k]==v for k,v in pin.items()),'actual donor artifact drift')
def diagnostic(repo,root,out,run,commit):
 repo,root,out=map(lambda x:Path(x).resolve(),(repo,root,out));s.need(platform.system()=='Darwin' and platform.machine()=='arm64','actual Apple Silicon only')
 s.need(not root.exists() and not out.exists() and all(not a.is_relative_to(b) for a in (repo,root,out) for b in (repo,root,out) if a!=b),'fresh disjoint locations')
 s.need(re.fullmatch('[1-9][0-9]{0,19}',run) and re.fullmatch('[a-f0-9]{40}',commit) and os.environ.get('GITHUB_RUN_ID')==run and os.environ.get('GITHUB_SHA')==commit and s.git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact actual run/commit')
 mods=s.modules(repo);pre,c,b,h,life,r,scope,v,metal,fl,audit,collector,hs=mods;os.umask(0o077);out.mkdir(mode=0o700)
 lease=h.Lease(collector);lease.name=PREFIX+lease.name.removeprefix(h.PREFIX);proc=None;bridge=None
 report=dict(schema=SCHEMA,scope=SCOPE,run=run,commit=commit,productEvidence=False,recordingAttempted=False,visual='not-evaluated',diagnosticCompleted=False,buildLog=[])
 try:
  m=s.stage(repo,root,mods);u=lease.create();app,donor=build_exec.execute_build(repo,root,out,mods,lease,m,report['buildLog']);report.update(source=m,app=app,donor=donor)
  lease.boot();apps=lease.cmd('listapps',u);s.need(all(x not in apps for x in (s.BUNDLE,s.RUNNER,s.DONOR)),'fresh dedicated device')
  report.update(device=u,name=lease.name,preflight=dict(before=h.blob(lease.before),created=h.blob(lease.created),booted=h.blob(lease.booted),appsBefore=h.blob(apps.encode()),model='iPhone18,3',runtime='27.3'))
  report['donorInstall']=life.install(lease,Path(donor['app']));report['appInstall']=life.install(lease,Path(app['derived'])/scope.APP)
  since=time.time();bins=app['artifacts']['binaries'];native=h.Native(lease,hs,{s.BUNDLE:bins['app']['binarySHA256'],s.RUNNER:bins['runner']['binarySHA256'],s.DONOR:donor['binarySHA256']},bins['xctest']['binarySHA256'],since)
  container=native.app(s.BUNDLE,'data');exe=native.app(s.BUNDLE,'app');donorexe=native.app(s.DONOR,'app');native.app(s.DONOR,'data');paths={str(exe):s.BUNDLE,str(donorexe):s.DONOR}
  s.need(h.process_ids(h.process(native,exe),native.root,exe)==[],'actual fresh app absent')
  col=container/'Library/Application Support/Collection';pref=container/'Library/Preferences'/(s.BUNDLE+'.plist')
  s.need(not col.exists() and (not pref.exists() or not any(k.startswith('owned.') for k in plistlib.loads(hs.safe(pref,4<<20,container)))),'no preexisting collection/reading keys')
  report.update(since=since,deviceRoot=str(native.root),container=str(container),executable=str(exe),callbackProcesses=paths)
  build_guard(root,m,mods,app,donor);start=time.time();report['start']=start
  caseout=out/'case';caseout.mkdir(mode=0o700);cmd=command(root/'app',caseout,u,scope,h)
  with (caseout/'xctest.log').open('xb') as f:proc=sp.Popen(cmd,cwd=root/'app',stdout=f,stderr=sp.STDOUT,start_new_session=True)
  bridge=host.Host(mods,native,container,exe,paths,proc,time.monotonic()+1800);report['rows']=bridge.run()
  s.need(proc.wait(timeout=120)==0,'actual selected XCTest failed');finish=time.time();report['finish']=finish
  raw=hs.safe(caseout/'xctest.log',2<<20,caseout);life.invocation(raw,s.CASE,u)
  def xc(kind):
   result=collector.bounded_run(['xcrun','xcresulttool','get','test-results',kind,'--path',str(caseout/'Phone.xcresult')],timeout=60,check=False,capture_output=True,text=True)
   s.need(result.returncode==0,'actual XCTest result query');return result.stdout
  tree,summary=xc('tests'),xc('summary');life.exact_tests(h.obj(tree),h.obj(summary),s.CASE,u,lease.name,start,finish)
  report.update(xctest=h.blob(raw),tree=h.blob(tree),summary=h.blob(summary))
  build_guard(root,m,mods,app,donor);report['diagnosticCompleted']=True
 except Exception as exc:
  report.update(diagnosticCompleted=False,blocker=type(exc).__name__)
  if bridge is not None:report['rows']=bridge.rows
  try:
   if (out/'case/xctest.log').is_file():report['xctest']=h.blob(hs.safe(out/'case/xctest.log',2<<20,out))
  except Exception:pass
 finally:
  try:report['testGroupCleaned']=life.stop_group(proc)
  except Exception:report['testGroupCleaned']=False
  try:
   # No emergency writes to app data. Even if a fault was mid-stage, deleting
   # only this strictly owned dedicated lease disposes the synthetic leaf.
   report['cleanup']=lease.cleanup();report['finalInventory']=h.blob(lease.final) if lease.final is not None else None
  except Exception as exc:report['cleanup']=dict(cleanupConfirmed=False,error=type(exc).__name__)
  if report['cleanup']!=h.STRICT or report['testGroupCleaned'] is not True:report['diagnosticCompleted']=False
 if report['diagnosticCompleted']:
  try:
   import replay
   replay.replay(repo,report)
  except Exception as exc:report.update(diagnosticCompleted=False,blocker=type(exc).__name__)
 raw=b.canon(report);s.need(len(raw)<=8<<20,'bounded private report')
 with (out/'checks.json').open('xb') as f:f.write(raw)
 return 2 # diagnostic only; no visual/full product pass
