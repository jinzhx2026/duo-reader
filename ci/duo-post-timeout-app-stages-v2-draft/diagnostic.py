"""Exact timeout app V1 plus passive app-stage observations, never a retry/longer wait."""
import argparse,hashlib,os,re,subprocess as sp,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD='ci/duo-post-timeout-app-capability-draft/diagnostic.py';OLD_SHA='920d5d6b8905c2afd69dc92271505b99707b102a9161d1b46e289137a36f1045'
HELPER='ci/duo-post-timeout-app-capability-draft/app_probe.py';HELPER_SHA='77ea5d00339e35084cd948ed468e99694fa53bdbb14484081e1d30aa4fd45d39'
FREEZE='713bd11c05706561196b71195b9cda7e235c1773';TREE='31e656c8bd508893f0d072daa3508077f633f2de'
ACT='4214b0ef40419f1e2b56d93ae86a6a4386d142f3';ACT_TREE='31fb4eadc38aef1daa8cb1ea40e2e5645397e43c'
KIND='duo-post-timeout-owned-app-passive-stages-v2';NAME='DuoPostTimeoutAppStagesV2'
SOURCE='ci/duo-post-timeout-app-stages-v2-draft'
WORKFLOW='.github/workflows/duo-post-timeout-owned-app-passive-stages-v2-d09.yml'
MESSAGE='Observe passive tiny Duo app lifecycle stages after actual bootstatus timeout [duo-post-timeout-owned-app-passive-stages-v2]'
PINS={'AppDelegate.swift':'dd6dbdc380d7091a154c96da2330119ebef42b22b012fc10afd04c88d4866421','project.yml':'b402055fe62aaf5caea9e27de3f6ee134fe29640e17a2487e0bde94fbe207db8','stages.py':'a8042cbd802886f3ade16c7c5151ade807d1b514578f25a318dd23d25d4f5c71'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def once(s,a,b):need(s.count(a)==1,'exact V1 transform anchor');return s.replace(a,b)
def module(raw,p,name):
 m=types.ModuleType(name);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def previous(repo,ref):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',ref) and git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact source checkout')
 for c,t in ((FREEZE,TREE),(ACT,ACT_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact V1 source/actual tree');git(repo,'merge-base','--is-ancestor',c,ref)
 folder=OLD.rsplit('/',1)[0];need(git(repo,'ls-tree','-r',ref,'--',folder)==git(repo,'ls-tree','-r',FREEZE,'--',folder)==git(repo,'ls-tree','-r',ACT,'--',folder),'exact immutable V1 source folder')
 for n,h in ((OLD,OLD_SHA),(HELPER,HELPER_SHA)):
  p=repo/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==h and raw==git(repo,'show',ref+':'+n)==git(repo,'show',FREEZE+':'+n),'exact V1 source file')
 for n,h in PINS.items():
  p=HERE/n;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(p.read_bytes())==h,'exact passive source '+n)
 p=repo/OLD;old=module(p.read_bytes(),p,'exact_v1_timeout_app')
 p=HERE/'stages.py';stage=module(p.read_bytes(),p,'exact_passive_stage_helpers')
 return old,(repo/HELPER).read_text(),stage
def derive(text):
 need(sha(text.encode())==HELPER_SHA,'exact immutable V1 app helper')
 a=" report['installedExactAppObserved']=True"
 s=once(text,a,a+"\n report['stage']='probe-installed-lifecycle-config';report['lifecycleConfigObservation']=stages.config_review(driver.config(app),installed,SELF)")
 a=" report['stage']='probe-before-marker';need(driver.marker(data,False)==dict(markerPath=str(data/'Library/Caches'/MARKER),status='absent',marker=None),'stale probe marker')"
 s=once(s,a,a+"""
 report['stage']='probe-before-stages';before=driver.stage_snapshot(data,'before-launch')
 stages.unpack(before,data,'before-launch',SELF);need(all(x['status']=='absent' for x in before['files'].values()),'fresh stage absence before launch')""")
 a=" report['stage']='probe-foreground-marker';value=marker_value(driver.marker(data,True),data,uid,pid)"
 b=""" report['stage']='probe-foreground-marker';marker=driver.marker(data,True)
 # Capture once after original 10s wait, no additional waiting or native query.
 after=driver.stage_snapshot(data,'after-original-marker-wait')
 report['appStageObservation']=stages.parse_snapshot(before,after,data,uid,pid,SELF)
 value=marker_value(marker,data,uid,pid)"""
 s=once(s,a,b)
 a="  def marker(self,data,wait):\n   p=data/'Library/Caches'/MARKER;end=time.monotonic()+10"
 s=once(s,a,"""  def config(self,app):
   row=stages.config(app/'Info.plist',SELF);self.emit({'appLifecycleConfig':row});return row
  def stage_snapshot(self,data,phase):
   row=stages.snapshot(data,phase,SELF);self.emit({'appStages':row});return row
"""+a)
 a="  def marker(self,data,wait):\n   x=self.special('appMarker')"
 s=once(s,a,"""  def config(self,app):return self.special('appLifecycleConfig')
  def stage_snapshot(self,data,phase):return self.special('appStages')
"""+a)
 return s
def load(repo,ref):
 old,text,stage=previous(repo,ref);m=old.load(repo,ref)
 helper=module(derive(text).encode(),HERE/'diagnostic.py','exact_v1_helper_passive_observations')
 helper.stages=stage;helper.SELF=helper
 m.KIND=KIND;m.NAME=NAME;m.app=helper;m.Actual,m.Replay=helper.driver_types(m)
 original=m.replay
 def replay(mod,report,rows,tool):
  result=original(mod,report,rows,tool)
  # Exact underlying replay regenerates these values from raw stage and
  # config events. Capture only diagnostic metadata; no promotion.
  result.update(lifecycleConfigObservation=report.get('lifecycleConfigObservation'),appStageObservation=report.get('appStageObservation'),causeOfMissingForegroundMarker='not-established')
  return result
 m.replay=replay
 return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run','classify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);p.add_argument('--authenticated-proof',type=Path);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args();os.umask(0o077);m=load(a.repo,a.ref)
 if a.mode=='check':m.modules(a.repo,a.ref);print('DUO_POST_TIMEOUT_OWNED_APP_PASSIVE_STAGES_V2_SOURCE_ONLY_OK')
 elif a.mode=='run':
  need(a.out is not None and os.environ.get('GITHUB_SHA')==a.ref and re.fullmatch('[1-9][0-9]*',os.environ.get('GITHUB_RUN_ID','')),'authorized exact native invocation required')
  m.run(a.repo,a.ref,a.out);raise SystemExit(2)
 else:
  need(a.ref==a.commit and re.fullmatch('[a-f0-9]{40}',a.commit),'exact receipt commit')
  parent=git(a.repo,'show','-s','--format=%P',a.commit).decode().strip()
  need(re.fullmatch('[a-f0-9]{40}',parent) and git(a.repo,'show','-s','--format=%B',a.commit).decode().rstrip('\n')==MESSAGE and git(a.repo,'diff','--no-renames','--name-status',parent,a.commit).decode().strip()=='A\t'+WORKFLOW,'exact one-path activation')
  print(m.canon(m.classify(a.repo,a.ref,a.authenticated_proof,a.run,a.commit)).decode())
