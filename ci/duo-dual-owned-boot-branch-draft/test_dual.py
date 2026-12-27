"""Synthetic exact old real-hinge and V4 timeout receipts plus one owner proof."""
import copy,sys,types,subprocess as sp,unittest
from pathlib import Path
import run as dual,receiver as rx
REPO=Path(sys.argv.pop(1)).resolve();REF=dual.git(REPO,'rev-parse','HEAD').decode().strip()
UID='12345678-9ABC-4DEF-8012-3456789ABCDE'
HINGE_TEST='ci/duo-pose-coredevice-bracketed-draft/test_bracket.py';HINGE_TEST_SHA='d898fef1cc635b3c116844edbd6babdd3f53d505994edaf481de71eb7edaffa2'
V4_TEST='ci/duo-owned-simulator-pid-v4-draft/test_namespace.py';V4_TEST_SHA='473e7c7a2431da52ca24a06ad680e90bbd213e98fe0cee59c0aa26364f4c1afd'
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.h,cls.hr,cls.v4,cls.mods,cls.rt=rx.load(REPO);runner,v4src,t,rt,ref=dual.previous(REPO);cls.runner=runner;cls.v4src=v4src;cls.text=t
  p=REPO/HINGE_TEST;raw=p.read_bytes();dual.need(dual.sha(raw)==HINGE_TEST_SHA and raw==dual.git(REPO,'show',dual.HINGE_FREEZE+':'+HINGE_TEST),'exact original real hinge test fixture')
  s=dual.once(raw.decode(),'import diagnostic as d,run as runner\n','');s=dual.once(s,"REPO=Path(sys.argv.pop(1)).resolve();REF=runner.git(REPO,'rev-parse','HEAD').decode().strip()\n",'')
  m=types.ModuleType('dual_hinge_fixture');m.__file__=str(p);m.__dict__.update(d=cls.h,runner=runner,REPO=REPO,REF=REF);exec(compile(s,str(p),'exec'),m.__dict__);m.Tests.setUpClass();cls.hf=m.Tests()
  p=REPO/V4_TEST;raw=p.read_bytes();dual.need(dual.sha(raw)==V4_TEST_SHA and raw==dual.git(REPO,'show',dual.V4_FREEZE+':'+V4_TEST),'exact original V4 test fixture')
  s=dual.once(raw.decode(),'import diagnostic as d\n','');s=dual.once(s,"REPO=Path(sys.argv.pop(1)).resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()\n",'')
  m=types.ModuleType('dual_v4_fixture');m.__file__=str(p);m.__dict__.update(d=v4src,REPO=REPO,REF=REF);exec(compile(s,str(p),'exec'),m.__dict__);m.Tests.setUpClass();cls.tf=m.Tests()
 def cap(self,r):
  return {'xcode':20,'sdk':20,'coredevice-details-help':20,'coredevice-displays-help':20,'runtimes':45,'runtime-install':540,'runtimes-post-install':45,'types':45,'before-create':45,'create':45,'boot':90}[r['label']]
 def caps(self,prefix):return [dict(label=z['label'],argv=z['argv'],timeoutSeconds=self.cap(z)) for z in prefix]
 def event(self,scope,argv,cap,t):
  return dict(scope=scope,argv=argv,cap=cap,atMonotonic=t,admitted=t+cap+3<=2281)
 def budget(self,events,clean=True,late=False):
  return dict(allocationStartMonotonic=1,deadlineMonotonic=2881,nativeCutoffMonotonic=2281,cleanupStartMonotonic=2000,cleanupEndMonotonic=2200,finishedMonotonic=2600 if late else 2201,events=events,cleanupAndSealReservePreserved=not late)
 def pack(self,a,records,tool):
  return {'checks.json':self.rt.canon(a),'run.log':b''.join(self.rt.canon(q)+b'\n' for q in records+[{'dualDiagnostic':a}]),'toolchain.txt':tool}
 def hinge(self,late=False):
  r,rows=self.hf.fixture();prefix=[]
  for z in rows:
   if z.get('label')=='bootstatus':break
   prefix.append(z)
  decision=self.rt.boot_decision(UID,self.rt.SIM+['bootstatus',UID,'-b'],180,result=sp.CompletedProcess([],0))
  events=[self.event('hinge-command',z['argv'],self.cap(z),10+i) for i,z in enumerate(prefix)]
  events.append(self.event('single-bootstatus',decision['argv'],180,30))
  inv=next(z['exactInvocation'] for z in rows if 'exactInvocation' in z);events.append(self.event('full-original-xctest-plus-result-and-child-exit-reserve',inv,410,1009))
  if late:r.update(nativeHingeVerified=False,nativeHingeAndBracketedDisplayObservations=False,blocker='ValueError: dual 48m reserve not preserved')
  a=dict(kind=dual.KIND,route='hinge',decision=decision,budget=self.budget(events,late=late),sharedPrefixCaps=self.caps(prefix),timeoutPrefixConsumed=0,hingeReport=r,timeoutReport=None,cleanupUID=UID,cleanupAttempted=True,cleanupReport=r['cleanupReport'],cleanupConfirmed=True)
  return a,[{'dualBudget':z} for z in events]+rows+[{'diagnostic':r}],('\n'.join(self.hr[1].SDK)+'\n').encode()
 def timeout(self,active=False,late=False,variant='matched',cleanup=True):
  old,rows,tool=self.tf.fixture(variant,active=active,cleanup=cleanup);rows=copy.deepcopy(rows)
  # Synthetic V4 fixture re-bound to canonical same simulated device name.
  for row in rows:
   if 'argv' in row:
    row['argv']=[x.replace(self.v4src.NAME,self.rt.NAME) for x in row['argv']];row['stdout']=row['stdout'].replace(self.v4src.NAME,self.rt.NAME)
   if row.get('json') is not None:
    raw=row['json']['raw'].replace(self.v4src.NAME,self.rt.NAME).encode();row['json']=self.v4.app.blob(raw)
  p=next(i for i,z in enumerate(rows) if z.get('label')=='bootstatus')
  original=[]
  for row in rows[:p]:
   label={'details-help':'coredevice-details-help','device-types':'types'}.get(row['label'],row['label'])
   original.append(dict(label=label,argv=row['argv'],code=row['code'],stdout=row['stdout'],stderr=row['stderr']))
   if label=='coredevice-details-help':
    original.append(dict(label='coredevice-displays-help',argv=self.v4.DEV+['displays','--help'],code=0,stdout=row['stdout'].replace('details','displays'),stderr=''))
  timeoutrow=rows[p];decision=self.rt.boot_decision(UID,self.rt.SIM+['bootstatus',UID,'-b'],180,timeout_exc=sp.TimeoutExpired(self.rt.SIM+['bootstatus',UID,'-b'],180))
  norm=self.rt.normalize(original,self.caps(original),decision,self.v4)
  self.assertEqual(norm,rows[:p+1])
  calls=[]
  def clean(uid):calls.append(uid);return old['cleanupReport']
  owner=self.rt.Owner(clean);live=self.v4.Replay(rows[p+1:],old);self.v4.NAME=self.rt.NAME
  bridge=self.rt.Bridge(self.v4,norm,live,owner,UID)
  report=self.v4.plan(self.mods,bridge,True);self.assertEqual(bridge.i,len(norm));self.assertEqual(live.i,len(rows[p+1:]));self.assertEqual(calls,[UID])
  self.assertTrue(owner.called);self.assertEqual(owner.uid,UID)
  events=[self.event('hinge-command',z['argv'],self.cap(z),10+i) for i,z in enumerate(original)]
  events.append(self.event('single-bootstatus',decision['argv'],180,30))
  ledger=[{'dualBudget':z} for z in events]+original+[{'dualBootstatus':decision}]
  t=100
  for z in rows[p+1:]:
   q=z.get('processSample') if 'processSample' in z else z
   if 'argv' in q and q.get('timeoutSeconds',0)>0:
    e=self.event('timeout-strict',q['argv'],q['timeoutSeconds'],t);t+=1;events.append(e);ledger.append({'dualBudget':e})
   ledger.append({'timeoutProbe':z})
  a=dict(kind=dual.KIND,route='timeout-only',decision=decision,budget=self.budget(events,late=late),sharedPrefixCaps=self.caps(original),timeoutPrefixConsumed=len(norm),hingeReport=None,timeoutReport=report,cleanupUID=UID,cleanupAttempted=True,cleanupReport=owner.result,cleanupConfirmed=cleanup)
  return a,ledger,tool
 def go(self,a,rows,tool):return rx.replay(self.pack(a,rows,tool),self.h,self.hr,self.v4,self.mods,self.rt)
 def test_exact_source_scope_one_boot_one_cleanup(self):
  new=dual.derive(self.text);old=self.text
  self.assertEqual(new.count("actual_boot_args=SIM+['bootstatus',fresh,'-b']"),1)
  for token in ("cmd('create',SIM+['create',NAME,KIND,RT],45)","ensure_runtime(cmd,jsoncmd,report)","ensure_metal(v2,strict_inventory_run,emit,report)","deadline=time.monotonic()+300","bracket.collect(core,start_record,out,test,emit,out/'run.log')","pose_window(r['requestEpoch'],times[-1],q0,q1,acktime)","cmd('build'","cmd('summary'"):
   self.assertEqual(new.count(token),old.count(token),token)
  self.assertIn('strict_bootstatus(actual_boot_args,timeout=180',new)
  self.assertIn('timeout_continuation(ROOT,out,emit,budget,owner,fresh',new)
  self.assertEqual(self.rt.ALLOCATION,2880);self.assertEqual(self.rt.CLEAN_RESERVE+self.rt.SEAL_RESERVE,600)
  calls=[];owner=self.rt.Owner(lambda uid:calls.append(uid))
  owner.clean(UID)
  with self.assertRaises(ValueError):owner.clean(UID)
  self.assertEqual(calls,[UID])
 def test_hinge_branch_full_original_and_no_timeout_conflation(self):
  for late in (False,True):
   a,rows,tool=self.hinge(late);x=self.go(a,rows,tool)
   self.assertEqual(x['nativeHingeVerified'],not late);self.assertFalse(x['timeoutProbeForegroundObserved']);self.assertIsNone(x['timeoutResult']);self.assertFalse(x['productEvidence'])
 def test_timeout_branch_actual_prefix_and_one_cleanup_independent(self):
  for active,late,cleanup in ((False,False,True),(True,False,True),(True,True,True),(True,False,False)):
   a,rows,tool=self.timeout(active=active,late=late,cleanup=cleanup);x=self.go(a,rows,tool)
   self.assertEqual(x['timeoutProbeForegroundObserved'],active and not late and cleanup);self.assertFalse(x['nativeHingeVerified']);self.assertIsNone(x['hingeResult']);self.assertFalse(x['productEvidence']);self.assertEqual(x['timeoutResult']['namespaceCause'],'not-established')
 def test_reject_cross_branch_fake_raw_uid_caps_duplicate_cleanup_or_late(self):
  for mode in ('uid','prefix','caps','mixed','budget','branch','cleanup','duplicate'):
   a,rows,tool=self.timeout(active=True);a=copy.deepcopy(a);rows=copy.deepcopy(rows)
   if mode=='uid':a['cleanupUID']='12345678-9ABC-4DEF-8012-3456789ABCD0'
   elif mode=='prefix':next(z for z in rows if z.get('label')=='create')['stdout']='12345678-9ABC-4DEF-8012-3456789ABCD0'
   elif mode=='caps':a['sharedPrefixCaps'][0]['timeoutSeconds']=19
   elif mode=='mixed':rows.append({'exactInvocation':['fake']})
   elif mode=='budget':a['budget']['nativeCutoffMonotonic']+=1
   elif mode=='branch':a['route']='hinge'
   elif mode=='cleanup':a['cleanupReport']=None
   elif mode=='duplicate':rows.append({'dualBootstatus':a['decision']})
   with self.subTest(mode=mode),self.assertRaises((ValueError,RuntimeError,KeyError)):self.go(a,rows,tool)
 def test_budget_admission_denied_before_native_and_strict_timeout(self):
  clock=[1]
  b=self.rt.Budget(1,lambda:clock[0]);clock[0]=2000
  with self.assertRaises(ValueError):b.admit('hinge-command',['build'],900)
  self.assertFalse(b.events[-1]['admitted'])
  with self.assertRaises(ValueError):self.rt.boot_decision(UID,self.rt.SIM+['bootstatus',UID,'-b'],180,timeout_exc=sp.TimeoutExpired(['wrong'],180))
if __name__=='__main__':unittest.main()
