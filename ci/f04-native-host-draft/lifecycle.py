"""Dormant exact F04 one-case actual native lifecycle, no CLI or receipt emission."""
import hashlib, json, os,platform,plistlib,subprocess as sp,time,types,sys,signal
from pathlib import Path
import prepare_runner as prep,host as fhost,state as st
PINS={'ci/archive-live-generated-v5-draft/generated.py':'4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802','ci/knowledge-two-files-lifecycle-draft/prepare_build.py':'4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7','ci/archive-live-generated-v5-draft/structural.py':'a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317','ci/archive-live-host-draft/original.py':'3671d6125f601c0ec24692c52eb394c399d7bfe3d9f860626ef273fca291cec6'}
SIM=['xcrun','simctl'];CASE=prep.CASE;BUNDLE=fhost.BUNDLE;RUNNER=fhost.RUNNER

def load(repo,n):
 p=repo/n;raw=p.read_bytes();st.need(p.resolve()==p and st.sha(raw)==PINS[n],'reviewed lifecycle support drift');m=types.ModuleType('f04_'+p.stem);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def command(args,timeout=60):return sp.check_output(args,timeout=timeout,stderr=sp.STDOUT,text=True).strip()
def check_sources(repo,build,manifest,*,generated=False):
 g=load(repo,'ci/archive-live-generated-v5-draft/generated.py');rows=manifest['sourceSHA256'];allowed=set(g.EXPECTED) if generated else set()
 st.need(not set(rows)&set(g.EXPECTED),'unexpected preexisting generated plist')
 for n,d in rows.items():st.need(st.sha(g.regular(build,n,32<<20))==d,'actual prepared source drift '+n)
 for n in ('DuoReader','DuoReaderUITests','Config','Share'):
  root=build/n;st.need(root.resolve()==root and root.is_dir(),'unsafe formal directory');expect={p for p in set(rows)|allowed if p.startswith(n+'/')};dirs={str(x) for p in expect for x in Path(p).parents if str(x).startswith(n+'/')}
  st.need({str(x.relative_to(build)) for x in root.rglob('*') if not x.is_dir() or x.is_symlink()}==expect and {str(x.relative_to(build)) for x in root.rglob('*') if x.is_dir() and not x.is_symlink()}==dirs,'unexpected actual F04 source scope '+n)
 if not generated:return None
 audit=g.load_audit(repo);pbx=g.regular(build,'DuoReader.xcodeproj/project.pbxproj',g.MAX_PBX);g.refs(pbx);plists={}
 for n in g.EXPECTED:
  raw=g.regular(build,n,32768);g.plist_bytes(n,raw,audit);plists[n]=g.blob(raw)
 return dict(plists=plists,pbx=g.blob(pbx))
def artifacts(repo,build):
 p=load(repo,'ci/knowledge-two-files-lifecycle-draft/prepare_build.py');root=build/'build/Build/Products';debug=root/'Debug-iphonesimulator';paths={BUNDLE:debug/'DuoReader.app',RUNNER:debug/'DuoReaderUITests-Runner.app'}
 exe={b:p.bundle_executable(v,b,build) for b,v in paths.items()};plans=list(root.glob('*.xctestrun'));st.need(len(plans)==1 and plans[0].name=='DuoReader_iphonesimulator27.3-arm64.xctestrun' and plans[0].resolve()==plans[0],'actual exact F04 test plan')
 plan=plans[0];obj=plistlib.loads(plan.read_bytes())
 if 'TestConfigurations' in obj:
  config=[c for c in obj['TestConfigurations'] if c.get('IsEnabled',True)];st.need(len(config)==1,'ambiguous F04 test config');targets=config[0]['TestTargets']
 else:targets=[v for k,v in obj.items() if not k.startswith('__') and isinstance(v,dict)]
 st.need(len(targets)==1,'ambiguous F04 test target');t=targets[0]
 def expand(v):
  st.need(type(v) is str,'missing test path');f=Path(v.replace('__TESTROOT__',str(root)).replace('__TESTHOST__',str(paths[RUNNER])));st.need(f.is_absolute() and f.resolve()==f and f.is_relative_to(root),'unsafe test path');return f
 plugin=paths[RUNNER]/'PlugIns/DuoReaderUITests.xctest';st.need(expand(t['TestHostPath']) in (paths[RUNNER],exe[RUNNER]) and expand(t['UITargetAppPath'])==paths[BUNDLE] and expand(t['TestBundlePath'])==plugin,'wrong actual F04 target/plugin')
 for key in ('CommandLineArguments','UITargetAppCommandLineArguments'):st.need(t.get(key) in (None,[]),'unexpected F04 plan launch args')
 plug=p.bundle_executable(plugin,BUNDLE+'.uitests',build)
 for f in (*exe.values(),plug):st.need(command(['xcrun','lipo','-archs',str(f)])=='arm64','actual F04 architecture')
 return paths,plan,{b:st.sha(f.read_bytes()) for b,f in exe.items()},st.sha(plug.read_bytes()),st.sha(plan.read_bytes())
def panel(mapping):
 import re
 parts=re.split(r'(?m)^[ \t]*\((\d+)\) +([^\n:]+):[ \t]*$',mapping);found=[(n,s.strip(),b) for n,s,b in zip(parts[1::3],parts[2::3],parts[3::3]) if re.search(r'(?m)^\s*Screen Type:\s*Integrated\s*$',b)]
 st.need(len(found)==1,'one F04 integrated LCD');n,s,b=found[0];st.need(re.fullmatch(r'LCD(?:-\d+)?',s) and re.search(r'(?m)^\s*Screen ID:\s*'+n+r'\s*$',b) and re.search(r'Pixel Size:\s*\{1206,\s*2622\}',b),'actual F04 LCD');return n

def active_log(path):
 # Read growing recorder readiness log with strict fd and size cap.
 import stat
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  a=os.fstat(f.fileno());st.need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_size<=1<<20,'unsafe F04 active recorder log')
  raw=f.read((1<<20)+1);st.need(len(raw)<=1<<20,'active F04 recorder log bound');return raw

def invocation(log,udid):
 import re,shlex
 commands=[]
 for line in log.decode().splitlines():
  line=line.strip()
  if re.search(r'(?:^|/)xcodebuild test-without-building(?: |$)',line):
   a=shlex.split(line)
   if Path(a[0]).name=='xcodebuild' and a[1:2]==['test-without-building']:commands.append(a)
 st.need(len(commands)==1,'actual F04 invocation missing');a=commands[0]
 st.need([x for x in a if x.startswith('-only-testing:')]==['-only-testing:'+CASE],'actual F04 invocation case')
 for k,v in (('-destination','platform=iOS Simulator,id='+udid),('-parallel-testing-enabled','NO')):st.need(a.count(k)==1 and a[a.index(k)+1]==v,'actual F04 invocation device')
 for k,v in (('-xctestrun','DuoReader_iphonesimulator27.3-arm64.xctestrun'),('-resultBundlePath','Phone.xcresult')):st.need(a.count(k)==1 and Path(a[a.index(k)+1]).name==v,'actual F04 invocation path')
 cases=re.findall(r"(?m)^\s*Test Case '([^']+)' (started|passed|failed|skipped)[^\n]*$",log.decode())
 expected='-[DuoReaderUITests.DecisionFailClosedTests testUnreadableDecisionHidesManualGroup]';st.need(cases==[(expected,'started'),(expected,'passed')],'actual F04 test start/pass absent')

def stop(proc,interrupt=False):
 if proc.poll() is None:
  try:os.killpg(proc.pid,signal.SIGINT if interrupt else signal.SIGTERM)
  except ProcessLookupError:pass
  try:proc.wait(timeout=40 if interrupt else 15)
  except sp.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=15)
 return proc.returncode

def original_adapter(repo,h):
 old=sys.modules.get('host');sys.modules['host']=h
 try:o=load(repo,'ci/archive-live-host-draft/original.py')
 finally:
  if old is None:sys.modules.pop('host',None)
  else:sys.modules['host']=old
 o.STEM='01-f04';previous=o.decoder_source
 def source(r):
  b=previous(r);st.need(b.count(b'"01-archive"')==1,'exact decoder stem drift');return b.replace(b'"01-archive"',b'"01-f04"')
 o.decoder_source=source;return o

def diagnostic(repo,build,out):
 repo,build,out=map(lambda x:Path(x).resolve(),(repo,build,out));st.need(platform.system()=='Darwin' and platform.machine()=='arm64','Apple Silicon Mac required')
 st.need(not out.exists() and all(not out.is_relative_to(p) and not p.is_relative_to(out) for p in (repo,build)),'fresh private disjoint output')
 st.need(command(['xcodebuild','-version'])=='Xcode 27.3\nBuild version 27C47' and command(['xcrun','--sdk','iphonesimulator','--show-sdk-version'])=='27.3','actual toolchain drift')
 h=fhost.module(repo,'ci/archive-live-host-draft/host.py');lease=h.DeviceLease();import uuid;lease.name='DuoF04-'+str(uuid.uuid4());out.mkdir(mode=0o700);test=record=None;events=[];success=False
 def event(kind,**kw):events.append(dict(event=kind,epoch=time.time(),**kw))
 def save(name,value):h.store(out,out/name,st.canonical(value),2<<20)
 try:
  manifest=prep.prepare(repo,build);save('source-manifest.json',manifest);u=lease.create();event('created',udid=u,name=lease.name)
  check_sources(repo,build,manifest);cmds=prep.module(repo).command_plan(build,u,CASE,out/'Phone.xcresult')
  with (out/'build.log').open('xb') as log:
   sp.run(cmds[0],cwd=build,stdout=log,stderr=sp.STDOUT,check=True,timeout=120)
   before=check_sources(repo,build,manifest,generated=True);save('generated-before.json',before)
   sp.run(cmds[1],cwd=build,stdout=log,stderr=sp.STDOUT,check=True,timeout=720)
   after=check_sources(repo,build,manifest,generated=True);st.need(before['plists']==after['plists'],'F04 generated plist changed');save('generated-after.json',after)
  paths,plan,binaries,plugin,plan_sha=artifacts(repo,build);save('binary-pins.json',dict(apps=binaries,pluginSHA256=plugin,planSHA256=plan_sha))
  st.need(h.own_row(h.inventory(),lease.name,u)['state']=='Shutdown','new F04 device not shut down');command([*SIM,'boot',u],90);command([*SIM,'bootstatus',u,'-b'],240)
  row=h.own_row(h.inventory(),lease.name,u);st.need(row['state']=='Booted' and row.get('isAvailable') is True,'actual F04 boot failed')
  listing=command([*SIM,'listapps',u]);st.need(all(b not in listing for b in binaries),'preexisting F04 apps');command([*SIM,'install',u,str(paths[BUNDLE])],120)
  native=fhost.native_class(repo,h)(lease,time.time(),binaries,plugin);native.preflight();mapping=command([*SIM,'io',u,'enumerate']);display=panel(mapping);h.store(out,out/'displays.txt',mapping.encode(),64<<10);phone=dict(udid=u,name=lease.name,case=CASE,model='iPhone18,3',ios='27.3',display=display,pixels=[1206,2622]);save('phone.json',phone)
  movie=out/'01-f04.mp4'
  with (out/'record.log').open('xb') as log:record=sp.Popen([*SIM,'io',u,'recordVideo','--display='+display,'--codec=hevc',str(movie)],stdout=log,stderr=sp.STDOUT,start_new_session=True,env=dict(os.environ,NSUnbufferedIO='YES'))
  event('record-request',pid=record.pid,display=display,codec='hevc');end=time.monotonic()+35
  while b'Recording started' not in active_log(out/'record.log'):st.need(record.poll() is None and time.monotonic()<end and (out/'record.log').stat().st_size<=1<<20,'actual recorder readiness');time.sleep(.1)
  event('record-ready');time.sleep(.8);st.need(artifacts(repo,build)[2:]==(binaries,plugin,plan_sha),'actual binary/plan drift')
  with (out/'xctest.log').open('xb') as log:test=sp.Popen(cmds[2],cwd=build,stdout=log,stderr=sp.STDOUT,start_new_session=True)
  event('test-start',pid=test.pid,case=CASE);host=fhost.Host(h,native,out,test,record,time.monotonic()+1800);result=host.run();st.need(result['stages']==7 and test.wait(timeout=150)==0 and record.poll() is None,'actual F04 test failed');event('test-exit',status=0)
  time.sleep(.8);st.need(panel(command([*SIM,'io',u,'enumerate']))==display and record.poll() is None,'actual F04 display/record drift');st.need(stop(record,True)==0,'actual original stop failure');record=None
  original=original_adapter(repo,h);recorded=original.identity(out);event('record-stop',original=recorded)
  summary=json.loads(command(['xcrun','xcresulttool','get','test-results','summary','--path',str(out/'Phone.xcresult')],60));save('native-summary.json',summary)
  actual=sp.check_output(['xcrun','xcresulttool','get','test-results','tests','--path',str(out/'Phone.xcresult')],timeout=60);h.store(out,out/'native-tests.json',actual,2<<20)
  structural=load(repo,'ci/archive-live-generated-v5-draft/structural.py');structural.CASE=CASE;structural.actual_tests(actual,summary,phone);invocation(h.read(out,out/'xctest.log',32<<20),u)
  identity=dict(case=CASE,udid=u,name=lease.name,since=native.since,binaries=binaries,pluginSHA256=plugin);replayed=fhost.replay(h,out,identity);st.need(replayed['stages']==7,'actual F04 state replay failed')
  start=next(e['epoch'] for e in events if e['event']=='test-start');finish=next(e['epoch'] for e in events if e['event']=='test-exit');st.need(all(start-2<=t<=cap<=ack<=finish+2 for t,cap,ack in replayed['checkpointEpochs'].values()),'actual F04 checkpoint window')
  original.decode_original(repo,out);samples=original.verify_samples(repo,out,recorded_identity=recorded);pts=original.rows(h.read(out,out/'pts.txt',64<<20));rec_start=next(e['epoch'] for e in events if e['event']=='record-request');rec_stop=next(e['epoch'] for e in events if e['event']=='record-stop');st.need(pts[-1]-pts[0]>=finish-start-2 and pts[-1]-pts[0]<=rec_stop-rec_start+5,'actual F04 original duration/test window mismatch');save('sample-check.json',samples);event('state-and-original-replay',scope='structural-only',checkpoints=7);success=True
 finally:
  try:
   try:
    if test is not None and test.poll() is None:stop(test)
   finally:
    if record is not None and record.poll() is None:stop(record,True)
  finally:
   try:clean=lease.cleanup()
   except BaseException as e:save('cleanup.json',dict(cleanupConfirmed=False,name=lease.name,udid=lease.udid,error=type(e).__name__));raise
   else:save('cleanup.json',dict(clean,name=lease.name))
   finally:save('lifecycle.json',dict(case=CASE,events=events,diagnosticCompleted=success,acceptance='not-evaluated',name=lease.name,udid=lease.udid))
