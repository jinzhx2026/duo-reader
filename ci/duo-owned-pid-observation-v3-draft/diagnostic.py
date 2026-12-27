"""V2 passive app bytes unchanged; distinct exact returned-PID OS diagnostic."""
import argparse,hashlib,os,re,subprocess as sp,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD='ci/duo-post-timeout-app-stages-v2-draft/diagnostic.py';OLD_SHA='ea4d74ec0d8b9c7e8a373ebb247634174c93068789f662177c002cb5cd1c7c99'
DERIVED='6e755fbc4a99d15f7de6298765edb1220460592ae69f224e10af8eba5b637b00'
FREEZE='41b1873a3521c8ac4dbd3bc19d5592db7bc960e4';TREE='e94c56605c23776f13c61b0d76b6c8cceb0d7e29'
ACT='b8e1ce9df1fd2c1ab98fc759d09eada025482b9f';ACT_TREE='493db8f982e45e68a5a82d4f14c134ef946000ba'
KIND='duo-post-timeout-owned-app-pid-os-observation-v3';NAME='DuoPostTimeoutAppPIDObservationV3'
SOURCE='ci/duo-owned-pid-observation-v3-draft'
WORKFLOW='.github/workflows/duo-post-timeout-owned-app-pid-os-observation-v3-d09.yml'
MESSAGE='Observe exact owned returned Duo app PID and CPU state after bootstatus timeout [duo-post-timeout-owned-app-pid-os-observation-v3]'
PINS={'ProcessProbe.c':'ea4f385f8f80a30a922cc0dc88efa22443554962415f0a3d522cc28674e5c1b0','process_probe.py':'f50b83189be331c93f74b72848ea38685987dced5d355e4ba443c6cbce0e638f'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def once(s,a,b):need(s.count(a)==1,'exact V2 helper transform anchor');return s.replace(a,b)
def module(raw,p,name):
 m=types.ModuleType(name);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def previous(repo,ref):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',ref) and git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact checked-out source')
 for c,t in ((FREEZE,TREE),(ACT,ACT_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact historical V2 source/actual tree');git(repo,'merge-base','--is-ancestor',c,ref)
 folder=OLD.rsplit('/',1)[0];need(git(repo,'ls-tree','-r',ref,'--',folder)==git(repo,'ls-tree','-r',FREEZE,'--',folder)==git(repo,'ls-tree','-r',ACT,'--',folder),'exact immutable V2 app source folder')
 p=repo/OLD;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==OLD_SHA and raw==git(repo,'show',ref+':'+OLD)==git(repo,'show',FREEZE+':'+OLD),'exact V2 source')
 old=module(raw,p,'exact_v2_pid_observation')
 _,base,_=old.previous(repo,ref);text=old.derive(base);need(sha(text.encode())==DERIVED,'exact V2 derived helper')
 for n,h in PINS.items():
  p=HERE/n;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(p.read_bytes())==h,'exact host-only observation source')
 p=HERE/'process_probe.py';probe=module(p.read_bytes(),p,'exact_pid_observation_helper')
 return old,text,probe
def derive(text):
 need(sha(text.encode())==DERIVED,'exact V2 immutable app helper')
 a=" report['stage']='probe-work';work=driver.prepare();vpath(work);report['workDir']=work"
 s=once(text,a,a+"""
 report['stage']='probe-host-process-compile';cmd('probe-host-process-compile',process.compile_args(work,SELF),30)
 report['stage']='probe-host-process-artifact';report['hostProcessHelper']=process.validate_artifact(driver.process_artifact(work),work,SELF)""")
 a=" report['stage']='probe-foreground-marker';marker=driver.marker(data,True)"
 b=""" report['stage']='probe-foreground-marker'
 window=process.validate_window(driver.open_window())
 first=driver.process_sample('before-marker-wait',window,work,app,pid)
 process.validate_sample(first,'before-marker-wait',window,work,app,pid,SELF)
 marker,timing=driver.marker(data,True,window['deadlineMonotonic'])
 report['markerWindowObservation']=process.validate_marker_window(window,first,timing)"""
 s=once(s,a,b)
 a=" after=driver.stage_snapshot(data,'after-original-marker-wait')"
 s=once(s,a,a+"""
 second=driver.process_sample('after-marker-wait',window,work,app,pid)
 report['processObservation']=process.summarize(first,second,window,timing,work,app,pid,SELF)""")
 a=" value=marker_value(marker,data,uid,pid)"
 s=once(s,a," need(report['markerWindowObservation']['markerReadReturnedWithinOriginalWindow'],'original marker read window elapsed')\n"+a)
 a="   for name in ('AppDelegate.swift','project.yml'):\n    src=HERE/name;raw=safe_read(src,1<<20);dest=p/name"
 s=once(s,a,"   for name in ('AppDelegate.swift','project.yml','ProcessProbe.c'):\n    src=PROBE_C if name=='ProcessProbe.c' else HERE/name;raw=safe_read(src,1<<20);dest=p/name")
 a="  def marker(self,data,wait):\n   p=data/'Library/Caches'/MARKER;end=time.monotonic()+10"
 b="""  def process_artifact(self,work):
   try:row=process.helper_metadata(work,SELF)
   except Exception:row=None
   self.emit({'hostProcessArtifact':row});return row
  def open_window(self):
   row=process.new_window();self.emit({'processWindow':row});return row
  def process_sample(self,phase,w,work,app,pid):
   row=process.actual_sample(self,phase,w,work,app,pid,SELF);self.emit({'processSample':row});return row
  def marker(self,data,wait,deadline=None):
   p=data/'Library/Caches'/MARKER;begin=time.monotonic();end=deadline if wait else begin+10
   if wait:need(process.num(deadline),'actual original window deadline')
   def finish(row):
    self.emit({'appMarker':dict(wait=wait,evidence=row)})
    if wait:
     timing=process.marker_window(begin,end);self.emit({'markerWindow':timing});return row,timing
    return row"""
 s=once(s,a,b)
 a="    row=dict(markerPath=str(p),status='invalid',marker=None);self.emit({'appMarker':dict(wait=wait,evidence=row)});return row"
 s=once(s,a,"    row=dict(markerPath=str(p),status='invalid',marker=None);return finish(row)")
 a="   while wait and not os.path.lexists(p) and time.monotonic()<end:time.sleep(.10)"
 s=once(s,a,"   while wait and not os.path.lexists(p) and time.monotonic()<end:time.sleep(min(.10,max(0,end-time.monotonic())))")
 a="   self.emit({'appMarker':dict(wait=wait,evidence=row)});return row"
 s=once(s,a,"   return finish(row)")
 a="x['sourceSHA']=={n:sha((HERE/n).read_bytes()) for n in ('AppDelegate.swift','project.yml')}"
 s=once(s,a,"x['sourceSHA']=={n:sha((PROBE_C if n=='ProcessProbe.c' else HERE/n).read_bytes()) for n in ('AppDelegate.swift','project.yml','ProcessProbe.c')}")
 a="  def marker(self,data,wait):\n   x=self.special('appMarker');need(type(x) is dict and set(x)=={'wait','evidence'} and x['wait'] is wait,'exact actual marker phase');return x['evidence']"
 b="""  def process_artifact(self,work):return self.special('hostProcessArtifact')
  def open_window(self):return self.special('processWindow')
  def process_sample(self,phase,w,work,app,pid):return self.special('processSample')
  def marker(self,data,wait,deadline=None):
   x=self.special('appMarker');need(type(x) is dict and set(x)=={'wait','evidence'} and x['wait'] is wait,'exact actual marker phase')
   if wait:return x['evidence'],self.special('markerWindow')
   return x['evidence']"""
 return once(s,a,b)
def load(repo,ref):
 old,text,probe=previous(repo,ref);m=old.load(repo,ref)
 # __file__ remains V2 diagnostic folder: exact V2 Swift/project bytes
 # are copied, never altered; only new host helper is from V3 source.
 helper=module(derive(text).encode(),Path(repo).resolve()/OLD,'exact_v2_helper_pid_observation')
 helper.stages=m.app.stages;helper.SELF=helper;helper.process=probe;helper.PROBE_C=HERE/'ProcessProbe.c'
 m.KIND=KIND;m.NAME=NAME;m.app=helper;m.Actual,m.Replay=helper.driver_types(m)
 prior=m.replay
 def replay(mod,report,rows,tool):
  result=prior(mod,report,rows,tool)
  result.update(processObservation=report.get('processObservation'),markerWindowObservation=report.get('markerWindowObservation'),swiftMainProofFromPID=False,foregroundProofFromPID=False,causeOfMissingForegroundMarker='not-established')
  return result
 m.replay=replay;return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run','classify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);p.add_argument('--authenticated-proof',type=Path);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args();os.umask(0o077);m=load(a.repo,a.ref)
 if a.mode=='check':m.modules(a.repo,a.ref);print('DUO_POST_TIMEOUT_OWNED_APP_PID_OS_OBSERVATION_V3_SOURCE_ONLY_OK')
 elif a.mode=='run':
  need(a.out is not None and os.environ.get('GITHUB_SHA')==a.ref and re.fullmatch('[1-9][0-9]*',os.environ.get('GITHUB_RUN_ID','')),'authorized exact native invocation required')
  m.run(a.repo,a.ref,a.out);raise SystemExit(2)
 else:
  need(a.ref==a.commit and re.fullmatch('[a-f0-9]{40}',a.commit),'exact receipt commit')
  parent=git(a.repo,'show','-s','--format=%P',a.commit).decode().strip()
  need(re.fullmatch('[a-f0-9]{40}',parent) and git(a.repo,'show','-s','--format=%B',a.commit).decode().rstrip('\n')==MESSAGE and git(a.repo,'diff','--no-renames','--name-status',parent,a.commit).decode().strip()=='A\t'+WORKFLOW,'exact one-path activation')
  print(m.canon(m.classify(a.repo,a.ref,a.authenticated_proof,a.run,a.commit)).decode())
