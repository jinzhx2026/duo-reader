"""Exact owned-device grant/revoke/reopen transaction and independent replay."""
import os,plistlib,re,subprocess as sp,time
from pathlib import Path
import support as s
HELP=['xcrun','simctl','help','privacy']
def help_ok(raw):
 text=raw.decode('utf8','strict');s.need(0<len(raw)<=64<<10,'bounded actual privacy help')
 # Require the exact documented verb and distinct location service, not
 # location-always, reset, a guessed alias, or a generic app permission.
 lines=text.splitlines()
 usage=[x.lower() for x in lines if 'usage:' in x.lower() and 'simctl privacy' in x.lower()]
 s.need(len(usage)==1 and all(x in usage[0] for x in ('<device>','<action>','<service>','bundle')),'actual privacy help usage')
 for key in ('revoke','location'):
  s.need(any(re.match(r'^\s*'+key+r'(?=\s|:|$)',x,re.I) for x in lines),'actual privacy help exact '+key)
 return True
def revoke_args(m,device):
 m.h.uid(device);return [*m.h.SIM,'privacy',device,'revoke','location',s.BUNDLE]
def command(m,label,args,timeout,rows):
 row=dict(label=label,argv=args,start=time.time(),monoStart=time.monotonic());rows.append(row)
 try:
  p=m.collector.bounded_run(args,timeout=timeout,check=False,capture_output=True,text=True)
  s.need(type(p.stdout) is bytes and type(p.stderr) is bytes and len(p.stdout)<=1<<20 and len(p.stderr)<=1<<20,'bounded actual tool output')
  row.update(rc=p.returncode,stdout=m.h.blob(p.stdout),stderr=m.h.blob(p.stderr),end=time.time(),monoEnd=time.monotonic())
  s.need(p.returncode==0,'actual '+label+' failed');return p.stdout
 except Exception as e:
  if 'end' not in row:row.update(end=time.time(),monoEnd=time.monotonic(),error=type(e).__name__)
  raise
def preflight(m,rows):
 v=m.v
 def out(label,args,timeout=60):return command(m,label,args,timeout,rows).decode('utf8','strict').strip()
 import sys
 s.need(os.environ.get('DEVELOPER_DIR')==v.DEVELOPER and out('xcode',['xcodebuild','-version'])==v.XCODE,'exact selected Xcode')
 dev=out('developer',[sys.executable,'-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER]);s.need(v.developer_valid(dev),'exact developer realpath')
 s.need(out('sdk',['xcrun','--sdk','iphonesimulator','--show-sdk-path'])==dev+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk' and out('sdk-version',['xcrun','--sdk','iphonesimulator','--show-sdk-version'])=='27.3' and v.swift_valid(out('swift-version',['xcrun','--sdk','iphonesimulator','swiftc','--version'])),'exact SDK/Swift')
 raw=command(m,'runtimes',m.rtm.LIST,60,rows);status,row=m.pure.checked_runtime(m.rtm,m.h.obj(raw))
 if status=='missing':
  command(m,'runtime-install',m.rtm.INSTALL,540,rows);raw=command(m,'runtimes-post-install',m.rtm.LIST,45,rows);status,row=m.pure.checked_runtime(m.rtm,m.h.obj(raw))
 s.need(status=='ready' and m.pure.model_supported(row),'exact available ordinary iOS27.3/24C64 runtime')
 help_ok(command(m,'privacy-help',HELP,45,rows))
def snapshot(m,native,stage,container,exe,read_audit=False,runner=False):
 native.refresh();s.need(native.app(s.BUNDLE,'app')==exe and native.app(s.BUNDLE,'data')==container,'stable installed app and container')
 p0=m.h.process(native,exe);s.need(m.h.process_ids(p0,native.root,exe)==[],'actual app already stopped')
 meta=m.host.safe(container/'.com.apple.mobile_container_manager.metadata.plist',1<<20,container)
 info=m.host.safe(exe.parent/'Info.plist',256<<10,native.root)
 path=container/'tmp/shelf-events.tsv';m.host.confined(path,container)
 if read_audit:
  raw=m.host.safe(path,2<<20,container)
 else:
  s.need(not path.exists() and not path.is_symlink(),'fresh actual app audit absent');raw=None
 if runner:
  run_container=native.runner();run_exe=native.app(s.RUNNER,'app');run_id=dict(container=str(run_container),executable=str(run_exe),binary=native.binaries[s.RUNNER],plugin=native.plugin)
 else:run_id=None
 native.refresh();s.need(native.app(s.BUNDLE,'app')==exe and native.app(s.BUNDLE,'data')==container,'same actual app after inspection')
 if read_audit:s.need(m.host.safe(path,2<<20,container)==raw,'stable closed raw audit')
 p1=m.h.process(native,exe);s.need(m.h.process_ids(p1,native.root,exe)==[],'app remained stopped')
 return dict(stage=stage,device=native.lease.udid,deviceRoot=str(native.root),appExecutable=str(exe),appContainer=str(container),appBinarySHA256=native.binaries[s.BUNDLE],metadata=m.h.blob(meta),info=m.h.blob(info),processBefore=p0,processAfter=p1,observed=time.time(),audit=None if raw is None else m.h.blob(raw),runner=run_id)
def identity(row,m,prior):
 keys=('device','deviceRoot','appExecutable','appContainer','appBinarySHA256','metadata','info')
 s.need(all(row[k]==prior[k] for k in keys),'exact unchanged app/data identity')
def case_command(m,folder,out,device,case):
 return ['xcodebuild','test-without-building','-xctestrun',str(folder/'build'/m.scope.PLAN),'-destination','platform=iOS Simulator,id='+device,'-parallel-testing-enabled','NO','-resultBundlePath',str(out/'Phone.xcresult'),'-only-testing:'+case]
def run_case(m,folder,out,native,kind,prior,record):
 case=m.prep.CASES[0 if kind=='grant' else 1];out.mkdir(mode=0o700);record.update(kind=kind,case=case,complete=False,groupCleaned=False)
 cmd=case_command(m,folder,out,native.lease.udid,case);record.update(argv=cmd,start=time.time());proc=None;end=time.monotonic()+1200
 logfile=out/'xctest.log'
 try:
  with logfile.open('xb') as f:
   proc=sp.Popen(cmd,cwd=folder,stdout=f,stderr=sp.STDOUT,start_new_session=True)
   last=None;transitions=[];record['transitions']=transitions
   while proc.poll() is None:
    s.need(time.monotonic()<end and logfile.stat().st_size<=2<<20,'bounded actual selected XCTest')
    p=m.h.process(native,Path(prior['appExecutable']));ids=m.h.process_ids(p,native.root,Path(prior['appExecutable']))
    if ids!=last:transitions.append(p);last=ids
    time.sleep(.25)
   record.update(rc=proc.wait(timeout=2),finish=time.time());s.need(record['rc']==0,'actual selected XCTest failed')
  # Capture raw app container before the next phase can overwrite it.
  raw=m.host.safe(logfile,2<<20,out);record['log']=m.h.blob(raw)
  record['closed']=snapshot(m,native,kind+'-closed',Path(prior['appContainer']),Path(prior['appExecutable']),True,True)
  identity(record['closed'],m,prior)
  m.life.invocation(raw,case,native.lease.udid)
  for key in ('tests','summary'):
   rr=command(m,key,['xcrun','xcresulttool','get','test-results',key,'--path',str(out/'Phone.xcresult')],60,record.setdefault('resultCommands',[]));record[key]=m.h.blob(rr)
  m.life.exact_tests(m.h.obj(m.h.unblob(record['tests'])),m.h.obj(m.h.unblob(record['summary'])),case,native.lease.udid,native.lease.name,record['start'],record['finish'])
  evidence=m.evidence.phase(raw.decode('utf8','strict'),m.h.unblob(record['closed']['audit']).decode('utf8','strict'),kind)
  s.need(any(m.h.process_ids(x,native.root,Path(prior['appExecutable']))==[evidence['pid']] for x in transitions),'actual app PID observed while selected test alive')
  record['complete']=True
 except Exception as e:
  record['blocker']=type(e).__name__
  try:
   if 'log' not in record and logfile.is_file():record['log']=m.h.blob(m.host.safe(logfile,2<<20,out))
  except Exception:pass
  raise
 finally:
  record['groupCleaned']=m.life.stop_group(proc)
  s.need(record['groupCleaned'] is True,'actual test process group cleanup')
def revoke(m,native,grant,prior,record):
 s.need(grant['complete'] is True and grant['groupCleaned'] is True,'actual selected real grant passed and stopped')
 # Do not call the OS mutation unless the actual authenticated passive
 # grant-stage evidence has been checked, and the owned app remains stopped.
 raw=m.h.unblob(grant['log']).decode('utf8','strict');audit=m.h.unblob(grant['closed']['audit']).decode('utf8','strict')
 m.evidence.phase(raw,audit,'grant')
 before=snapshot(m,native,'pre-revoke',Path(prior['appContainer']),Path(prior['appExecutable']),True,True)
 identity(before,m,prior);s.need(before['audit']==grant['closed']['audit'],'actual first raw audit preserved')
 record['before']=before;record['commands']=[]
 help_ok(command(m,'privacy-help',HELP,45,record['commands']))
 # The only mutation. Fresh validated lease row and same stopped app,
 # never 'booted', reset, grant, TCC write, or any other simulator.
 immediate=snapshot(m,native,'immediate-revoke',Path(prior['appContainer']),Path(prior['appExecutable']),True,True)
 identity(immediate,m,prior);s.need(immediate['audit']==grant['closed']['audit'],'same owned stopped app and raw grant audit immediately before revoke')
 record['immediate']=immediate
 command(m,'privacy-revoke',revoke_args(m,native.lease.udid),45,record['commands'])
 after=snapshot(m,native,'post-revoke',Path(prior['appContainer']),Path(prior['appExecutable']),True,True)
 identity(after,m,prior);s.need(after['audit']==grant['closed']['audit'],'original grant audit untouched by OS command')
 record['after']=after
