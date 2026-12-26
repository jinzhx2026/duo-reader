"""Dormant exact D04 collapse actual ordinary phone selected last-A archive/floor clamp, precompiled strict original."""
import hashlib,itertools,json,os,platform,plistlib,re,signal,stat,subprocess as sp,sys,time,types,uuid
from pathlib import Path
DIR='ci/d04-collapse-ui-draft'
UI_FREEZE='3afb9076f35c41c8cd5e8ad31aeba8f75907662d';UI_TREE='deaad3e528f01177ebca67dc6fc112299c62b7d2'
UI_PINS={'D04LastACollapseTests.swift': 'adec28ec2c6f4ec04236fa0c954b9a92bad42a6f1a42ee6e4a262516c9d3d2d3', 'LastAFixture.swift.in': 'eb78524932ddc0b25b8e9c7cf7a97a74bd6cbfb564a773f3506db7008628a0c3', 'README.md': 'c21d1537497b55c75e570ef9b4df6969b79d7e3012913ebaef38eca851699738', 'host.py': '5fec4d1d47387c0645d1d361ce888ce23bd5d5235271ddbb3fd9d7642836cd72', 'prepare.py': 'fc7cd0da0e3557eceea7000289f45cc6ccf2fc5e7e4a8cb480c1b736e54734bb', 'state.py': '5369893af5571a8955272c88437994f76513524653b81d80750b8ebe2ad7ab82', 'test_candidate.py': '4298000e4c135cb75e42807d22d81d60b433bdd19d35113f15332e231c504c20'}
PINS={'ci/strict-swift-filelist-draft/filelist.py':'920f692a9d6b8c88571a9d1909f3219263b518ef4b5a35d4d0ab877cbe5d1d3d','ci/archive-live-generated-v5-draft/generated.py':'4c6b441c9e6ae9444b94043d4cd6782825cf4484e2e7700064f1eea394371802','ci/archive-live-generated-v5-draft/structural.py':'a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317','ci/archive-live-host-draft/original.py':'3671d6125f601c0ec24692c52eb394c399d7bfe3d9f860626ef273fca291cec6','ci/knowledge-two-files-lifecycle-draft/prepare_build.py':'4fd950ac11edfdaeec5d022b48f832f69402dd0d8a1570068b2985df3980bac7'}
CASE='DuoReaderUITests/D04LastACollapseTests/testPhoneSelectedLastAArchiveClampsToUnfilteredGround';STEM='01-d04-collapse';BUNDLE='com.jin.duoreader';RUNNER=BUNDLE+'.uitests.xctrunner';SIM=['xcrun','simctl'];TOOLCHAIN=['Xcode 27.3','Build version 27C47','27.3']
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120)
def load(repo,n,pin):
 p=repo/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and sha(raw)==pin,'exact D04 collapse support drift '+n)
 m=types.ModuleType('d04-collapse_'+p.stem);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def ui(repo):
 need(git(repo,'rev-parse',UI_FREEZE+'^{tree}').decode().strip()==UI_TREE,'exact D04 collapse UI freeze');git(repo,'merge-base','--is-ancestor',UI_FREEZE,'HEAD')
 old={n:sys.modules.get(n) for n in ('state','host','prepare')};mods={}
 try:
  for n,pin in UI_PINS.items():
   p=DIR+'/'+n;need(sha(git(repo,'show','HEAD:'+p))==pin and sha((repo/p).read_bytes())==pin,'exact tracked D04 collapse UI source')
  for n in ('state','host','prepare'):
   mods[n]=load(repo,DIR+'/'+n+'.py',UI_PINS[n+'.py']);sys.modules[n]=mods[n]
 finally:
  for n,v in old.items():
   if v is None:sys.modules.pop(n,None)
   else:sys.modules[n]=v
 return mods
def support(repo,n):return load(repo,n,PINS[n])
def command(args,timeout=60):return sp.check_output(args,timeout=timeout,stderr=sp.STDOUT,text=True).strip()
def tools():need(platform.system()=='Darwin' and platform.machine()=='arm64' and command(['xcodebuild','-version'])=='\n'.join(TOOLCHAIN[:2]) and command(['xcrun','--sdk','iphonesimulator','--show-sdk-version'])==TOOLCHAIN[2],'exact native toolchain')
def source_scope(repo,build,manifest,generated=False):
 g=support(repo,'ci/archive-live-generated-v5-draft/generated.py');rows=manifest['sourceSHA256'];allowed=set(g.EXPECTED) if generated else set()
 need(manifest['case']==CASE and len(rows)==132 and not set(rows)&set(g.EXPECTED),'exact D04 collapse source inventory')
 for n,d in rows.items():need(sha(g.regular(build,n,32<<20))==d,'prepared D04 collapse source drift '+n)
 for n in ('DuoReader','DuoReaderUITests','Config','Share'):
  root=build/n;need(root.resolve()==root and root.is_dir(),'unsafe formal directory')
  expect={p for p in set(rows)|allowed if p.startswith(n+'/')};dirs={str(x) for p in expect for x in Path(p).parents if str(x).startswith(n+'/')}
  need({str(x.relative_to(build)) for x in root.rglob('*') if not x.is_dir() or x.is_symlink()}==expect and {str(x.relative_to(build)) for x in root.rglob('*') if x.is_dir() and not x.is_symlink()}==dirs,'unexpected D04 collapse formal source scope '+n)
 if not generated:return None
 audit=g.load_audit(repo);need(sha(g.regular(build,'project.yml',1<<20))==g.SPEC,'exact project spec')
 pbx=g.regular(build,'DuoReader.xcodeproj/project.pbxproj',g.MAX_PBX);g.refs(pbx);plists={}
 for n in g.EXPECTED:
  raw=g.regular(build,n,32768);g.plist_bytes(n,raw,audit);plists[n]=g.blob(raw)
 return dict(plists=plists,pbx=g.blob(pbx))
def generated_record(repo,build,manifest,created,stage,prior=None):
 scope=source_scope(repo,build,manifest,True);r=dict(version='D04-COLLAPSE-GENERATED-1',stage=stage,sourceSHA256=sha(canonical(manifest)),created=created,epoch=time.time(),**scope)
 if prior is not None:need(scope['plists']==prior['plists'] and r['epoch']>=prior['epoch'],'generated plist changed')
 return r
def artifacts(repo,build,manifest):
 p=support(repo,'ci/knowledge-two-files-lifecycle-draft/prepare_build.py');root=build/'build/Build/Products';debug=root/'Debug-iphonesimulator';paths={BUNDLE:debug/'DuoReader.app',RUNNER:debug/'DuoReaderUITests-Runner.app'}
 exes={b:p.bundle_executable(v,b,build) for b,v in paths.items()};plans=list(root.glob('*.xctestrun'));need(len(plans)==1 and plans[0].name=='DuoReader_iphonesimulator27.3-arm64.xctestrun' and plans[0].resolve()==plans[0],'actual exact D04 collapse test plan')
 plan=plans[0];obj=plistlib.loads(plan.read_bytes())
 if 'TestConfigurations' in obj:
  config=[c for c in obj['TestConfigurations'] if c.get('IsEnabled',True)];need(len(config)==1,'ambiguous test config');targets=config[0]['TestTargets']
 else:targets=[v for k,v in obj.items() if not k.startswith('__') and isinstance(v,dict)]
 need(len(targets)==1,'ambiguous test target');t=targets[0]
 def expand(v):
  need(type(v) is str,'missing test path');f=Path(v.replace('__TESTROOT__',str(root)).replace('__TESTHOST__',str(paths[RUNNER])));need(f.is_absolute() and f.resolve()==f and f.is_relative_to(root),'unsafe test path');return f
 plugin=paths[RUNNER]/'PlugIns/DuoReaderUITests.xctest';need(expand(t['TestHostPath']) in (paths[RUNNER],exes[RUNNER]) and expand(t['UITargetAppPath'])==paths[BUNDLE] and expand(t['TestBundlePath'])==plugin,'wrong actual D04 collapse target/plugin')
 for k in ('CommandLineArguments','UITargetAppCommandLineArguments'):need(t.get(k) in (None,[]),'unexpected test plan launch arguments')
 plug=p.bundle_executable(plugin,BUNDLE+'.uitests',build)
 share=p.bundle_executable(paths[BUNDLE]/'PlugIns/BookShare.appex',BUNDLE+'.share',build)
 for f in (*exes.values(),plug,share):need(command(['xcrun','lipo','-archs',str(f)])=='arm64','actual binary architecture')
 changed=set(manifest['latest36'])|set(manifest['diagnosticDelta'])
 lists,raw_lists=capture_filelists(repo,build,changed)
 return paths,plan,dict(apps={b:sha(f.read_bytes()) for b,f in exes.items()},pluginSHA256=sha(plug.read_bytes()),extensionSHA256=sha(share.read_bytes()),planSHA256=sha(plan.read_bytes()),swiftFileLists=lists),raw_lists
def capture_filelists(repo,build,changed):
 fl=support(repo,'ci/strict-swift-filelist-draft/filelist.py');g=support(repo,'ci/archive-live-generated-v5-draft/generated.py')
 inter=build/'build/Build/Intermediates.noindex';lists=fl.verify(build,changed,inter=inter)
 need(lists['DuoReader']['required']==35 and lists['DuoReaderUITests']['required']==2,'actual collapse exact 35+2 compiler record scope')
 target_rows={};total=0
 for target,prefix in fl.TARGETS:
  want=fl.expected(build,changed,prefix);matches=lists[target]['matchingFileSHA256'];out={}
  paths=list(itertools.islice(inter.rglob(target+'.build/Objects-normal/arm64/*.SwiftFileList'),fl.MAX_LISTS+1));need(0<len(paths)<=fl.MAX_LISTS,'actual compiler list inventory bound')
  for p in paths:
   raw=fl.regular(p);digest=sha(raw)
   if digest in matches:
    need(want<=fl.records(raw),'actual compiler record evidence changed')
    if digest not in out:total+=len(raw);out[digest]=g.blob(raw)
  need(set(out)==set(matches),'actual matching compiler lists changed')
  target_rows[target]=out
 need(total<=8<<20,'private compiler list evidence aggregate bound')
 return lists,dict(buildRoot=str(build),targets=target_rows)
def replay_filelists(repo,manifest,lists,raw_lists):
 fl=support(repo,'ci/strict-swift-filelist-draft/filelist.py');g=support(repo,'ci/archive-live-generated-v5-draft/generated.py')
 need(type(raw_lists) is dict and set(raw_lists)=={'buildRoot','targets'},'raw compiler list schema')
 root=Path(raw_lists['buildRoot']);need(root.is_absolute() and root.name=='build' and str(root)==raw_lists['buildRoot'] and '..' not in root.parts,'actual compiler build root syntax')
 changed=set(manifest['latest36'])|set(manifest['diagnosticDelta']);need(set(lists)==set(raw_lists['targets'])=={'DuoReader','DuoReaderUITests'},'actual compiler target scope')
 total=0
 for target,prefix in fl.TARGETS:
  want={os.fsencode(str(root/n)) for n in changed if n.startswith(prefix)}
  row=lists[target];blobs=raw_lists['targets'][target];need(set(row)=={'required','matchingFileSHA256'} and type(row['required']) is int and row['required']==len(want)==(35 if target=='DuoReader' else 2),'actual exact compiler path count')
  need(type(blobs) is dict and 0<len(blobs)<=fl.MAX_LISTS and row['matchingFileSHA256']==sorted(blobs),'actual compiler list identity')
  for digest,b in blobs.items():
   raw=g.decode_blob(b,fl.LIMIT);total+=len(raw);need(total<=8<<20 and sha(raw)==digest and want<=fl.records(raw),'actual exact compiler list membership')
 return True
def panel(mapping):
 chunks=re.split(r'(?m)^[ \t]*\((\d+)\) +([^\n:]+):[ \t]*$',mapping);found=[(n,s.strip(),b) for n,s,b in zip(chunks[1::3],chunks[2::3],chunks[3::3]) if re.search(r'(?m)^\s*Screen Type:\s*Integrated\s*$',b)]
 need(len(found)==1,'one D04 collapse integrated LCD');n,s,b=found[0];need(re.fullmatch(r'LCD(?:-\d+)?',s) and re.search(r'(?m)^\s*Screen ID:\s*'+n+r'\s*$',b) and re.search(r'Pixel Size:\s*\{1206,\s*2622\}',b),'actual native LCD');return n
def active_log(path):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_size<=1<<20,'unsafe recorder log');b=f.read((1<<20)+1);need(len(b)<=1<<20,'recorder log cap');return b
def invocation(log,u):
 import shlex
 cmds=[]
 for line in log.decode().splitlines():
  line=line.strip()
  if re.search(r'(?:^|/)xcodebuild test-without-building(?: |$)',line):
   a=shlex.split(line)
   if Path(a[0]).name=='xcodebuild' and a[1:2]==['test-without-building']:cmds.append(a)
 need(len(cmds)==1,'actual D04 collapse invocation missing');a=cmds[0]
 need([x for x in a if x.startswith('-only-testing:')]==['-only-testing:'+CASE],'actual D04 collapse case')
 for k,v in (('-destination','platform=iOS Simulator,id='+u),('-parallel-testing-enabled','NO')):need(a.count(k)==1 and a[a.index(k)+1]==v,'actual D04 collapse device')
 for k,v in (('-xctestrun','DuoReader_iphonesimulator27.3-arm64.xctestrun'),('-resultBundlePath','Phone.xcresult')):need(a.count(k)==1 and Path(a[a.index(k)+1]).name==v,'actual D04 collapse invocation path')
 cases=re.findall(r"(?m)^\s*Test Case '([^']+)' (started|passed|failed|skipped)[^\n]*$",log.decode())
 expected='-[DuoReaderUITests.D04LastACollapseTests testPhoneSelectedLastAArchiveClampsToUnfilteredGround]';need(cases==[(expected,'started'),(expected,'passed')],'actual D04 collapse start/pass missing')
def original_adapter(repo,h):
 old=sys.modules.get('host');sys.modules['host']=h
 try:o=support(repo,'ci/archive-live-host-draft/original.py')
 finally:
  if old is None:sys.modules.pop('host',None)
  else:sys.modules['host']=old
 o.STEM=STEM;previous=o.decoder_source
 def source(r):
  b=previous(r);need(b.count(b'"01-archive"')==1 and b.count(b'kCVPixelFormatType_32BGRA')==1,'exact decoder stem/pixel format');return b.replace(b'"01-archive"',b'"01-d04-collapse"').replace(b'kCVPixelFormatType_32BGRA',b'kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange')
 o.decoder_source=source;return o
def binary_bytes(h,root,p):return h.read(root,p,32<<20)
def precompile(repo,folder,h,o):
 need(not folder.exists(),'fresh precompiled decoder');folder.mkdir(mode=0o700);src=folder/'Decode.swift';exe=folder/'decode'
 source=o.decoder_source(repo);h.store(folder,src,source,2<<20);started=time.time()
 sp.run(['xcrun','swiftc','-O',str(src),'-o',str(exe)],check=True,timeout=300,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
 need(command(['xcrun','lipo','-archs',str(exe)])=='arm64' and h.read(folder,src,2<<20)==source,'exact precompiled decoder')
 return dict(sourceSHA256=sha(source),binarySHA256=sha(binary_bytes(h,folder,exe)),started=started,finished=time.time(),toolchain=TOOLCHAIN,architecture='arm64')
def decode(repo,out,folder,h,o,build,recorded):
 exe=folder/'decode';src=folder/'Decode.swift';need(sha(binary_bytes(h,folder,exe))==build['binarySHA256'] and sha(h.read(folder,src,2<<20))==build['sourceSHA256'] and o.identity(out)==recorded,'precompiled decoder/original drift')
 start=time.time()
 with (out/'pts.txt').open('xb') as f:sp.run([str(exe),str(out)],stdout=f,stderr=sp.DEVNULL,check=True,timeout=900)
 ledger=h.read(out,out/'pts.txt',64<<20);o.rows(ledger)
 need(sha(binary_bytes(h,folder,exe))==build['binarySHA256'] and o.identity(out)==recorded,'decoder binary/original changed')
 h.store(out,out/'decoder.json',h.canonical(dict(sourceSHA256=build['sourceSHA256'],original=recorded,ledgerSHA256=sha(ledger),toolchain=TOOLCHAIN,architecture='arm64')),4096)
 return dict(binarySHA256=build['binarySHA256'],sourceSHA256=build['sourceSHA256'],started=start,finished=time.time(),original=recorded,ledgerSHA256=sha(ledger))
def coverage(pts,events,times):
 import math
 need(len(pts)>=2 and all(type(p) in (int,float) and math.isfinite(p) for p in pts) and all(a<b for a,b in zip(pts,pts[1:])),'strict original PTS required')
 names=('decoder-built','created','record-request','record-ready','test-start','test-exit','record-stop','state-original-replay')
 ev={x['event']:x['epoch'] for x in events};need([x['event'] for x in events]==list(names[:len(events)]) and all(a<b for a,b in zip(ev.values(),list(ev.values())[1:])),'actual D04 collapse lifecycle chronology')
 stages=('a-selected','a-archived','ground-unfiltered','ground-retained')
 need(set(times)==set(stages),'four exact UI checkpoints')
 span=pts[-1]-pts[0];tol=2.0
 need(-0.01<=pts[0]<=1.0,'actual original initial PTS outside conservative range')
 # K2-style full span against actual test and recorder wall intervals,
 # accounting for the explicitly documented 2s boundary tolerance. No
 # forced frames, no assertion that readiness is first encoded frame.
 need(span>=ev['test-exit']-ev['test-start']-tol and span<=ev['record-stop']-ev['record-request']+tol,'original full span incompatible with actual test/recorder')
 previous=ev['test-start']-tol;previous_ack=previous;last=previous
 for n in stages:
  t,cap,ack=times[n]
  need(all(type(x) in (int,float) and math.isfinite(x) for x in (t,cap,ack)) and previous<=t<=cap<=ack<=ev['test-exit']+tol and previous_ack-t<=tol and ack-t<=75,'actual D04 collapse checkpoint/ACK window')
  previous=cap;previous_ack=ack;last=max(last,ack)
 need(span>=last-ev['test-start']-tol,'original span does not cover final checkpoint interval')
 # Optional conservative counts only. Static VFR can have no new sample
 # in a valid state interval; absence is no optical evidence, not native
 # structural failure. Real visual review must inspect original.
 origin_min=ev['record-request'];origin_max=ev['record-stop']+tol-span
 counts={n:sum(origin_min+p-pts[0]>=t and origin_max+p-pts[0]<=cap for p in pts) for n,(t,cap,ack) in times.items()}
 return dict(scope='full-media-span-not-optical-sync',originEarliest=origin_min,originLatestWithTolerance=origin_max,span=span,toleranceSeconds=tol,optionalStableSampleCounts=counts,visual='not-evaluated')
def stop(proc,interrupt=False):
 if proc.poll() is None:
  try:os.killpg(proc.pid,signal.SIGINT if interrupt else signal.SIGTERM)
  except ProcessLookupError:pass
  try:proc.wait(timeout=40 if interrupt else 15)
  except sp.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=15)
 return proc.returncode
def controlled_stop(proc):
 need(proc.poll() is None,'original recorder already exited')
 try:os.killpg(proc.pid,signal.SIGINT)
 except ProcessLookupError as exc:raise ValueError('original recorder signal not delivered') from exc
 try:code=proc.wait(timeout=40)
 except sp.TimeoutExpired:
  os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=15);raise ValueError('original recorder forced stop')
 need(code==0,'actual controlled original stop failure');return proc.pid

def diagnostic(repo,build,out):
 repo,build,out=map(lambda p:Path(p).resolve(),(repo,build,out));tools()
 need(not out.exists() and not build.exists() and all(not out.is_relative_to(p) and not p.is_relative_to(out) for p in (repo,build)),'fresh disjoint private native output')
 mods=ui(repo);prep=mods['prepare'];fhost=mods['host'];h,Native=fhost.native_class(repo)
 lease=h.DeviceLease();lease.name='DuoD04Collapse-'+str(uuid.uuid4());out.mkdir(mode=0o700);h.private_dir(out)
 events=[];success=False;record=test=None
 def event(kind,at=None,**kw):events.append(dict(event=kind,epoch=time.time() if at is None else at,**kw))
 def save(n,v,limit=2<<20):h.store(out,out/n,canonical(v),limit)
 try:
  manifest=prep.prepare(repo,build);save('source-manifest.json',manifest);source_scope(repo,build,manifest)
  o=original_adapter(repo,h);decoder_folder=out.parent/'d04-collapse-precompiled-decoder';db=precompile(repo,decoder_folder,h,o);save('decoder-build.json',db);event('decoder-built',binarySHA256=db['binarySHA256'])
  u=lease.create();event('created',udid=u,name=lease.name);created=events[-1]
  args=['-destination','platform=iOS Simulator,id='+u,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES']
  with (out/'build.log').open('xb') as log:
   sp.run(['xcodegen','generate'],cwd=build,stdout=log,stderr=sp.STDOUT,check=True,timeout=120)
   before=generated_record(repo,build,manifest,created,'post-xcodegen');save('generated-before.json',before)
   sp.run(['xcodebuild','build-for-testing','-quiet','-project','DuoReader.xcodeproj','-scheme','DuoReader','-derivedDataPath','build',*args],cwd=build,stdout=log,stderr=sp.STDOUT,check=True,timeout=720)
   after=generated_record(repo,build,manifest,created,'post-xcodebuild',before);save('generated-after.json',after)
  paths,plan,pins,raw_lists=artifacts(repo,build,manifest);save('binary-pins.json',pins);save('filelists.json',raw_lists,16<<20)
  need(h.own_row(h.inventory(),lease.name,u)['state']=='Shutdown','fresh D04 collapse device state')
  command([*SIM,'boot',u],90);command([*SIM,'bootstatus',u,'-b'],240)
  row=h.own_row(h.inventory(),lease.name,u);need(row['state']=='Booted' and row.get('isAvailable') is True,'actual D04 collapse boot')
  listing=command([*SIM,'listapps',u]);need(all(b not in listing for b in pins['apps']),'preexisting D04 collapse apps')
  command([*SIM,'install',u,str(paths[BUNDLE])],120);native=Native(lease,time.time(),pins['apps'],pins['pluginSHA256']);native.preflight()
  mapping=command([*SIM,'io',u,'enumerate']);display=panel(mapping);h.store(out,out/'displays.txt',mapping.encode(),64<<10)
  phone=dict(udid=u,name=lease.name,case=CASE,model='iPhone18,3',ios='27.3',display=display,pixels=[1206,2622]);save('phone.json',phone)
  movie=out/(STEM+'.mp4');requested=time.time()
  with (out/'record.log').open('xb') as log:record=sp.Popen([*SIM,'io',u,'recordVideo','--display='+display,'--codec=hevc',str(movie)],stdout=log,stderr=sp.STDOUT,start_new_session=True,env=dict(os.environ,NSUnbufferedIO='YES'))
  event('record-request',at=requested,pid=record.pid,codec='hevc',display=display);end=time.monotonic()+35
  while b'Recording started' not in active_log(out/'record.log'):
   need(record.poll() is None and time.monotonic()<end,'actual D04 collapse recorder not ready');time.sleep(.1)
  event('record-ready');time.sleep(.8);current=artifacts(repo,build,manifest);need(current[2:]==(pins,raw_lists),'actual D04 collapse binary/plan/filelist drift')
  cmd=['xcodebuild','test-without-building','-xctestrun',str(plan),'-destination','platform=iOS Simulator,id='+u,'-parallel-testing-enabled','NO','-resultBundlePath',str(out/'Phone.xcresult'),'-only-testing:'+CASE]
  with (out/'xctest.log').open('xb') as log:test=sp.Popen(cmd,cwd=build,stdout=log,stderr=sp.STDOUT,start_new_session=True)
  event('test-start',pid=test.pid,case=CASE);host=fhost.Host(h,native,out,test,record,time.monotonic()+1800)
  result=host.run();need(result['checkpoints']==4 and test.wait(timeout=150)==0 and record.poll() is None,'actual D04 collapse test/recorder incomplete');event('test-exit',status=0)
  time.sleep(.8);need(panel(command([*SIM,'io',u,'enumerate']))==display and record.poll() is None,'actual D04 collapse display/record drift')
  record_pid=controlled_stop(record);record=None;recorded=o.identity(out);event('record-stop',original=recorded,pid=record_pid,exitCode=0,controlledStop=True)
  after_test=generated_record(repo,build,manifest,created,'post-xctest',after)
  need(after_test['plists']==after['plists'] and after_test['pbx']==after['pbx'],'actual generated post-build project changed during native')
  save('generated-after-test.json',after_test)
  _,_,postpins,postlists=artifacts(repo,build,manifest);need((postpins,postlists)==(pins,raw_lists),'actual compiled source/filelist/binary changed during collapse case');save('build-postcheck.json',postpins)
  summary=json.loads(command(['xcrun','xcresulttool','get','test-results','summary','--path',str(out/'Phone.xcresult')],60));save('native-summary.json',summary)
  actual=sp.check_output(['xcrun','xcresulttool','get','test-results','tests','--path',str(out/'Phone.xcresult')],timeout=60);h.store(out,out/'native-tests.json',actual,2<<20)
  tree=support(repo,'ci/archive-live-generated-v5-draft/structural.py');tree.CASE=CASE;tree.actual_tests(actual,summary,phone);invocation(h.read(out,out/'xctest.log',32<<20),u)
  identity=dict(case=CASE,udid=u,name=lease.name,since=native.since,binaries=pins['apps'],pluginSHA256=pins['pluginSHA256']);replayed=fhost.replay(h,out,identity);need(replayed['checkpoints']==4,'actual D04 collapse state replay failed')
  execution=decode(repo,out,decoder_folder,h,o,db,recorded);save('decoder-execution.json',execution)
  sample=o.verify_samples(repo,out,recorded_identity=recorded);save('sample-check.json',sample)
  pts=o.rows(h.read(out,out/'pts.txt',64<<20));window=coverage(pts,events,replayed['checkpointEpochs']);save('coverage.json',window)
  event('state-original-replay',checkpoints=4,scope='d04-collapse-structural-only');success=True
 finally:
  try:
   try:
    if test is not None and test.poll() is None:stop(test)
   finally:
    if record is not None and record.poll() is None:stop(record,True)
  finally:
   try:clean=lease.cleanup()
   except BaseException as exc:save('cleanup.json',dict(cleanupConfirmed=False,name=lease.name,udid=lease.udid,error=type(exc).__name__));raise
   else:save('cleanup.json',dict(clean,name=lease.name))
   finally:save('lifecycle.json',dict(case=CASE,events=events,diagnosticCompleted=success,acceptance='not-evaluated',name=lease.name,udid=lease.udid))
