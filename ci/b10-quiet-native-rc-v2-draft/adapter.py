"""B10 V2: exact existing diagnostic outer plus strictly admitted RC prerequisites."""
import argparse,json,sys,types,subprocess as sp
from pathlib import Path
OLD='ci/b10-quiet-native-outer-draft'
FOLDER='ci/b10-quiet-native-rc-v2-draft'
V5='ci/duo-pose-metal-prefix-v5-draft/run.py'
RT='ci/duo-pose-runtime-install-draft/run.py'
CAP='ci/coredevice-phone-capability-runtime-v2-draft/diagnostic.py'
PINS={
 OLD+'/invoke.py':'71ed40a401466b2b6f70b9e19dd41be26a2b2f7e2048bb7cc8f634d7135d4585',
 OLD+'/diagnostic.py':'5095a4e61e479987ba48108617c1bcf3c4068f3894be88636ba9da8baa003363',
 V5:'f5db230ec012cfdbefc1b6d76157f439039c723113970419a3acf06bb99a0d86',
 RT:'d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649',
 CAP:'cdceb727244f297813599ca8f45657ffbf48dac209e47f80780083c6164d506f',
}
KIND='b10-phone-cover-policy-outer-rc-v2'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def once(s,a,b):
 need(s.count(a)==1,'exact previous source transform');return s.replace(a,b)
def load(repo):
 import hashlib
 repo=Path(repo).resolve()
 def exact(n):
  p=repo/n;raw=p.read_bytes()
  need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and hashlib.sha256(raw).hexdigest()==PINS[n],'exact B10 V2 adapter source '+n)
  return raw
 def module(n,raw=None):
  m=types.ModuleType('b10_rc_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(exact(n) if raw is None else raw,m.__file__,'exec'),m.__dict__);return m
 i=module(OLD+'/invoke.py');oldmods=i.modules;oldsetup=i.setup
 v5=module(V5);rtm=module(RT)
 # Extract only the exact reviewed pure runtime gates; no capture/geometry
 # or unrelated V1 module provenance/execution imported.
 raw=exact(CAP).decode();a=raw.index('def checked_runtime(');b=raw.index('def derive(',a)
 pure=types.ModuleType('b10_rc_runtime_gate');pure.__dict__.update(_need=need,RT=rtm.RT,MODEL_TYPE='com.apple.CoreSimulator.SimDeviceType.iPhone-17',RT_LIST=rtm.LIST,RT_INSTALL=rtm.INSTALL,RT_TIMEOUT=rtm.TIMEOUT)
 exec(compile(raw[a:b],CAP,'exec'),pure.__dict__)
 def mods(r):
  previous=oldmods(r);metal=types.ModuleType('b10_exact_v5');metal.__file__=str(Path(r)/'ci/duo-pose-metal-toolchain-draft/run.py')
  exec(compile(v5.derive(i.exact(Path(r),'ci/duo-pose-metal-toolchain-draft/run.py')),metal.__file__,'exec'),metal.__dict__)
  return (*previous[:4],metal,*previous[5:])
 i.modules=mods;i.SETUP=(*i.SETUP,'runtime');i.KIND=KIND
 def runtime_setup(r,report,modules,log):
  _,_,_,_,_,v,_=modules
  strict=i.module(r,'ci/duo-pose-afterboot-retry-draft/run.py').strict_bounded(i.exact(r,'ci/exact-uuid-cleanup-v2-draft/cleanup.py'))
  def command(label,args,seconds):
   p=strict(args,timeout=seconds,check=False,capture_output=True,text=True);a,b=v.decode(p.stdout),v.decode(p.stderr)
   need(max(len(a.encode()),len(b.encode()))<=128<<10,'bounded private runtime output')
   row=dict(phase='runtime',label=label,argv=args,code=p.returncode,stdout=a,stderr=b)
   report['setupCommands'].append(row);log.write(i.canon(row)+b'\n');log.flush()
   need(type(p.returncode) is int and p.returncode==0,'runtime command failed')
   return a
  def js(label,args,seconds):return json.loads(command(label,args,seconds),object_pairs_hook=v.pairs,parse_constant=v.reject_constant)
  i.phase(report,'runtime');report['runtimeReport']=dict(runtimeInitialStatus='unknown',runtimePostStatus='unknown',runtimeInstallAttempted=False,runtimeReady=False,runtimeModelSupported=False)
  pure.runtime_admit(types.SimpleNamespace(m=types.SimpleNamespace(rt=rtm)),command,js,report['runtimeReport']);i.done(report)
 def setup(r,report,modules,log):oldsetup(r,report,modules,log);runtime_setup(r,report,modules,log)
 i.setup=setup;i.runtime_setup=runtime_setup
 # Same independent prior receiver checks all original commands/evidence.
 text=once(exact(OLD+'/diagnostic.py').decode(),'len(commands)<=16','len(commands)<=19')
 previous=sys.modules.get('invoke');sys.modules['invoke']=i
 try:d=module(OLD+'/diagnostic.py',text)
 finally:
  if previous is None:sys.modules.pop('invoke',None)
  else:sys.modules['invoke']=previous
 verify=d.verify_setup
 def verify_runtime(report,modules):
  v=modules[5];rows=[row for row in report['setupCommands'] if row['phase']=='runtime'];need(rows,'actual runtime command missing')
  def state(row,label):
   need(row['label']==label and row['argv']==rtm.LIST and row['code']==0,'exact runtime inventory command')
   return pure.checked_runtime(rtm,json.loads(row['stdout'],object_pairs_hook=v.pairs,parse_constant=v.reject_constant))
  status,target=state(rows[0],'runtimes')
  if status=='missing':
   need(len(rows)==3 and rows[1]['label']=='runtime-install' and rows[1]['argv']==rtm.INSTALL and rows[1]['code']==0,'one exact absent runtime provision')
   end,target=state(rows[2],'runtimes-post-install');need(end=='ready','exact post-install runtime ready')
   want=dict(runtimeInitialStatus='missing',runtimePostStatus='ready',runtimeInstallAttempted=True,runtimeReady=True,runtimeModelSupported=True)
  else:
   need(status=='ready' and len(rows)==1,'existing runtime unavailable or unexpected install')
   want=dict(runtimeInitialStatus='ready',runtimePostStatus='not-needed',runtimeInstallAttempted=False,runtimeReady=True,runtimeModelSupported=True)
  need(pure.model_supported(target) and report.get('runtimeReport')==want,'actual runtime report mismatch')
 def verify_setup(report,modules):
  verify(report,modules)
  if report.get('diagnosticCompleted') is True:verify_runtime(report,modules)
 d.verify_setup=verify_setup
 return i,d,rtm,pure
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('invoke','classify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--scratch',type=Path);p.add_argument('--proof',type=Path);p.add_argument('--authenticated-proof',type=Path);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args();i,d,_,_=load(a.repo)
 if a.mode=='invoke':need(a.scratch and a.proof,'exact invocation paths');raise SystemExit(i.run(a.repo,a.scratch,a.proof))
 need(a.authenticated_proof and a.run and a.commit,'exact authenticated receiver identity');print(i.canon(d.classify(a.authenticated_proof,a.run,a.commit,a.repo)).decode())
