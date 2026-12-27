"""Synthetic exact V2 fixture, process identity and timing replay; no native."""
import copy,errno,sys,types,unittest
from pathlib import Path
import diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()
UID='12345678-9ABC-4DEF-8012-3456789ABCDE'
TEST='ci/duo-post-timeout-app-stages-v2-draft/test_stages.py';SHA='4448caabee9860b8fe3162d8ae56a585791fcfa099e0d2e1f3c4f6e953a66558'
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  old,text,probe=d.previous(REPO,REF);cls.old=old;cls.p=probe;cls.n=d.load(REPO,REF);cls.m=cls.n.modules(REPO,REF);cls.a=cls.n.app
  path=REPO/TEST;raw=path.read_bytes();d.need(d.sha(raw)==SHA and raw==d.git(REPO,'show',d.FREEZE+':'+TEST),'exact V2 synthetic source')
  t=d.once(raw.decode(),'import diagnostic as d\n','');t=d.once(t,"REPO=Path(sys.argv.pop(1)).resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()\n",'')
  mod=types.ModuleType('exact_v2_stage_fixture');mod.__file__=str(path);mod.__dict__.update(d=old,REPO=REPO,REF=REF);exec(compile(t,str(path),'exec'),mod.__dict__);mod.Tests.setUpClass();cls.fixtureV2=mod.Tests()
 def sample(self,phase,work,app,variant,window):
  p,a=self.p,self.a;before=phase=='before-marker-wait';start=120.1 if before else 142.0;end=start+.2
  status='returned';code=0;out=''
  if variant=='late' and before:end=130.2;status='timeout-owned-child-exited';code=None
  elif variant=='skip' and before:start=129.5;end=129.6;status='budget-exhausted-no-query';code=None
  else:
   j=dict(pid=42,status='matched',pathBracketMatched=True,effectiveUIDMatchesHost=True,startSec=10,startUsec=123,bsdStatus=2,processState='non-zombie',userCPU=100 if before else 200,systemCPU=10 if before else 20)
   if variant=='exited' and not before:j=dict(pid=42,status='pid-not-observed',errno=errno.ESRCH)
   elif variant=='unknown':j=dict(pid=42,status='path-unavailable',errno=errno.EPERM)
   elif variant=='mismatch' and not before:j=dict(pid=42,status='identity-mismatch-redacted',errno=0)
   elif variant=='reused' and not before:j['startUsec']=999
   elif variant=='unobserved':j=dict(pid=42,status='pid-not-observed',errno=errno.ESRCH)
   out=a.canon(j).decode()
  return dict(phase=phase,startMonotonic=start,endMonotonic=end,startEpoch=20+(start-120),endEpoch=20+(end-120),timeoutSeconds=p.budget(phase,window,start),argv=p.sample_argv(work,app,42,a),status=status,code=code,stdout=out,stderr='')
 def fiesta(self,variant='matched',active=False,cleanup=True,boot='timeout'):
  a,p=self.a,self.p
  old,rows,tool=self.fixtureV2.fixture('complete' if active else 'empty',boot=boot,cleanup=cleanup);rows=copy.deepcopy(rows);out=[];work=app=None
  w=dict(startEpoch=20,startMonotonic=120,deadlineMonotonic=130)
  for row in rows:
   if 'argv' in row:
    row['argv']=[x.replace(self.old.NAME,d.NAME) for x in row['argv']];row['stdout']=row['stdout'].replace(self.old.NAME,d.NAME)
   if row.get('json') is not None:row['json']=a.blob(row['json']['raw'].replace(self.old.NAME,d.NAME).encode())
   if 'appWork' in row:
    work=row['appWork']['path'];row['appWork']['sourceSHA']['ProcessProbe.c']=d.PINS['ProcessProbe.c']
   if row.get('label')=='probe-installed-container':app=Path(row['stdout'].strip())
   out.append(row)
   if 'appWork' in row:
    out += [dict(label='probe-host-process-compile',argv=p.compile_args(work,a),timeoutSeconds=30,status='returned',code=0,stdout='',stderr='',jsonState='not-requested',json=None),{'hostProcessArtifact':dict(path=str(p.artifact_path(work,a)),sha256='a'*64,bytes=4096)}]
   if row.get('label')=='probe-launch':
    first=self.sample('before-marker-wait',work,app,variant,w);out += [{'processWindow':w},{'processSample':first}]
   if row.get('appMarker',{}).get('wait') is True:
    begin=first['endMonotonic']+.1
    end=max(begin+.1,125 if active else 130.05)
    out.append({'markerWindow':dict(beginMonotonic=begin,deadlineMonotonic=130,returnedMonotonic=end)})
   if row.get('appStages',{}).get('phase')=='after-original-marker-wait':out.append({'processSample':self.sample('after-marker-wait',work,app,variant,w)})
  driver=self.n.Replay(out,dict(udid=UID,deviceCreated=True,cleanupReport=old['cleanupReport']))
  r=self.n.plan(self.m,driver,True);self.assertEqual(driver.i,len(out));return r,out,tool
 def test_source_scope_exact_v2_app_bytes_no_signals(self):
  old,t,_=d.previous(REPO,REF);new=d.derive(t)
  for token in ("SIM+['launch',uid,BUNDLE,'--duo-boot-probe-nonce',nonce(uid)]","SIM+['install',uid,str(p)],60","stages.parse_snapshot(before,after,data,uid,pid,SELF)","marker_value(marker,data,uid,pid)"):
   self.assertEqual(t.count(token),new.count(token),token)
  a=self.a
  self.assertEqual((a.HERE/'AppDelegate.swift').read_bytes(),(REPO/'ci/duo-post-timeout-app-stages-v2-draft/AppDelegate.swift').read_bytes())
  c=(d.HERE/'ProcessProbe.c').read_text()
  for token in ('kill(', 'ptrace(', 'proc_listpids(', 'proc_listallpids(', 'task_for_pid(', 'printf("%s"'):
   self.assertNotIn(token,c)
  self.assertIn('proc_pidpath(pid,path',c);self.assertIn('PROC_PIDTASKALLINFO',c)
  self.assertEqual(self.p.WAIT,10);self.assertEqual(self.p.SECONDS,2)
 def test_pid_cpu_and_continuity_are_not_foreground(self):
  states={'matched':'same-matched-pid-and-start','exited':'previously-matched-pid-no-longer-observed','unknown':'not-established','mismatch':'identity-lost-or-reused-no-continuity','reused':'different-returned-pid-start-time-no-continuity','unobserved':'not-established'}
  for variant,state in states.items():
   r,rows,tool=self.fiesta(variant);x=self.n.replay(self.m,r,rows,tool);p=x['processObservation']
   self.assertEqual(p['processContinuity'],state);self.assertFalse(x['postTimeoutProbeAppForegroundObserved']);self.assertFalse(x['foregroundProofFromPID']);self.assertFalse(x['swiftMainProofFromPID']);self.assertFalse(x['productAppReadiness']);self.assertEqual(x['causeOfMissingForegroundMarker'],'not-established')
   if variant=='matched':self.assertTrue(p['positiveMatchedCPUCounterObserved']);self.assertEqual(p['cpuCounterDelta'],dict(userCPU=100,systemCPU=10));self.assertTrue(p['matchedNonZombieProcessObserved'])
   else:self.assertIsNone(p['cpuCounterDelta'])
 def test_original_marker_deadline_no_extension_and_cleanup(self):
  for variant in ('late','skip'):
   r,rows,tool=self.fiesta(variant,active=True);x=self.n.replay(self.m,r,rows,tool)
   self.assertFalse(x['postTimeoutProbeAppForegroundObserved'] if variant=='late' else x['markerWindowObservation']['availableMarkerWaitSeconds']>=1)
   self.assertLess(x['markerWindowObservation']['availableMarkerWaitSeconds'],1)
   first=x['processObservation']['first'];self.assertEqual(first['status'],'timeout-owned-child-exited' if variant=='late' else 'budget-exhausted-no-query')
  for clean in (True,False):
   r,rows,tool=self.fiesta('matched',active=True,cleanup=clean);x=self.n.replay(self.m,r,rows,tool);self.assertEqual(x['postTimeoutProbeAppForegroundObserved'],clean);self.assertFalse(x['foregroundProofFromPID'])
  r,rows,tool=self.fiesta(boot='success');x=self.n.replay(self.m,r,rows,tool);self.assertTrue(x['bootstatusSucceeded']);self.assertIsNone(x['processObservation'])
 def test_replay_rejects_wrong_pid_path_budget_identity_and_counter(self):
  r,rows,tool=self.fiesta();a=self.a
  for mode in ('pid','path','budget','status','errno','counter','wrong-start','mismatch-raw-path','marker-deadline','missing-sample','bad-source'):
   rs=copy.deepcopy(rows);rr=copy.deepcopy(r);f=next(z['processSample'] for z in rs if z.get('processSample',{}).get('phase')=='before-marker-wait');g=next(z['processSample'] for z in rs if z.get('processSample',{}).get('phase')=='after-marker-wait')
   if mode in ('pid','status','errno','counter','wrong-start','mismatch-raw-path'):
    j=a.obj(g['stdout'])
    if mode=='pid':j['pid']=43
    elif mode=='status':j['processState']='active'
    elif mode=='errno':j=dict(pid=42,status='pid-not-observed',errno=errno.EPERM)
    elif mode=='counter':j['userCPU']=1
    elif mode=='wrong-start':j['startSec']=100
    else:j=dict(pid=42,status='identity-mismatch-redacted',errno=0,path='/should/not/be/exposed')
    g['stdout']=a.canon(j).decode()
   elif mode=='path':g['argv'][-1]='/wrong'
   elif mode=='budget':f['timeoutSeconds']=3
   elif mode=='marker-deadline':next(z['markerWindow'] for z in rs if 'markerWindow'in z)['deadlineMonotonic']=131
   elif mode=='missing-sample':rs=[z for z in rs if z.get('processSample',{}).get('phase')!='after-marker-wait']
   else:next(z['appWork'] for z in rs if 'appWork'in z)['sourceSHA']['ProcessProbe.c']='0'*64
   with self.subTest(mode=mode),self.assertRaises((ValueError,RuntimeError,KeyError)):self.n.replay(self.m,rr,rs,tool)
if __name__=='__main__':unittest.main()
