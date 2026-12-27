"""Explicit future Mac-only diagnostic; no workflow/seal/activation.
The candidate checkout is an isolated, disposable, exact detached clone.
"""
import json,os,plistlib,re,shlex,signal,subprocess as sp,sys,time,uuid
from pathlib import Path
import host as a
ROOT='ci/a03-normal-launch-draft'
LIFE='ci/e07-consent-native-draft/lifecycle.py';LIFE_SHA='cb2a32a999181442161f916244ba8e665edc273d72235ea7809c79152cc5e876'
STRUCT='ci/archive-live-generated-v5-draft/structural.py';STRUCT_SHA='a174df0c6651ce4acf74746e671f0a91ca3a83c1ea12ebf4eedae3993c39f317'
CLEAN='ci/exact-uuid-cleanup-v2-draft/cleanup.py';CLEAN_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
SIM=['xcrun','simctl'];CASE=a.CASE;STEM='01-normal-launch'
def need(ok,msg):a.need(ok,msg)
def modules(repo,ref):
 c,h,g=a.modules(repo,ref)
 b=a.load(repo,ref,ROOT+'/build_scope.py',a.PINS[ROOT+'/build_scope.py'])
 life=a.load(repo,ref,LIFE,LIFE_SHA);tree=a.load(repo,ref,STRUCT,STRUCT_SHA);cleanup=a.load(repo,ref,CLEAN,CLEAN_SHA)
 tree.CASE=CASE
 # Original Apple decoder/sample parser unchanged except one exact new stem
 # and the reviewed native bi-planar HEVC decode pixel format.
 old=sys.modules.get('host');sys.modules['host']=h
 try:o=life.support(repo,'ci/archive-live-host-draft/original.py')
 finally:
  if old is None:sys.modules.pop('host',None)
  else:sys.modules['host']=old
 o.STEM=STEM;previous=o.decoder_source
 def source(r):
  raw=previous(r);need(raw.count(b'"01-archive"')==1 and raw.count(b'kCVPixelFormatType_32BGRA')==1,'exact original decoder source transform')
  return raw.replace(b'"01-archive"',b'"01-normal-launch"').replace(b'kCVPixelFormatType_32BGRA',b'kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange')
 o.decoder_source=source
 return c,h,g,b,life,tree,cleanup,o
def binaries(repo,build,life):
 paths,plan,pins=life.artifacts(repo,build)
 p=life.support(repo,'ci/knowledge-two-files-lifecycle-draft/prepare_build.py')
 share=p.bundle_executable(paths[a.BUNDLE]/'PlugIns/BookShare.appex',a.BUNDLE+'.share',build)
 need(life.command(['xcrun','lipo','-archs',str(share)])=='arm64','actual Share build architecture')
 return paths,plan,dict(pins,shareSHA256=a.sha(share.read_bytes()))
def invocation(log,u):
 cmds=[];lines=log.decode('utf8','strict').splitlines()
 for line in lines:
  line=line.strip()
  if re.search(r'(?:^|/)xcodebuild test-without-building(?: |$)',line):
   v=shlex.split(line)
   if Path(v[0]).name=='xcodebuild' and v[1:2]==['test-without-building']:cmds.append(v)
 need(len(cmds)==1,'actual normal XCTest invocation missing');v=cmds[0]
 need([x for x in v if x.startswith('-only-testing:')]==['-only-testing:'+CASE],'actual exact normal XCTest case')
 for k,w in (('-destination','platform=iOS Simulator,id='+u),('-parallel-testing-enabled','NO')):need(v.count(k)==1 and v[v.index(k)+1]==w,'actual exact XCTest destination')
 for k,w in (('-xctestrun','DuoReader_iphonesimulator27.3-arm64.xctestrun'),('-resultBundlePath','Phone.xcresult')):need(v.count(k)==1 and Path(v[v.index(k)+1]).name==w,'actual exact XCTest path')
 expected='-[DuoReaderUITests.A03NormalLaunchUITests testNormalFixedContinuousAnchorRoundTrip]'
 rows=re.findall(r"(?m)^\s*Test Case '([^']+)' (started|passed|failed|skipped)[^\n]*$",log.decode())
 need(rows==[(expected,'started'),(expected,'passed')],'actual normal XCTest start/pass missing')
def equipment(life):
 # Toolchain component preparation belongs to the bounded outer. The actual
 # same SDK Metal executable must be available here; no implicit retry/install.
 life.tools()
 code=sp.run(['xcrun','--sdk','iphonesimulator','metal','--version'],capture_output=True,timeout=45)
 need(code.returncode==0 and re.search(rb'(?im)^Apple (?:metal|LLVM) version [0-9]',code.stdout+b'\n'+code.stderr),'verified Metal toolchain absent')
 return (code.stdout+b'\n'+code.stderr).decode('utf8','strict')
def diagnostic(repo,ref,scratch,out):
 repo,scratch,out=map(lambda p:Path(p).resolve(),(repo,scratch,out));c,h,g,b,life,tree,cleanup,o=modules(repo,ref)
 need(not os.path.lexists(out) and not os.path.lexists(scratch) and not out.is_relative_to(repo) and not scratch.is_relative_to(repo) and not out.is_relative_to(scratch) and not scratch.is_relative_to(out),'fresh disjoint private roots')
 h.private_dir(out.parent);h.private_dir(scratch.parent);out.mkdir(mode=0o700)
 events=[];lease=None;owned=None;record=test=None;recorded=None;success=False;cleaned=False
 def save(n,v,limit=16<<20):h.store(out,out/n,a.canonical(v),limit)
 def event(n,**kw):events.append(dict(event=n,epoch=time.time(),**kw))
 try:
  save('toolchain.json',dict(version=life.TOOLCHAIN,metal=equipment(life)));event('toolchain')
  sp.run(['git','clone','-q','--shared','--no-checkout',str(repo),str(scratch)],check=True,timeout=120)
  sp.run(['git','-C',str(scratch),'checkout','-q','--detach',ref],check=True,timeout=120)
  b.prepare(scratch,ref);m=b.verify_prepared(scratch,ref)
  dbfolder=out.parent/'a03-normal-decoder';db=life.precompile(repo,dbfolder,h,o);save('decoder-build.json',db);event('decoder-built')
  # Full pre-inventory and exact actual create output, never recover an
  # ambiguous create by deleting a name-selected UUID.
  lease=h.DeviceLease();lease.name='DuoA03Normal-'+str(uuid.uuid4())
  pre=life.command([*SIM,'list','devices','-j']);h.store(out,out/'pre-inventory.json',pre.encode(),1<<20)
  need(h.own_row(h.inventory(),lease.name) is None,'native name collision')
  u=lease.create();a.uuid(u);need(cleanup.inventory_state(pre,u) is None,'created UUID was not fresh')
  post=life.command([*SIM,'list','devices','-j']);h.store(out,out/'created-inventory.json',post.encode(),1<<20)
  need(cleanup.inventory_state(post,u)=='Shutdown','fresh native UUID state')
  rows=[(r,d) for r,ds in c.parse(post)['devices'].items() for d in ds];need(h.own_row(rows,lease.name,u) is not None,'exact created name/type/UUID');owned=u;event('created',udid=u,name=lease.name)
  args=['-destination','platform=iOS Simulator,id='+u,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES']
  with (out/'build.log').open('xb') as log:
   sp.run(['xcodegen','generate'],cwd=scratch,stdout=log,stderr=sp.STDOUT,check=True,timeout=120)
   b.verify_prepared(scratch,ref,True);before=b.snapshot(scratch,m)
   sp.run(['xcodebuild','build-for-testing','-quiet','-project','DuoReader.xcodeproj','-scheme','DuoReader','-derivedDataPath','build',*args],cwd=scratch,stdout=log,stderr=sp.STDOUT,check=True,timeout=720)
  b.verify_prepared(scratch,ref,True);after=b.snapshot(scratch,m);inter=scratch/'build/Build/Intermediates.noindex'
  lists=b.filelists(scratch,m,inter);evidence=dict(version='A03-NORMAL-BUILD-1',commit=ref,case=CASE,sourceSHA256=b.MANIFEST_SHA,sourceRoot=str(scratch),before=before,after=after,filelists=lists);b.validate_evidence(repo,ref,evidence);save('build-evidence.json',evidence)
  paths,plan,pins=binaries(repo,scratch,life);save('binary-pins.json',pins);event('built')
  life.command([*SIM,'boot',u],90);life.command([*SIM,'bootstatus',u,'-b'],240)
  boot=life.command([*SIM,'list','devices','-j']);h.store(out,out/'boot-inventory.json',boot.encode(),1<<20);need(cleanup.inventory_state(boot,u)=='Booted','actual exact Booted UUID')
  row=h.own_row(h.inventory(),lease.name,u);need(row['state']=='Booted' and row.get('isAvailable') is True,'actual device availability')
  listing=life.command([*SIM,'listapps',u]);h.store(out,out/'fresh-apps.txt',listing.encode(),1<<20);need(all(x not in listing for x in pins['apps']),'preexisting candidate apps')
  life.command([*SIM,'install',u,str(paths[a.BUNDLE])],120);native=a.native_class(h,g,c)(lease,time.time(),pins['apps'],pins['pluginSHA256']);native.preflight()
  mapping=life.command([*SIM,'io',u,'enumerate']);display=life.panel(mapping);h.store(out,out/'displays.txt',mapping.encode(),64<<10)
  phone=dict(udid=u,name=lease.name,case=CASE,model='iPhone18,3',ios='27.3',display=display,pixels=[1206,2622]);save('phone.json',phone);event('booted')
  need(binaries(repo,scratch,life)[2]==pins,'actual pretest binaries changed')
  movie=out/(STEM+'.mp4')
  def start(request):
   nonlocal record
   start=time.time()
   with (out/'record.log').open('xb') as log:record=sp.Popen([*SIM,'io',u,'recordVideo','--display='+display,'--codec=hevc',str(movie)],stdout=log,stderr=sp.STDOUT,start_new_session=True,env=dict(os.environ,NSUnbufferedIO='YES'))
   events.append(dict(event='record-request',epoch=start,request=request,pid=record.pid,codec='hevc',display=display));need(request<=start,'record launch clock');end=time.monotonic()+35
   while b'Recording started' not in life.active_log(out/'record.log'):
    need(record.poll() is None and time.monotonic()<end,'actual recorder not ready');time.sleep(.1)
   event('record-ready');time.sleep(.8);need(record.poll() is None,'actual recorder stopped before launch ACK');return record
  def finish(proc,request):
   nonlocal record,recorded
   need(proc is record and record.poll() is None,'actual recorder stopped early')
   event('record-end',request=request);time.sleep(.8);pid=life.controlled_stop(record);record=None
   recorded=o.identity(out);event('record-stop',pid=pid,exitCode=0,controlledStop=True,original=recorded)
  cmd=['xcodebuild','test-without-building','-xctestrun',str(plan),'-destination','platform=iOS Simulator,id='+u,'-parallel-testing-enabled','NO','-resultBundlePath',str(out/'Phone.xcresult'),'-only-testing:'+CASE]
  with (out/'xctest.log').open('xb') as log:test=sp.Popen(cmd,cwd=scratch,stdout=log,stderr=sp.STDOUT,start_new_session=True)
  event('test-start',pid=test.pid,case=CASE)
  sender=a.Sender(c,h,native,out,test,None,time.monotonic()+1800,start,finish);sender.run()
  need(test.wait(timeout=150)==0 and record is None and recorded is not None,'actual native normal test or recorder failed');event('test-exit',status=0)
  summary=json.loads(life.command(['xcrun','xcresulttool','get','test-results','summary','--path',str(out/'Phone.xcresult')],60));save('native-summary.json',summary)
  actual=sp.check_output(['xcrun','xcresulttool','get','test-results','tests','--path',str(out/'Phone.xcresult')],timeout=60);h.store(out,out/'native-tests.json',actual,2<<20);tree.actual_tests(actual,summary,phone)
  log=h.read(out,out/'xctest.log',32<<20);invocation(log,u)
  need(life.panel(life.command([*SIM,'io',u,'enumerate']))==display,'actual display mapping drift')
  b.verify_prepared(scratch,ref,True);need(b.snapshot(scratch,m)==after and b.filelists(scratch,m,inter)==lists and binaries(repo,scratch,life)[2]==pins,'actual final compiler/binary/source changed')
  execution=life.decode(repo,out,dbfolder,h,o,db,recorded);save('decoder-execution.json',execution)
  samples=o.verify_samples(repo,out,recorded_identity=recorded);save('sample-check.json',samples)
  value=c.parse(h.read(out,out/'checkpoints.json',16<<20));ev={x['event']:x for x in events}
  release=value['requests']['record-start']['ackEpoch'];end=value['requests']['record-end']['requestEpoch']
  ui=a.replay(c,value,log,u,release,end,ev['record-stop']['epoch'])
  pts=o.rows(h.read(out,out/'pts.txt',64<<20));span=c.original_span(pts,ev['record-request']['epoch'],ev['record-ready']['epoch'],release,ui['firstUI'],ui['lastUI'],end,ev['record-stop']['epoch']);save('replay.json',dict(ui=ui,span=span,visual='not-evaluated'))
  event('structural-replay');success=True
 finally:
  try:
   if test is not None and test.poll() is None:life.stop(test)
  finally:
   try:
    if record is not None and record.poll() is None:life.stop(record,True)
   finally:
    try:
     if owned is not None:
      clean=cleanup.cleanup(owned);save('cleanup.json',dict(udid=owned,name=lease.name,report=clean));cleaned=clean['cleanupConfirmed'] is True;need(cleaned,'strict exact UUID cleanup failed')
     elif lease is not None and lease.issued:raise ValueError('ambiguous create: no owned UUID, no name-selected cleanup')
    finally:save('lifecycle.json',dict(version='A03-NORMAL-LIFECYCLE-1',case=CASE,commit=ref,events=events,diagnosticCompleted=success and cleaned,acceptance='not-evaluated'))
def evaluate(repo,ref,out):
 """Independent replay after authorized authentication and strict extraction.
 Never creates a receipt, runs native commands or claims visual acceptance.
 """
 repo,out=map(lambda p:Path(p).resolve(),(repo,out));c,h,g,b,life,tree,cleanup,o=modules(repo,ref);h.private_dir(out)
 def raw(n,limit=16<<20):return h.read(out,out/n,limit)
 def obj(n,limit=16<<20):return c.parse(raw(n,limit))
 v=obj('lifecycle.json');need(type(v) is dict and set(v)=={'version','case','commit','events','diagnosticCompleted','acceptance'} and (v['version'],v['case'],v['commit'],v['diagnosticCompleted'],v['acceptance'])==('A03-NORMAL-LIFECYCLE-1',CASE,ref,True,'not-evaluated'),'actual successful normal structural-only lifecycle')
 expected=('toolchain','decoder-built','created','built','booted','test-start','record-request','record-ready','record-end','record-stop','test-exit','structural-replay')
 events=v['events'];need(type(events) is list and tuple(e['event'] for e in events)==expected,'exact normal lifecycle phases')
 ev={e['event']:e for e in events};ts=[c.finite(e['epoch']) for e in events];need(all(x<y for x,y in zip(ts,ts[1:])),'actual lifecycle event order')
 tool=obj('toolchain.json');need(type(tool) is dict and set(tool)=={'version','metal'} and tool['version']==life.TOOLCHAIN and type(tool['metal']) is str and re.search(r'(?im)^Apple (?:metal|LLVM) version [0-9]',tool['metal']),'actual active toolchain')
 phone=obj('phone.json');need(set(phone)=={'udid','name','case','model','ios','display','pixels'} and (phone['case'],phone['model'],phone['ios'],phone['pixels'])==(CASE,'iPhone18,3','27.3',[1206,2622]),'exact phone identity')
 u=a.uuid(phone['udid']);name=phone['name'];need(name.startswith('DuoA03Normal-'),'actual owned simulator name');a.uuid(name.removeprefix('DuoA03Normal-').upper())
 need(ev['created']==dict(event='created',epoch=ev['created']['epoch'],udid=u,name=name),'actual creation binding')
 for n,wanted in (('pre-inventory.json',None),('created-inventory.json','Shutdown'),('boot-inventory.json','Booted')):
  r=raw(n,1<<20);need(cleanup.inventory_state(r,u)==wanted,'exact actual full inventory '+n)
  rows=[(r,d) for r,ds in c.parse(r)['devices'].items() for d in ds];row=h.own_row(rows,name,u)
  need((row is None if wanted is None else row is not None and row.get('state')==wanted and row.get('isAvailable') is True),'actual exact name/type availability '+n)
 clean=obj('cleanup.json');strict={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
 need(clean==dict(udid=u,name=name,report=strict),'strict owned-only cleanup required')
 pins=obj('binary-pins.json');need(set(pins)=={'apps','pluginSHA256','planSHA256','shareSHA256'} and set(pins['apps'])=={a.BUNDLE,a.RUNNER} and all(h.digest(d) for d in (*pins['apps'].values(),pins['pluginSHA256'],pins['planSHA256'],pins['shareSHA256'])),'exact build binary evidence')
 listing=raw('fresh-apps.txt',1<<20).decode();need(all(k not in listing for k in pins['apps']),'preexisting candidate apps')
 build=b.validate_evidence(repo,ref,obj('build-evidence.json'))
 need(life.panel(raw('displays.txt',64<<10).decode())==phone['display'],'actual LCD mapping')
 tests=raw('native-tests.json',2<<20);summary=obj('native-summary.json');tree.actual_tests(tests,summary,phone)
 log=raw('xctest.log',32<<20);invocation(log,u)
 need(ev['test-start'].get('case')==CASE and type(ev['test-start'].get('pid')) is int and ev['test-start']['pid']>0 and ev['test-exit'].get('status')==0,'actual selected test process')
 rq,rd,en,st=(ev[n] for n in ('record-request','record-ready','record-end','record-stop'))
 need(rq.get('codec')=='hevc' and rq.get('display')==phone['display'] and type(rq.get('pid')) is int and rq['pid']>0 and st.get('pid')==rq['pid'] and st.get('exitCode')==0 and st.get('controlledStop') is True and b'Recording started' in raw('record.log',1<<20),'actual controlled HEVC recording')
 db=obj('decoder-build.json');de=obj('decoder-execution.json');ledger=raw('pts.txt',64<<20)
 need(db['sourceSHA256']==a.sha(o.decoder_source(repo)) and db['architecture']=='arm64' and db['toolchain']==life.TOOLCHAIN and h.digest(db['binarySHA256']) and db['started']<=db['finished']<=ev['decoder-built']['epoch'] and de['binarySHA256']==db['binarySHA256'] and de['sourceSHA256']==db['sourceSHA256'] and st['epoch']<=de['started']<=de['finished']<=ev['structural-replay']['epoch'] and de['original']==st['original'] and de['ledgerSHA256']==a.sha(ledger),'actual exact decoder provenance')
 samples=o.verify_samples(repo,out,recorded_identity=st['original']);need(samples==obj('sample-check.json'),'independent original sample replay mismatch')
 cp=obj('checkpoints.json');release=cp['requests']['record-start']['ackEpoch'];end=cp['requests']['record-end']['requestEpoch']
 need(rq['request']==cp['requests']['record-start']['requestEpoch']<=rq['epoch']<=rd['epoch']<=release and en['request']==end<=en['epoch']<=st['epoch']<=cp['requests']['record-end']['ackEpoch']<=ev['test-exit']['epoch'],'actual capture/handshake chronology')
 ui=a.replay(c,cp,log,u,release,end,st['epoch']);span=c.original_span(o.rows(ledger),rq['epoch'],rd['epoch'],release,ui['firstUI'],ui['lastUI'],end,st['epoch'])
 need(obj('replay.json')==dict(ui=ui,span=span,visual='not-evaluated'),'actual checkpoint/original replay changed')
 return dict(version='A03-NORMAL-1',case=CASE,commit=ref,device=u,build=build,ui=ui,span=span,strictCleanup=True,visual='not-evaluated',formalIntegration=False)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('diagnostic','replay'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--scratch',type=Path);x=p.parse_args()
 if x.mode=='diagnostic':
  need(x.scratch is not None and os.environ.get('GITHUB_SHA')==x.ref and re.fullmatch('[1-9][0-9]*',os.environ.get('GITHUB_RUN_ID','')),'actual authorized CI invocation required')
  os.umask(0o077);diagnostic(x.repo,x.ref,x.scratch,x.out);evaluate(x.repo,x.ref,x.out)
 else:print(json.dumps(evaluate(x.repo,x.ref,x.out),sort_keys=True))
