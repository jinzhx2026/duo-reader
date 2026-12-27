"""Dormant A09 independent host-only runner. No application build or simulator/device commands."""
import argparse,hashlib,os,platform,re,stat,subprocess as sp,sys,tempfile
from pathlib import Path
PLAN='ci/a09-continuous-host-plan-draft/plan.py'
PLAN_SHA='2a50ae3d8936385d6245145ee80289ae588e2cdc189e382dce2802517aa0bf27'
BOUND='ci/a06-owned-cold-native-draft/bound.py'
BOUND_SHA='a70e2a320f55e7fce85b7f15d58e25b17b0544208e39b0e3bd8c29c1758072a3'
DEV='/Applications/Xcode_27.3.app/Contents/Developer'
MARKERS=('A09_CONTINUOUS_TAIL_SYNTHETIC_CORETEXT_OK','A09_CONTINUOUS_TAIL_GRAPHICS_STATE_SYNTHETIC_OK')
HOST_FILES={'ContinuousTailAudit.swift':'9b60961ac0c23d9837b8ca3bc49fe34c5e8d2b1bb004411da22ef56a644fedb4','Probe.swift':'d6cdba0e59d30e247e919f67cde92e9f7320802bfb8ef22047d073b1156b962f','GraphicsStateProbe.swift':'f6c01c662850dc824b19d339969a6d31d6c7600ceeee36599c0f804591d879a8'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def stable(p):
 st=p.lstat();need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and 0<st.st_size<=32<<20 and p.resolve()==p,'unsafe source or executable')
 raw=p.read_bytes();end=p.lstat();need((st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)==(end.st_dev,end.st_ino,end.st_size,end.st_mtime_ns),'unstable file');return sha(raw)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=90)
def check(repo,ref):
 need(re.fullmatch('[0-9a-f]{40}',ref) and git(repo,'rev-parse','HEAD').decode().strip()==ref and not git(repo,'status','--porcelain','--untracked-files=all'),'exact clean detached source')
 for n,h in ((PLAN,PLAN_SHA),(BOUND,BOUND_SHA)):
  need(stable(repo/n)==h and sha(git(repo,'show',ref+':'+n))==h,'pinned helper source')
def phase_commands(mac,sim):
 common=['xcrun','--sdk','macosx','swiftc','-swift-version','5','-sdk',str(mac),'-Onone','-parse-as-library','-framework','Foundation','-framework','CoreGraphics','-framework','CoreText','ContinuousTailAudit.swift']
 return ((('compile-tail',300,[*common,'Probe.swift','-o','a09-tail-host']),('probe-tail',120,['./a09-tail-host'],MARKERS[0])),
         (('compile-state',300,[*common,'GraphicsStateProbe.swift','-o','a09-tail-state-host']),('probe-state',120,['./a09-tail-state-host'],MARKERS[1])),
         ('simulator-helper-typecheck',300,['xcrun','--sdk','iphonesimulator','swiftc','-swift-version','5','-target','arm64-apple-ios27.3-simulator','-sdk',str(sim),'-typecheck','ContinuousTailAudit.swift']))
def run_phases(mac,sim,invoke,digest):
 outcomes={}
 for compile_,probe in phase_commands(mac,sim)[:2]:
  n,seconds,cmd=compile_;rc,_=invoke(n,seconds,cmd);outcomes[n]=rc==0
  pn,ps,pc,marker=probe
  if rc==0:
   before=digest(cmd[-1]);rc,stdout=invoke(pn,ps,pc)
   outcomes[pn]=rc==0 and stdout.splitlines().count(marker)==1 and digest(cmd[-1])==before
  else:outcomes[pn]=False
 n,seconds,cmd=phase_commands(mac,sim)[2];rc,_=invoke(n,seconds,cmd);outcomes[n]=rc==0
 return outcomes
def main():
 ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['check','run']);ap.add_argument('--ref',required=True);ap.add_argument('--out',type=Path)
 a=ap.parse_args();repo=Path.cwd().resolve();check(repo,a.ref)
 sp.run([sys.executable,'-I','-B',PLAN,'check','--repo',str(repo),'--ref',a.ref],cwd=repo,check=True,timeout=180)
 if a.mode=='check':need(a.out is None,'no output in source check');return 0
 need(platform.system()=='Darwin' and platform.machine()=='arm64' and os.environ.get('DEVELOPER_DIR')==DEV,'exact native runner only')
 def query(*args):return sp.check_output(args,timeout=30,text=True).strip()
 need(query('xcodebuild','-version')=='Xcode 27.3\nBuild version 27C47','exact Xcode')
 need(query('xcrun','--sdk','iphonesimulator','--show-sdk-version')=='27.3','exact simulator SDK')
 mac=Path(query('xcrun','--sdk','macosx','--show-sdk-path')).resolve();sim=Path(query('xcrun','--sdk','iphonesimulator','--show-sdk-path')).resolve()
 need(mac.is_relative_to(Path(DEV).resolve()) and sim.is_relative_to(Path(DEV).resolve()),'exact SDK path')
 out=a.out;need(out is not None and out.is_absolute() and out.parent.resolve()==out.parent and not os.path.lexists(out) and not out.is_relative_to(repo),'fresh external private output')
 os.umask(0o077);out.mkdir(mode=0o700)
 with (out/'toolchain.txt').open('x') as f:f.write(query('xcodebuild','-version')+'\nmacOS SDK '+query('xcrun','--sdk','macosx','--show-sdk-version')+'\n'+query('xcrun','swiftc','-version')+'\n')
 stage=out/'host';sp.run([sys.executable,'-I','-B',PLAN,'stage-host','--repo',str(repo),'--ref',a.ref,'--out',str(stage)],cwd=repo,check=True,timeout=180)
 def sources():return {n:stable(stage/n) for n in HOST_FILES}
 need(sources()==HOST_FILES,'exact prepared synthetic host input')
 def invoke(name,seconds,cmd):
  with (out/(name+'.log')).open('x') as f:p=sp.run([sys.executable,'-I','-B',str(repo/BOUND),str(seconds),*cmd],cwd=stage,stdout=f,stderr=sp.STDOUT,timeout=seconds+25)
  q=out/(name+'.log');need(q.stat().st_size<=4<<20,'private log bound');return p.returncode,q.read_text(errors='replace')
 outcomes=run_phases(mac,sim,invoke,lambda n:stable(stage/n));need(sources()==HOST_FILES,'prepared files unchanged')
 import json
 with (out/'result.json').open('x') as f:json.dump({'kind':'A09-CORETEXT-HOST-ONLY-1','commit':a.ref,'outcomes':outcomes,'nativeUI':False,'productAcceptance':False},f,sort_keys=True)
 if all(outcomes.values()):print('A09_CORETEXT_HOST_ONLY_AND_SIMULATOR_TYPECHECK_OK');return 0
 return 1
if __name__=='__main__':raise SystemExit(main())
