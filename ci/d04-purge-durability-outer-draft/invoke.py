"""Separate exact D04 purge durability lifecycle diagnostic instrumentation. No auto native."""
import argparse,base64,hashlib,importlib.util,json,os,re,stat,subprocess as sp,sys,time,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
NATIVE='ci/d04-purge-durability-native-draft'
FREEZE='aa04f94d15169fa9c9ee2a7a3e09982685c7bb5a';FREEZE_TREE='c9e4f99d5f0ed553728eb5c6961b1fb53bd26b30'
LIFE_SHA='83b9ccd7bad87299377a65cdacba51a1ef43dd9f9d152da853ebfae046bab829'
BRIDGE_SHA='cda3bbc4edc95a1eb7af2f6d1d0e7eb1afdc032cb3136e54dea80130918477d6'
RECEIPT_SHA='f3186a7e1402b1822175c4e631f34df581fa179a7c8f6ba986ebfa0e52fc7bdf'
COMPILER='ci/compile_inner_ticks.py';COMPILER_SHA='bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4'
KIND='d04-synthetic-purge-durability-diagnostic-v2'
GLOBAL=('toolchain','runtime','source','create-first','xcodegen','build','artifacts','case-success','case-success-postcheck','case-rollback','case-rollback-postcheck')
CASE=('lease','boot','install','seed','test-start','nonce','test-finish','summary-replay','cleanup')
SETUP=('xcode','generator-fetch','generator-install')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=False).encode()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n,h):
 p=repo/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==h and raw==git(repo,'show','HEAD:'+n),'exact tracked source '+n);return raw
def once(text,a,b):need(text.count(a)==1,'exact native diagnostic anchor '+a[:60]);return text.replace(a,b,1)
def err(exc):
 d={'type':type(exc).__name__,'detail':str(exc)[:1200]}
 if isinstance(exc,sp.CalledProcessError):d['returnCode']=exc.returncode
 if isinstance(exc,sp.TimeoutExpired) and type(exc.timeout) in (int,float):d['timeoutSeconds']=exc.timeout
 return d
def done(report,status='ok',exc=None):
 rows=report.setdefault('phaseLedger',[])
 if not rows or 'end' in rows[-1]:return
 row=rows[-1];row.update(end=time.time(),status=status)
 if exc is not None:row['error']=err(exc)
def phase(report,name):
 done(report);report.setdefault('phaseLedger',[]).append(dict(phase=name,start=time.time()))
def tail(path,cap=128<<10):
 """Bounded last bytes of exact owned native log, private only; uncertainty explicit."""
 try:
  path=Path(path);need(path.resolve()==path,'unsafe log path')
  fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
  with os.fdopen(fd,'rb') as f:
   a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1,'unsafe log member');f.seek(max(0,a.st_size-cap));raw=f.read(cap+1);z=os.fstat(f.fileno())
   need(len(raw)<=cap and a.st_size==z.st_size and a.st_mtime_ns==z.st_mtime_ns and a.st_ino==z.st_ino,'changed owned log')
  return dict(status='available',size=a.st_size,tailBytes=len(raw),tailSHA256=sha(raw),base64=base64.b64encode(raw).decode(),truncated=a.st_size>len(raw))
 except FileNotFoundError:return {'status':'absent'}
 except Exception:return {'status':'unavailable'}
def derive(raw):
 need(sha(raw)==LIFE_SHA,'exact prior lifecycle')
 x=raw.decode()
 x=once(x,"report=dict(kind=kind,case=case,syntheticSeed=True,complete=False)","report=dict(kind=kind,case=case,syntheticSeed=True,complete=False,phaseLedger=[])")
 x=once(x,"  u=lease.udid or lease.create();report.update(udid=u,name=lease.name)","  phase(report,'lease');u=lease.udid or lease.create();report.update(udid=u,name=lease.name)")
 x=once(x,"  lease.cmd('boot',u,timeout=90);","  phase(report,'boot');lease.cmd('boot',u,timeout=90);")
 x=once(x,"  lease.cmd('install',u,str(paths[b.BUNDLE]),timeout=120)","  phase(report,'install');lease.cmd('install',u,str(paths[b.BUNDLE]),timeout=120)")
 x=once(x,"  native=b.native_class(g,h)(lease,pins['apps'],pins['pluginSHA256'],time.time());","  phase(report,'seed');native=b.native_class(g,h)(lease,pins['apps'],pins['pluginSHA256'],time.time());")
 x=once(x,"  start=time.time()\n  with logpath.open","  phase(report,'test-start');start=time.time()\n  with logpath.open")
 x=once(x,"  host=b.Host(h,f,native,kind,container,executable,caseout,test,time.monotonic()+1500);rows=host.run()","  phase(report,'nonce');host=b.Host(h,f,native,kind,container,executable,caseout,test,time.monotonic()+1500);rows=host.run()")
 x=once(x,"  b.need(test.wait(timeout=120)==0,","  phase(report,'test-finish');b.need(test.wait(timeout=120)==0,")
 x=once(x,"  raw=h.read(caseout,logpath,16<<20);invocation(raw,case,u)","  phase(report,'summary-replay');raw=h.read(caseout,logpath,16<<20);invocation(raw,case,u)")
 x=once(x,"  report.update(summary=b.blob(summary),tree=b.blob(tree),xctest=b.blob(raw),complete=True)\n except Exception as exc:report['blocker']=type(exc).__name__\n finally:","  report.update(summary=b.blob(summary),tree=b.blob(tree),xctest=b.blob(raw),complete=True);done(report)\n except Exception as exc:report['blocker']=type(exc).__name__;done(report,'error',exc)\n finally:\n  phase(report,'cleanup')")
 x=once(x,"  try:report['cleanup']=lease.cleanup()\n  except Exception:report['cleanup']={'cleanupConfirmed':False}\n return report","  try:report['cleanup']=lease.cleanup()\n  except Exception as exc:report['cleanup']={'cleanupConfirmed':False};done(report,'error',exc)\n  else:done(report,'ok' if report.get('testGroupCleaned') is True and b.canon(report['cleanup'])==b.canon(b.STRICT) else 'error')\n  if report.get('complete') is not True or report.get('testGroupCleaned') is not True or b.canon(report.get('cleanup'))!=b.canon(b.STRICT):report['failureLogTail']=tail(logpath)\n return report")
 x=once(x,"kind='d04-synthetic-purge-durability-diagnostic-v1'","kind='"+KIND+"',phaseLedger=[],setupLedger=setup_ledger")
 x=once(x,"  tools=command(v,['xcodebuild','-version'])","  phase(report,'toolchain');tools=command(v,['xcodebuild','-version'])")
 x=once(x,"  runtimes=b.obj(command(v,[*b.SIM,'list','runtimes','-j']))","  phase(report,'runtime');runtimes=b.obj(command(v,[*b.SIM,'list','runtimes','-j']))")
 x=once(x,"  ref=b.git(repo,'rev-parse','HEAD').decode().strip();rows,m=pre.render(repo,ref);","  phase(report,'source');ref=b.git(repo,'rev-parse','HEAD').decode().strip();rows,m=pre.render(repo,ref);")
 x=once(x,"  lease=b.Lease(v);u=lease.create()","  phase(report,'create-first');lease=b.Lease(v);u=lease.create()")
 x=once(x,"   sp.run(['xcodegen','generate'],","   phase(report,'xcodegen');sp.run(['xcodegen','generate'],")
 x=once(x,"   sp.run(['xcodebuild','build-for-testing',","   phase(report,'build');sp.run(['xcodebuild','build-for-testing',")
 x=once(x,"  after=scope(repo,build,source,gen,True);","  phase(report,'artifacts');after=scope(repo,build,source,gen,True);")
 x=once(x,"  for kind in f.KINDS:\n   if lease is None:","  for kind in f.KINDS:\n   phase(report,'case-'+kind)\n   if lease is None:")
 x=once(x,"   b.need(artifacts(repo,build,e,p)[2]==pins and files(build,m,source,fl)==filelists and scope(repo,build,source,gen,True)==after,'actual source/binary drift after case')","   phase(report,'case-'+kind+'-postcheck');b.need(artifacts(repo,build,e,p)[2]==pins and files(build,m,source,fl)==filelists and scope(repo,build,source,gen,True)==after,'actual source/binary drift after case')")
 x=once(x,"  report['diagnosticCompleted']=True\n except Exception as exc:report['blocker']=type(exc).__name__\n finally:\n  if lease is not None:\n   try:report['partialCleanup']=lease.cleanup()\n   except Exception:report['partialCleanup']={'cleanupConfirmed':False}","  report['diagnosticCompleted']=True;done(report)\n except Exception as exc:report['blocker']=type(exc).__name__;done(report,'error',exc)\n finally:\n  if lease is not None:\n   phase(report,'partial-cleanup')\n   try:report['partialCleanup']=lease.cleanup()\n   except Exception as exc:report['partialCleanup']={'cleanupConfirmed':False};done(report,'error',exc)\n   else:done(report,'ok' if b.canon(report['partialCleanup'])==b.canon(b.STRICT) else 'error')\n  if report['diagnosticCompleted'] is not True:report['failureLogTails']={n:tail(out/n) for n in ('build.log','success/xctest.log','rollback/xctest.log')}")
 return x
def load(repo,setup=None):
 repo=Path(repo).resolve();need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==FREEZE_TREE,'exact official bridge freeze');git(repo,'merge-base','--is-ancestor',FREEZE,'HEAD')
 need(git(repo,'ls-tree','-r','HEAD','--',NATIVE)==git(repo,'ls-tree','-r',FREEZE,'--',NATIVE),'exact full bridge source tree')
 raw=exact(repo,NATIVE+'/lifecycle.py',LIFE_SHA);bridge=exact(repo,NATIVE+'/bridge.py',BRIDGE_SHA)
 b=types.ModuleType('bridge');b.__file__=str(repo/NATIVE/'bridge.py');exec(compile(bridge,b.__file__,'exec'),b.__dict__);prior=sys.modules.get('bridge');sys.modules['bridge']=b
 try:
  life=types.ModuleType('d04_instrumented_life');life.__file__=str(repo/NATIVE/'lifecycle.py');life.__dict__.update(phase=phase,done=done,tail=tail,setup_ledger=setup or []);exec(compile(derive(raw),life.__file__,'exec'),life.__dict__)
 finally:
  if prior is None:sys.modules.pop('bridge',None)
  else:sys.modules['bridge']=prior
 return b,life
def compiler(repo,report,log):
 """Exact original toolchain/XcodeGen functions, only bounded diagnostic subprocess wrapper."""
 raw=exact(repo,COMPILER,COMPILER_SHA);m=types.ModuleType('exact_compile_setup');m.__file__=str(repo/COMPILER);exec(compile(raw,m.__file__,'exec'),m.__dict__)
 b,_=load(repo);v=b.modules(repo)[3]
 def bounded(*cmd,read=False,data=None,optional=False):
  need(data is None,'unexpected setup stdin')
  p=v.bounded_run(list(cmd),timeout=120,check=False,capture_output=True,text=True)
  # Setup logs are private, bounded on disk; no raw public output.
  for label,raw in (('stdout',p.stdout),('stderr',p.stderr)):
   log.write((label+' '+str(len(raw))+' bytes\n').encode());log.write(raw[-(128<<10):]);log.write(b'\n');log.flush()
  if p.returncode and not optional:raise sp.CalledProcessError(p.returncode,cmd,p.stdout,p.stderr)
  return p.stdout.decode().strip() if read else p.returncode==0
 m.run=bounded
 for name,fn in zip(SETUP,(m.xcode,m.generator_fetch,m.generator_install)):phase(report,name);fn()
 done(report)
def run(repo,scratch,proof):
 repo,scratch,proof=map(lambda p:Path(p).resolve(),(repo,scratch,proof));need(Path.cwd().resolve()==repo and scratch.is_dir() and not proof.exists() and not scratch.is_relative_to(repo) and not proof.is_relative_to(repo) and not proof.is_relative_to(scratch),'fresh disjoint sender paths')
 old=os.umask(0o077);setup={};out=scratch/'native';build=scratch/'build';logpath=scratch/'setup.log'
 try:
  b,life=load(repo,setup.setdefault('phaseLedger',[]));need(exact(repo,NATIVE+'/receipt.py',RECEIPT_SHA),'exact transfer support')
  try:
   with logpath.open('xb') as log:compiler(repo,setup,log)
   life.setup_ledger=setup['phaseLedger'];os.environ['PATH']=str(repo.parent/'xcodegen-dist/xcodegen/bin')+':'+os.environ['PATH']
   need(life.diagnostic(repo,build,out)==2,'unexpected diagnostic status')
  except Exception as exc:
   done(setup,'error',exc)
   if not out.exists():out.mkdir(mode=0o700)
   if not (out/'checks.json').exists():
    fallback=dict(kind=KIND,scope='synthetic-purge-normal-stop-relaunch-state-only',syntheticSeed=True,productEvidence=False,recordingAttempted=False,visual='not-evaluated',crashConsistency='not-evaluated',diagnosticCompleted=False,cases=[],phaseLedger=[],setupLedger=setup.get('phaseLedger',[]),blocker=type(exc).__name__,outerError=err(exc),failureLogTails={'setup.log':tail(logpath)})
    (out/'checks.json').write_bytes(canon(fallback))
   if not (out/'run.log').exists():(out/'run.log').write_bytes(b'D04 outer incomplete diagnostic; no product pass.\n')
  h=b.modules(repo)[4];proof.mkdir(mode=0o700)
  for n in ('checks.json','run.log','toolchain.txt'):
   if os.path.lexists(out/n):h.store(proof,proof/n,h.read(out,out/n,32<<20),32<<20)
  need({'checks.json','run.log'}<={x.name for x in proof.iterdir()}<={'checks.json','run.log','toolchain.txt'},'exact diagnostic transfer scope')
  return 2
 finally:os.umask(old)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--scratch',type=Path,required=True);p.add_argument('--proof',type=Path,required=True);a=p.parse_args();raise SystemExit(run(a.repo,a.scratch,a.proof))
