"""Synthetic V3 bootstatus/read-only route verification; no native execution."""
import copy,sys,types,unittest
from pathlib import Path
import diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()
FIXTURE='ci/duo-coredevice-display-bracketed-v2-draft/test_bracket.py';FIXTURE_SHA='34f7c38ce792c3539d6b3c0f343e16b0c6d96f4ac3a8d1470999839777b90c2b'
UID='12345678-9ABC-4DEF-8012-3456789ABCDE'
def fixture():
 # Reuse reviewed V2 synthetic command/schema fixtures, not a new simulated
 # provider schema. Change only boot outcome and exact observed name for V3.
 v2,_=d.previous(REPO,REF);v2.NAME=d.NAME
 raw=(REPO/FIXTURE).read_bytes();d.need(d.sha(raw)==FIXTURE_SHA and raw==d.git(REPO,'show',d.FREEZE+':'+FIXTURE),'exact V2 synthetic contract')
 text=raw.decode();text=d.once(text,'import diagnostic as d\n','');text=d.once(text,"REPO=Path(sys.argv.pop(1)).resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()\n",'')
 text=d.once(text,'cls.native=d.load(REPO,REF);cls.m=cls.native.modules(REPO,REF)','cls.native=V3.load(REPO,REF);cls.m=cls.native.modules(REPO,REF)')
 text=d.once(text,"def synthetic(self,*,before='same',display='same',after='same',missing=False,retry=False,cleanup=True):","def synthetic(self,*,before='same',display='same',after='same',missing=False,retry=False,cleanup=True,boot='success',boot_state='Booted',missing_device=False,wrong_model=False,wrong_runtime=False):")
 text=d.once(text,"elif argv in (n.SIM+['boot',UID],n.SIM+['bootstatus',UID,'-b']):pass","""elif argv==n.SIM+['boot',UID]:pass
   elif argv==n.SIM+['bootstatus',UID,'-b']:
    if boot=='timeout':raise sp.TimeoutExpired(argv,timeout)
    if boot=='nonzero':code=1
    if boot=='unknown':raise RuntimeError('synthetic unknown bootstatus error')""")
 text=d.once(text,"deviceTypeIdentifier=n.TYPE,state='Booted',isAvailable=True,dataPath='/tmp/Devices/'+UID+'/data')] if counts['inv']>1 else []","deviceTypeIdentifier=n.TYPE,state=boot_state,isAvailable=True,dataPath='/tmp/Devices/'+UID+'/data')] if counts['inv']>1 and not missing_device else []")
 text=d.once(text,"stdout='iPhone19,4'","stdout='wrong' if wrong_model else 'iPhone19,4'")
 text=d.once(text,"stdout='27.3'","stdout='wrong' if wrong_runtime else '27.3'")
 m=types.ModuleType('exact_v2_boot_synthetic');m.__file__=str(REPO/FIXTURE);m.__dict__.update(d=v2,V3=d,REPO=REPO,REF=REF)
 exec(compile(text,m.__file__,'exec'),m.__dict__);m.Tests.setUpClass();return m.Tests()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.f=fixture();cls.n=cls.f.native;cls.m=cls.f.m
 def test_actual_exact_v2_scope_no_new_command_and_no_timeout_extension(self):
  _,old=d.previous(REPO,REF);new=d.derive(old)
  self.assertIn("cmd('boot',SIM+['boot',uid],90)",new)
  self.assertEqual(new.count("driver.command('bootstatus',SIM+['bootstatus',uid,'-b'],180)"),1)
  self.assertNotIn("cmd('bootstatus'",new)
  for token in ("boot_identity(m,raw,uid);report['afterBootInventoryReady']=True","m.after.afterboot(m.clean,inventory_run,lambda _:None,report)","need(cmd('model',SIM+['getenv',uid,'SIMULATOR_MODEL_IDENTIFIER'],45).strip()=='iPhone19,4'","for leaf in ('details','displays','details-after')","row=driver.query(leaf,uid,30)","report['displayAttribution']='bracketed-same-simulated-uuid-not-self-identifying'","report['cleanupConfirmed']=canon(clean)==canon(STRICT)"):
   self.assertEqual(new.count(token),old.count(token),token)
  self.assertEqual(new.split('class Actual:',1)[1].split('def replay(',1)[0],old.split('class Actual:',1)[1].split('def replay(',1)[0])
 def test_bootstatus_zero_preserves_exact_v2_route(self):
  r,rows,calls,cleaned,result,_=self.f.synthetic()
  self.assertEqual(r['bootstatusOutcome'],'returned-zero');self.assertTrue(r['bootstatusSucceeded']);self.assertFalse(r['postTimeoutReadOnlyObservationAttempted'])
  self.assertEqual(result['readOnlyBootReadiness'],'bootstatus-zero-owned-booted-and-returned-simulated-identity');self.assertEqual(result['displayAttribution'],'bracketed-same-simulated-uuid-not-self-identifying');self.assertFalse(result['capabilityPass'])
  self.assertEqual(cleaned,[UID])
 def test_owned_timeout_read_only_route_actual_identity_required(self):
  for retry in (False,True):
   r,rows,calls,cleaned,result,_=self.f.synthetic(boot='timeout',missing=True,retry=retry)
   self.assertEqual(r['bootstatusOutcome'],'timeout-owned-child-exited');self.assertFalse(r['bootstatusSucceeded']);self.assertTrue(r['postTimeoutReadOnlyObservationAttempted'])
   self.assertTrue(r['afterBootInventoryReady']);self.assertTrue(r['bootModelRuntimeObserved']);self.assertEqual(result['readOnlyBootReadiness'],'read-only-post-timeout-owned-booted-and-returned-simulated-identity')
   self.assertEqual(r['afterBootInventoryAttempts'],2 if retry else 1);self.assertEqual(result['displayAttribution'],'bracketed-same-simulated-uuid-not-self-identifying');self.assertFalse(result['mappingObserved']);self.assertFalse(result['capabilityPass']);self.assertFalse(result['bootstatusSucceeded'])
   boot=[(argv,t) for argv,t in calls if argv[:3]==self.n.SIM+['bootstatus']];self.assertEqual(boot,[(self.n.SIM+['bootstatus',UID,'-b'],180)]);self.assertEqual(cleaned,[UID])
 def test_nonzero_unknown_or_not_booted_no_display_no_readiness(self):
  for boot in ('nonzero','unknown'):
   r,rows,_,cleaned,result,_=self.f.synthetic(boot=boot)
   self.assertFalse(r['postTimeoutReadOnlyObservationAttempted']);self.assertFalse(r['bootstatusSucceeded']);self.assertFalse(any(x['label']=='after-boot' for x in rows));self.assertEqual(result['readOnlyBootReadiness'],'not-established');self.assertEqual(cleaned,[UID])
  for kwargs in (dict(boot_state='Booting'),dict(boot_state='Shutdown'),dict(missing_device=True),dict(wrong_model=True),dict(wrong_runtime=True),dict(before='wrong-id'),dict(before='wrong-hardware-id'),dict(before='provider'),dict(before='echo-only'),dict(before='nonzero')):
   r,rows,_,cleaned,result,_=self.f.synthetic(boot='timeout',**kwargs)
   self.assertFalse(r['bootstatusSucceeded']);self.assertTrue(r['postTimeoutReadOnlyObservationAttempted']);self.assertEqual(result['readOnlyBootReadiness'],'not-established')
   self.assertFalse(any(x['label']=='coredevice-displays' for x in rows));self.assertEqual(cleaned,[UID])
 def test_exact_boot_replay_and_cleanup_demote(self):
  r,rows,_,_,result,tool=self.f.synthetic(boot='timeout');n=self.n
  for bad in ('success-claim','wrong-status','wrong-argv','wrong-timeout','missing-inventory','fake-readiness'):
   rr=copy.deepcopy(r);rs=copy.deepcopy(rows);i=next(i for i,x in enumerate(rs) if x['label']=='bootstatus')
   if bad=='success-claim':rr['bootstatusSucceeded']=True
   elif bad=='wrong-status':rs[i]['status']='command-error'
   elif bad=='wrong-argv':rs[i]['argv'][3]='12345678-9ABC-4DEF-8012-3456789ABCD0'
   elif bad=='wrong-timeout':rs[i]['timeoutSeconds']=181
   elif bad=='missing-inventory':rs.pop(i+1)
   else:rr['readOnlyBootReadiness']='bootstatus-zero-owned-booted-and-returned-simulated-identity'
   with self.assertRaises((RuntimeError,ValueError)):n.replay(self.m,rr,rs,tool)
  r,_,_,_,result,_=self.f.synthetic(boot='timeout',cleanup=False)
  self.assertEqual(result['classification'],'cleanup-unconfirmed-no-capability-proof');self.assertEqual(result['readOnlyBootReadiness'],'not-confirmed-cleanup');self.assertFalse(result['bootstatusSucceeded']);self.assertFalse(result['capabilityPass'])
if __name__=='__main__':unittest.main()
