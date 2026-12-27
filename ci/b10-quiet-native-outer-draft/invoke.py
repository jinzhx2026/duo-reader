"""Dormant B10 setup wrapper and exact nested diagnostic sender."""
import argparse,hashlib,json,os,stat,subprocess as sp,sys,time,types
from pathlib import Path
NATIVE='ci/b10-quiet-native-runner-draft';FREEZE='d5764651361f335e6152e507a1995969e722b157';TREE='12797d130359325242a8183e1bfe8090054798ba'
PINS={NATIVE+'/prepare.py':'b08f6d6bbcf1d5231d2569d4963d91a745661106fa8a30d19e2ac1a643295125',NATIVE+'/state_replay.py':'51527b17fd59877588ba81cd402796c3b640c7bb86dde5ea89c4b6548276b137',NATIVE+'/lifecycle.py':'493afd8ee02a809b5bf44578582ace0f74137119c4f3e60e5e2940dd7fc4258b',NATIVE+'/receipt.py':'bee6199b036d12f73cbdb3d8616a9f9897ff2c24bd1362e2aadc4ac4d8f4b2ee','ci/compile_inner_ticks.py':'bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4','ci/duo-pose-metal-toolchain-draft/run.py':'337a6ffffed3198f9dde1b31bddd7e1fa436251e604757e7c62ba4789d0aad05','ci/duo-pose-afterboot-retry-draft/run.py':'9adc991d3d3691675c7815f69a936ec899c5d732b556507b3ebb4730c42e311b','ci/exact-uuid-cleanup-v2-draft/cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f','ci/archive-live-host-draft/host.py':'944a4844e2176b86a91bf827d4d1aa096329a7bbfb84953945d8aa4c26e66699'}
KIND='b10-phone-cover-policy-outer-v1';SCOPE='ordinary-phone-cover-policy-00-01-only';SETUP=('xcode','metal','metal-link','generator-fetch','generator-install')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n):
 path=repo/n;raw=path.read_bytes();need(path.resolve()==path and path.is_file() and path.stat().st_nlink==1 and sha(raw)==PINS[n] and raw==git(repo,'show','HEAD:'+n),'exact tracked source '+n);return raw
def module(repo,n):
 m=types.ModuleType('b10_outer_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(exact(repo,n),m.__file__,'exec'),m.__dict__);return m
def modules(repo):
 repo=Path(repo).resolve();need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact source freeze');git(repo,'merge-base','--is-ancestor',FREEZE,'HEAD');need(git(repo,'ls-tree','-r','HEAD','--',NATIVE)==git(repo,'ls-tree','-r',FREEZE,'--',NATIVE),'exact native package tree')
 old={n:sys.modules.get(n) for n in ('prepare','state_replay','lifecycle')};paths=list(sys.path)
 try:
  for n in old:sys.modules[n]=module(repo,NATIVE+'/'+n+'.py')
  life=sys.modules['lifecycle'];sr=sys.modules['state_replay'];rec=module(repo,NATIVE+'/receipt.py')
 finally:
  sys.path[:]=paths
  for n,v in old.items():
   if v is None:sys.modules.pop(n,None)
   else:sys.modules[n]=v
 return life,sr,rec,module(repo,'ci/compile_inner_ticks.py'),module(repo,'ci/duo-pose-metal-toolchain-draft/run.py'),module(repo,'ci/exact-uuid-cleanup-v2-draft/cleanup.py'),module(repo,'ci/archive-live-host-draft/host.py')
def error(exc):
 out=dict(type=type(exc).__name__,detail=str(exc)[:512])
 if isinstance(exc,sp.CalledProcessError):out['returnCode']=exc.returncode
 if isinstance(exc,sp.TimeoutExpired) and type(exc.timeout) in (int,float):out['timeoutSeconds']=exc.timeout
 return out
def done(report,status='ok',exc=None):
 rows=report['setupLedger']
 if not rows or 'end' in rows[-1]:return
 row=rows[-1];row.update(end=time.time(),status=status)
 if exc is not None:row['error']=error(exc)
def phase(report,name):
 done(report);report['setupLedger'].append(dict(phase=name,start=time.time()))
def tail(path,cap=128<<10):
 try:
  path=Path(path);need(path.resolve()==path,'unsafe setup log');fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
  with os.fdopen(fd,'rb') as f:
   a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1,'unsafe log');f.seek(max(0,a.st_size-cap));raw=f.read(cap+1);z=os.fstat(f.fileno());need(len(raw)<=cap and (a.st_size,a.st_mtime_ns,a.st_ino)==(z.st_size,z.st_mtime_ns,z.st_ino),'changed setup log')
  import base64
  return dict(status='available',size=a.st_size,tailBytes=len(raw),tailSHA256=sha(raw),base64=base64.b64encode(raw).decode(),truncated=a.st_size>len(raw))
 except FileNotFoundError:return {'status':'absent'}
 except Exception:return {'status':'unavailable'}
def setup(repo,report,mods,log):
 _,sr,_,c,metal,v,h=mods
 strict=module(repo,'ci/duo-pose-afterboot-retry-draft/run.py').strict_bounded(exact(repo,'ci/exact-uuid-cleanup-v2-draft/cleanup.py'))
 def emit(row):
  need(type(row['stdout']) is type(row['stderr']) is str and max(len(row['stdout'].encode()),len(row['stderr'].encode()))<=128<<10,'private setup output bound')
  entry=dict(phase=report['setupLedger'][-1]['phase'],**row);report['setupCommands'].append(entry);log.write(canon(entry)+b'\n');log.flush()
 def bounded(*cmd,read=False,data=None,optional=False):
  need(data is None and '-downloadComponent' not in cmd and '-downloadPlatform' not in cmd,'unexpected setup input or extra download')
  x=strict(list(cmd),timeout=120,check=False,capture_output=True,text=True);a,b=v.decode(x.stdout),v.decode(x.stderr)
  emit(dict(label='setup-command',argv=list(cmd),code=x.returncode,stdout=a,stderr=b))
  if x.returncode and not optional:raise sp.CalledProcessError(x.returncode,cmd)
  return a.strip() if read else x.returncode==0
 c.run=bounded
 phase(report,'xcode');c.xcode()
 phase(report,'metal');report['metalReport']=dict(metalInitialStatus='unknown',metalInstallAttempted=False,metalPostStatus='unknown',metalReady=False);metal.ensure_metal(v,strict,emit,report['metalReport'])
 phase(report,'metal-link');c.metal()
 report['linkProof']={n:sr.blob(h.read(repo.parent,repo.parent/n,1<<20),1<<20) for n in ('probe.metal','probe.air','probe.metallib')}
 phase(report,'generator-fetch');c.generator_fetch();report['generatorArchiveSHA256']=sha(h.read(repo.parent,repo.parent/'xcodegen.zip',60000000))
 phase(report,'generator-install');c.generator_install();done(report)
def fresh_report():return dict(kind=KIND,scope=SCOPE,productEvidence=False,recordingAttempted=False,opticalEvidence=False,physicalDeviceEvidence=False,systemSettingChanged=False,diagnosticCompleted=False,setupLedger=[],setupCommands=[],metalReport={},native=None)
def run(repo,scratch,proof):
 repo,scratch,proof=map(lambda x:Path(x).resolve(),(repo,scratch,proof));need(Path.cwd().resolve()==repo and scratch.is_dir() and not proof.exists() and not scratch.is_relative_to(repo) and not proof.is_relative_to(repo) and not proof.is_relative_to(scratch),'fresh disjoint sender paths')
 os.umask(0o077);mods=modules(repo);life,sr,rec,c,metal,v,h=mods;out=scratch/'native';build=scratch/'build';logpath=scratch/'setup.log';report=fresh_report()
 try:
  with logpath.open('xb') as log:setup(repo,report,mods,log)
  os.environ['PATH']=str(repo.parent/'xcodegen-dist/xcodegen/bin')+':'+os.environ['PATH'];need(life.diagnostic(repo,build,out)==2,'unexpected diagnostic return')
  raw=h.read(out,out/'checks.json',32<<20);native=json.loads(raw,object_pairs_hook=life.modules(repo,git(repo,'rev-parse','HEAD').decode().strip())[2].pairs);need(type(native) is dict and native.get('kind')==life.KIND,'exact nested native diagnostic')
  report['native']=native;report['diagnosticCompleted']=native.get('diagnosticCompleted') is True
 except Exception as exc:
  done(report,'error',exc);report.update(blocker=type(exc).__name__,outerError=error(exc),setupLogTail=tail(logpath),diagnosticCompleted=False)
 raw=canon(report)
 if len(raw)>32<<20:
  report=fresh_report();report.update(blocker='DiagnosticSizeCap',outerError=dict(type='DiagnosticSizeCap',detail='bounded setup/native payload exceeded cap'));raw=canon(report)
 proof.mkdir(mode=0o700);h.store(proof,proof/'checks.json',raw,32<<20)
 h.store(proof,proof/'run.log',b'B10 phone diagnostic only; no optical/product/OS-on pass.\n',1024)
 if os.path.lexists(out/'toolchain.txt'):h.store(proof,proof/'toolchain.txt',h.read(out,out/'toolchain.txt',1024),1024)
 need({'checks.json','run.log'}<={x.name for x in proof.iterdir()}<={'checks.json','run.log','toolchain.txt'},'exact diagnostic transfer');return 2
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--scratch',type=Path,required=True);p.add_argument('--proof',type=Path,required=True);a=p.parse_args();raise SystemExit(run(a.repo,a.scratch,a.proof))
