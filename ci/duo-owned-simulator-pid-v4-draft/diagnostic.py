"""V4 exact same returned PID query inside explicit owned simulator, gated help/ABI."""
import argparse,hashlib,os,re,subprocess as sp,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD='ci/duo-owned-pid-observation-v3-draft/diagnostic.py';OLD_SHA='2846bc2734a33b37657b8e3f6311971aea1d6c80911341b58b54ca76c63a032a'
PROCESS='ci/duo-owned-pid-observation-v3-draft/process_probe.py';PROCESS_SHA='f50b83189be331c93f74b72848ea38685987dced5d355e4ba443c6cbce0e638f'
C_SOURCE='ci/duo-owned-pid-observation-v3-draft/ProcessProbe.c';C_SHA='ea4f385f8f80a30a922cc0dc88efa22443554962415f0a3d522cc28674e5c1b0'
DERIVED='c1cbab1dd7c8770c130f102a33f67a5e430d76d4b1ca78137ecd81c64a56cd31'
FREEZE='8761a01a6a099f3bcc20d7cbfa06ed17321d2e95';TREE='dbf63545a771824a117b7dba4283ca1e0df88200'
ACT='a50ea2e261eb4256cb5c57345bdaee4333fac1bb';ACT_TREE='0a1d32aca7f193551dc42d52171276137835091b'
KIND='duo-post-timeout-owned-app-simulator-pid-os-observation-v4';NAME='DuoPostTimeoutAppSimulatorPIDObservationV4'
SOURCE='ci/duo-owned-simulator-pid-v4-draft'
WORKFLOW='.github/workflows/duo-post-timeout-owned-app-simulator-pid-os-observation-v4-d09.yml'
MESSAGE='Observe exact returned Duo app PID inside owned simulator with spawn help and ABI gate [duo-post-timeout-owned-app-simulator-pid-os-observation-v4]'
PIN='d18e4f44d3fd950434000e551974579bf4d70eaf9180cf98955978180565252b'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def once(s,a,b):need(s.count(a)==1,'exact V3 helper transform anchor');return s.replace(a,b)
def module(raw,p,name):
 m=types.ModuleType(name);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def previous(repo,ref):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',ref) and git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact source checkout')
 for c,t in ((FREEZE,TREE),(ACT,ACT_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact previous source/actual tree');git(repo,'merge-base','--is-ancestor',c,ref)
 folder=OLD.rsplit('/',1)[0];need(git(repo,'ls-tree','-r',ref,'--',folder)==git(repo,'ls-tree','-r',FREEZE,'--',folder)==git(repo,'ls-tree','-r',ACT,'--',folder),'exact immutable V3 source')
 for n,h in ((OLD,OLD_SHA),(PROCESS,PROCESS_SHA),(C_SOURCE,C_SHA)):
  p=repo/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==h and raw==git(repo,'show',ref+':'+n)==git(repo,'show',FREEZE+':'+n),'exact previous diagnostic source')
 p=repo/OLD;old=module(p.read_bytes(),p,'exact_v3_pid_host_observation')
 _,base,_=old.previous(repo,ref);text=old.derive(base);need(sha(text.encode())==DERIVED,'exact derived V3 app helper')
 p=HERE/'namespace_probe.py';need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(p.read_bytes())==PIN,'exact namespace helper')
 ns=module(p.read_bytes(),p,'exact_simulator_namespace_gate')
 return old,text,(repo/PROCESS).read_text(),ns
def derive(text):
 need(sha(text.encode())==DERIVED,'exact immutable V3 app helper')
 a=" report['stage']='fresh-apps';need(BUNDLE not in cmd('fresh-apps',SIM+['listapps',uid],45),'probe app already installed')"
 # Note: this inherited exact listapps absence check is not a new status
 # enumeration; the new observation never performs process/app enumeration.
 s=once(text,a," report['stage']='probe-spawn-help';report['spawnHelpObservation']=namespace.help_review(driver.spawn_help(),CORE)\n"+a)
 s=s.replace('probe-host-process-compile','probe-simulator-process-compile').replace('probe-host-process-artifact','probe-simulator-process-artifact').replace('hostProcessHelper','simulatorProcessHelper').replace('hostProcessArtifact','simulatorProcessArtifact')
 s=s.replace('window,work,app,pid)','window,work,app,pid,uid)').replace('window,work,app,pid,SELF)','window,work,app,pid,uid,SELF)').replace('window,timing,work,app,pid,SELF)','window,timing,work,app,pid,uid,SELF)')
 s=s.replace('def process_sample(self,phase,w,work,app,pid):','def process_sample(self,phase,w,work,app,pid,uid):').replace('process.actual_sample(self,phase,w,work,app,pid,SELF)','process.actual_sample(self,phase,w,work,app,pid,uid,SELF)')
 a='  def process_artifact(self,work):\n   try:row=process.helper_metadata(work,SELF)'
 s=once(s,a,"  def spawn_help(self):return self.command('probe-spawn-help',SIM+['help','spawn'],20)\n"+a)
 a="  def process_artifact(self,work):return self.special('simulatorProcessArtifact')"
 s=once(s,a,"  def spawn_help(self):return self.command('probe-spawn-help',SIM+['help','spawn'],20)\n"+a)
 return s
def load(repo,ref):
 old,text,pt,namespace=previous(repo,ref);m=old.load(repo,ref)
 process=module(namespace.derive_process(pt,sha,once).encode(),Path(repo).resolve()/PROCESS,'exact_v3_pid_inside_simulator')
 process.namespace=namespace;process.SELF=process
 prior_app=m.app;helper=module(derive(text).encode(),Path(prior_app.__file__).resolve(),'exact_v3_app_helper_simulator_context')
 helper.stages=prior_app.stages;helper.SELF=helper;helper.process=process;helper.PROBE_C=Path(repo).resolve()/C_SOURCE;helper.namespace=namespace;helper.CORE=m
 m.KIND=KIND;m.NAME=NAME;m.app=helper;m.Actual,m.Replay=helper.driver_types(m)
 prior=m.replay
 def replay(mod,report,rows,tool):
  result=prior(mod,report,rows,tool)
  result.update(spawnHelpObservation=report.get('spawnHelpObservation'),simulatorProcessHelper=report.get('simulatorProcessHelper'),namespaceCause='not-established')
  return result
 m.replay=replay;return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run','classify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);p.add_argument('--authenticated-proof',type=Path);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args();os.umask(0o077);m=load(a.repo,a.ref)
 if a.mode=='check':m.modules(a.repo,a.ref);print('DUO_POST_TIMEOUT_OWNED_SIMULATOR_PID_OS_OBSERVATION_V4_SOURCE_ONLY_OK')
 elif a.mode=='run':
  need(a.out is not None and os.environ.get('GITHUB_SHA')==a.ref and re.fullmatch('[1-9][0-9]*',os.environ.get('GITHUB_RUN_ID','')),'authorized exact native invocation required')
  m.run(a.repo,a.ref,a.out);raise SystemExit(2)
 else:
  need(a.ref==a.commit and re.fullmatch('[a-f0-9]{40}',a.commit),'exact receipt commit')
  parent=git(a.repo,'show','-s','--format=%P',a.commit).decode().strip()
  need(re.fullmatch('[a-f0-9]{40}',parent) and git(a.repo,'show','-s','--format=%B',a.commit).decode().rstrip('\n')==MESSAGE and git(a.repo,'diff','--no-renames','--name-status',parent,a.commit).decode().strip()=='A\t'+WORKFLOW,'exact one-path activation')
  print(m.canon(m.classify(a.repo,a.ref,a.authenticated_proof,a.run,a.commit)).decode())
