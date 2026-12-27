import json,subprocess as sp,unittest
import owned_boot as x
r=x.r; u='98d997c1-698d-4022-91b0-1d73cdd015fe';name='DuoReady-0123456789abcdef'
def j(**x):return json.dumps(x).encode()
def rt(**x):
 a=dict(identifier=r.RT,version='27.3',buildversion='24C64',isAvailable=True,supportedDeviceTypes=[dict(identifier=r.DT)]);a.update(x);return j(runtimes=[a])
def inv(state=None,name=name):
 return j(devices={r.RT:[] if state is None else [dict(udid=u,state=state,name=name,deviceTypeIdentifier=r.DT,isAvailable=True)]})
def listed():return j(devicetypes=[dict(name='iPhone Duo',identifier=r.DT)])
def boot_rows():
 return [(('list','devices','-j'),inv()),(('create',name,r.DT,r.RT),u.encode()),(('list','devices','-j'),inv('Shutdown')),(('boot',u),b''),(('bootstatus',u,'-b'),b''),(('list','devices','-j'),inv('Booted')),(('getenv',u,'SIMULATOR_MODEL_IDENTIFIER'),b'iPhone19,4'),(('getenv',u,'SIMULATOR_RUNTIME_VERSION'),b'27.3')]
def clean_rows():
 return [(('list','devices','-j'),inv('Booted')),(('shutdown',u),b''),(('delete',u),b''),(('list','devices','-j'),inv())]
class Tests(unittest.TestCase):
 def case(self,runtimes,commands,eligible=True,near=False):
  log=[];t=[0.]
  def read(op):
   log.append(op)
   if near:t[0]+=24.9
   if op=='runtimes':return runtimes.pop(0)
   return {'version':b'Xcode 27.3\nBuild version 27C47\n','sdk':b'27.3\n','types':listed()}[op]
  def download():
   log.append('install')
   if near:t[0]+=539.9
  def native(args,seconds):
   log.append((args,seconds))
   if near:t[0]+=seconds-.1
   want,out=commands.pop(0);self.assertEqual(args,want)
   if isinstance(out,Exception):raise out
   return sp.CompletedProcess(args,0,out,b'')
  val=x.run(read,download,native,eligible,now=lambda:t[0],token='0123456789abcdef')
  self.assertEqual(runtimes,[]);self.assertEqual(commands,[]);return val,log,t[0]
 def test_near_cap_official_then_owned_boot_and_strict_real_helper(self):
  v,log,t=self.case([j(runtimes=[]),rt()],boot_rows()+clean_rows(),near=True)
  self.assertEqual((v['provision'],v['boot'],v['cleanup']),('success','owned-identity-verified','strict-confirmed'))
  self.assertEqual(log.count('install'),1);self.assertIn((('bootstatus',u,'-b'),180),log);self.assertLess(t,1680)
 def test_exact_installed_skip_and_unknown_support_no_create(self):
  v,log,_=self.case([rt()],boot_rows()+clean_rows());self.assertNotIn('install',log)
  v,log,_=self.case([rt(supportedDeviceTypes=[r.DT])],[]);self.assertEqual(v['boot'],'blocked-environment');self.assertNotIn('install',log)
 def test_wrong_lease_no_mutating_cleanup_or_boot(self):
  commands=boot_rows()[:2]+[(('list','devices','-j'),inv('Shutdown','other'))]
  v,log,_=self.case([rt()],commands);self.assertEqual((v['boot'],v['cleanup']),('blocked-lease','unknown'))
 def test_boot_timeout_and_limited_cleanup_no_promotion(self):
  commands=boot_rows()[:4]+[(('bootstatus',u,'-b'),sp.TimeoutExpired('safe',180))]+clean_rows()
  v,log,_=self.case([rt()],commands);self.assertEqual((v['boot'],v['cleanup']),('timeout','strict-confirmed'))
  commands=boot_rows()+clean_rows()[:-1]+[(('list','devices','-j'),inv('Shutdown'))]
  v,_,_=self.case([rt()],commands);self.assertEqual(v['boot'],'identity-only-cleanup-blocked')
 def test_cleanup_retry_absence_not_strict(self):
  commands=boot_rows()+clean_rows()[:-1]+[(('list','devices','-j'),sp.TimeoutExpired('safe',60)),(('list','devices','-j'),inv())]
  v,_,_=self.case([rt()],commands);self.assertEqual(v['cleanup'],'absence-only')
 def test_precleanup_full_tuple_mismatch_no_destructive_fallback(self):
  for row in (inv('Booted','stale-token'),inv(),inv('Deleting')):
   v,log,_=self.case([rt()],boot_rows()+[(('list','devices','-j'),row)])
   self.assertEqual(v['boot'],'identity-only-cleanup-blocked')
   self.assertNotIn((('shutdown',u),60),log)
   self.assertNotIn((('delete',u),60),log)
 def test_replay_rejects_forged_absence_extra_delete_wrong_uid_and_wrong_sequence(self):
  rec={'shutdownConfirmed':True,'deleteConfirmed':True,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
  valid=[(('shutdown',u),60,'ok',b''),(('delete',u),60,'ok',b''),(('list','devices','-j'),60,'ok',inv())]
  self.assertEqual(x.replay_cleanup(u,valid,rec),'strict-confirmed')
  for trace in [valid+valid[1:2],valid[:2]+[(('list','devices','-j'),60,'ok',inv('Shutdown'))],[(('shutdown','00000000-0000-0000-0000-000000000000'),60,'ok',b'')]+valid[1:],valid[::-1]]:
   with self.assertRaises(ValueError):x.replay_cleanup(u,trace,rec)
  with self.assertRaises(ValueError):x.replay_cleanup(u,valid,dict(rec,shutdownConfirmed=False))
 def test_unsupported_no_calls(self):
  v,log,_=self.case([],[],False);self.assertEqual(log,[]);self.assertEqual(v['boot'],'not-run')
