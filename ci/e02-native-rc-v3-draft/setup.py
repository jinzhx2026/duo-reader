"""Only exact existing E02 setup gates strengthened; never calls native runner."""
import argparse,hashlib,json,os,subprocess as sp,sys,types
from pathlib import Path
V2='ci/f02-f03-host-execution-v2-draft/invoke.py';METAL='ci/duo-pose-metal-toolchain-draft/run.py';V5='ci/duo-pose-metal-prefix-v5-draft/run.py';RT='ci/duo-pose-runtime-install-draft/run.py';CAP='ci/coredevice-phone-capability-runtime-v2-draft/diagnostic.py';C='ci/compile_inner_ticks.py';COLLECT='ci/exact-uuid-cleanup-v2-draft/cleanup.py'
PINS={V2:'e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d',METAL:'337a6ffffed3198f9dde1b31bddd7e1fa436251e604757e7c62ba4789d0aad05',V5:'f5db230ec012cfdbefc1b6d76157f439039c723113970419a3acf06bb99a0d86',RT:'d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649',CAP:'cdceb727244f297813599ca8f45657ffbf48dac209e47f80780083c6164d506f',C:'bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4',COLLECT:'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n):
 p=repo/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and hashlib.sha256(raw).hexdigest()==PINS[n] and raw==git(repo,'show','HEAD:'+n),'exact setup support '+n);return raw
def mod(repo,n,raw=None):
 m=types.ModuleType('e02_rc_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(exact(repo,n) if raw is None else raw,m.__file__,'exec'),m.__dict__);return m
def modules(repo):
 repo=Path(repo).resolve();v=mod(repo,V2);v5=mod(repo,V5);metal=mod(repo,METAL,v5.derive(exact(repo,METAL)))
 c=mod(repo,C);collector=mod(repo,COLLECT);rt=mod(repo,RT)
 raw=exact(repo,CAP).decode();a=raw.index('def checked_runtime(');b=raw.index('def derive(',a)
 pure=types.ModuleType('e02_exact_phone_runtime_gate');pure.__dict__.update(_need=need,RT=rt.RT,MODEL_TYPE='com.apple.CoreSimulator.SimDeviceType.iPhone-17',RT_LIST=rt.LIST,RT_INSTALL=rt.INSTALL,RT_TIMEOUT=rt.TIMEOUT)
 exec(compile(raw[a:b],str(repo/CAP),'exec'),pure.__dict__)
 return v,metal,c,collector,rt,pure
def setup(phase,mods,runner=None):
 v,metal,c,collector,rt,pure=mods;run=runner or collector.bounded_run
 def bounded(*argv,read=False,data=None,optional=False):
  # Existing E02 helpers cannot trigger an additional generic component/runtime
  # install. Only exact V5 and exact ordinary runtime gate can do so.
  need(data is None and '-downloadComponent' not in argv and '-downloadPlatform' not in argv,'unexpected generic setup download')
  r=run(list(argv),timeout=120,check=False,capture_output=True,text=True)
  out=collector.decode(r.stdout);collector.decode(r.stderr)
  if r.returncode and not optional:raise sp.CalledProcessError(r.returncode,argv)
  return out.strip() if read else r.returncode==0
 def command(label,argv,seconds):
  p=run(argv,timeout=seconds,check=False,capture_output=True,text=True);a,b=collector.decode(p.stdout),collector.decode(p.stderr)
  need(p.returncode==0,'exact setup command failed: '+label);return a
 previous=c.run;c.run=bounded
 try:
  if phase=='toolchain':
   need(os.environ.get('DEVELOPER_DIR')==v.DEVELOPER,'exact selected developer environment')
   c.xcode() # existing uname/Xcode version/iOS SDK version checks unchanged.
   dev=command('developer',[sys.executable,'-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER],30).strip()
   need(v.developer_valid(dev),'exact selected canonical/observed RC developer')
   sdk=command('sdk',['xcrun','--sdk','iphonesimulator','--show-sdk-path'],30).strip()
   need(sdk==dev+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk','exact selected iOS simulator SDK')
   need(v.swift_valid(command('swift',['xcrun','--sdk','iphonesimulator','swiftc','--version'],30).strip()),'actual Apple arm64 Swift')
  elif phase=='metal':
   # Exact prior actual tested Metal V5 predicate and single official install.
   flags=dict(metalInitialStatus='unknown',metalPostStatus='unknown',metalInstallAttempted=False,metalReady=False)
   metal.ensure_metal(collector,run,lambda _:None,flags);need(flags['metalReady'] is True,'exact Metal readiness')
   c.metal() # old no-cache probe, actual compile/link/positive output preserved.
  elif phase=='generator':
   c.generator_fetch();c.generator_install() # unchanged pinned archive/version.
  elif phase=='runtime':
   flags=dict(runtimeInitialStatus='unknown',runtimePostStatus='unknown',runtimeInstallAttempted=False,runtimeReady=False,runtimeModelSupported=False)
   def js(label,argv,seconds):return json.loads(command(label,argv,seconds),object_pairs_hook=collector.pairs,parse_constant=collector.reject_constant)
   pure.runtime_admit(types.SimpleNamespace(m=types.SimpleNamespace(rt=rt)),command,js,flags)
   need(flags['runtimeReady'] is True and flags['runtimeModelSupported'] is True,'exact ordinary phone runtime ready')
  else:raise ValueError('unknown setup phase')
 finally:c.run=previous
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('phase',choices=('toolchain','metal','generator','runtime'));p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
 setup(a.phase,modules(a.repo))
