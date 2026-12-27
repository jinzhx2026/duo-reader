"""Synthetic-only exact retry and private replay; local harmless child timeout."""
import copy,hashlib,json,os,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
import run as r,diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve()
def js(x):return json.dumps(x,sort_keys=True).encode()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.native=r.load(REPO);cls.receiver=d.load(REPO)
  old=REPO/'ci/duo-pose-mapping-diagnostic-draft/test_diagnostic.py';raw=old.read_bytes();assert hashlib.sha256(raw).hexdigest()=='77a41e45143dde920212ee0512986f7d40fdb965b64450b2dc0a12efd95e61dd'
  text=raw.decode().replace('import diagnostic as d','').replace("REPO=Path(sys.argv.pop(1)).resolve();RUN=","RUN=")
  m=types.ModuleType('old_pose_fixture');m.__dict__.update(d=cls.receiver,REPO=REPO);exec(compile(text,str(old),'exec'),m.__dict__)
  m.Tests.setUpClass();cls.fixture=m.Tests()
 def fake(self,results):
  calls=[];logs=[];report=dict(afterBootInventoryAttempts=0,afterBootInventoryRetryAttempted=False,afterBootInventoryTimeouts=[],afterBootInventoryReady=False)
  def run(args,timeout,**kw):
   calls.append((args,timeout));x=results.pop(0)
   if x=='timeout':raise sp.TimeoutExpired(args,timeout)
   if isinstance(x,BaseException):raise x
   return sp.CompletedProcess(args,x,b'{}',b'')
  return calls,logs,report,run
 def test_exact_source(self):
  old=r.exact(REPO,r.git(REPO,'rev-parse','HEAD').decode().strip(),r.OLD,r.OLD_SHA)
  m=types.ModuleType('runtime_v2_test');m.__file__=str(REPO/r.OLD);exec(compile(old,m.__file__,'exec'),m.__dict__)
  v2=m.derive((REPO/m.OLD).read_bytes());new=r.derive(v2)
  self.assertEqual(new[new.index("            need(cmd('model'"):],v2[v2.index("            need(cmd('model'"):])
  self.assertEqual(new.count('ensure_runtime(cmd,jsoncmd,report)'),1)
  cwd=Path.cwd()
  try:os.chdir(REPO);self.native.check()
  finally:os.chdir(cwd)
 def test_first_success_and_timeout_retry(self):
  for results,want in (([0],[(r.LIST,45)]),(['timeout',0],[(r.LIST,45),(r.LIST,120)])):
   calls,logs,report,run=self.fake(results);self.assertEqual(r.afterboot(self.fixture.v,run,logs.append,report),'{}');self.assertEqual(calls,want)
   self.assertEqual(report['afterBootInventoryAttempts'],len(want));self.assertEqual(report['afterBootInventoryTimeouts'],[r.timeout_row(1,45)] if len(want)==2 else [])
   self.assertEqual(logs[-1]['label'],'after-boot')
 def test_no_broad_retry_two_timeouts(self):
  cases=([1],[RuntimeError('owned inventory child exit unconfirmed')],[self.fixture.v.OutputLimit('synthetic cap')],[sp.TimeoutExpired(['other'],45)],['timeout','timeout'],['timeout',1])
  for results in cases:
   count=len(results);calls,logs,report,run=self.fake(list(results))
   with self.assertRaises((RuntimeError,sp.TimeoutExpired)):r.afterboot(self.fixture.v,run,logs.append,report)
   self.assertEqual(len(calls),count);self.assertFalse(report['afterBootInventoryReady'])
  calls,logs,report,run=self.fake(['timeout','timeout'])
  with self.assertRaises(sp.TimeoutExpired):r.afterboot(self.fixture.v,run,logs.append,report)
  self.assertEqual(report['afterBootInventoryTimeouts'],[r.timeout_row(1,45),r.timeout_row(2,120)])
 def test_local_direct_child_exit(self):
  collector=r.strict_bounded((REPO/r.CLEAN).read_bytes())
  with tempfile.TemporaryDirectory() as t:
   pidfile=Path(t)/'pid'
   args=[sys.executable,'-c','import os,time,sys;open(sys.argv[1],"w").write(str(os.getpid()));time.sleep(30)',str(pidfile)]
   with self.assertRaises(sp.TimeoutExpired) as got:collector(args,timeout=1,check=False,capture_output=True,text=True)
   self.assertEqual(got.exception.cmd,args);self.assertEqual(got.exception.timeout,1);pid=int(pidfile.read_text())
   with self.assertRaises(ProcessLookupError):os.kill(pid,0)
 def receipt(self,installed,retried):
  report,rows=self.fixture.fixture();report.update(kind=r.KIND,runtimeInstallAttempted=installed,runtimeReady=True,runtimeInitialStatus='missing' if installed else 'ready',runtimePostStatus='ready' if installed else 'not-needed',afterBootInventoryAttempts=2 if retried else 1,afterBootInventoryRetryAttempted=retried,afterBootInventoryTimeouts=[r.timeout_row(1,45)] if retried else [],afterBootInventoryReady=True)
  if installed:
   rows[2]['stdout']=js({'runtimes':[]}).decode();ready={'runtimes':[dict(identifier=self.fixture.r.RT,version='27.3',buildversion='24C64',isAvailable=True)]}
   rows[3:3]=[dict(label='runtime-install',argv=['xcodebuild','-downloadPlatform','iOS','-buildVersion','27.3'],code=0,stdout='',stderr=''),dict(label='runtimes-post-install',argv=['xcrun','simctl','list','runtimes','-j'],code=0,stdout=js(ready).decode(),stderr='')]
  if retried:rows.insert(8+(2 if installed else 0),dict(inventoryTimeout=r.timeout_row(1,45)))
  rows[-1]['diagnostic']=copy.deepcopy(report);return report,rows
 def replay(self,report,rows):return self.receiver.positive(self.fixture.pack(report,rows),self.fixture.r,self.fixture.v,self.fixture.rec)
 def test_receiver_all_variants_and_negatives(self):
  for installed in (False,True):
   for retried in (False,True):
    report,rows=self.receipt(installed,retried);x=self.replay(report,rows)
    self.assertEqual(x['afterBootInventoryRetryAttempted'],retried);self.assertEqual(x['runtimeInstallAttempted'],installed);self.assertFalse(x['productEvidence'])
  for change in ('old-kind','missing-timeout','two-timeouts','unconfirmed-exit','wrong-inventory','wrong-timeout','unknown-attempts','wrong-boot-device','post-runtime-missing','wrong-case'):
   report,rows=self.receipt(True,True);idx=10
   if change=='old-kind':report['kind']='duo-native-pose-mapping-runtime-install-v2'
   elif change=='missing-timeout':rows.pop(idx)
   elif change=='two-timeouts':rows.insert(idx+1,dict(inventoryTimeout=r.timeout_row(2,120)))
   elif change=='unconfirmed-exit':rows[idx]['inventoryTimeout']['ownedChildExitConfirmed']=False
   elif change=='wrong-inventory':rows[idx]['inventoryTimeout']['argv']=['xcrun','simctl','list','devices','available','-j']
   elif change=='wrong-timeout':rows[idx]['inventoryTimeout']['timeoutSeconds']=20
   elif change=='unknown-attempts':report['afterBootInventoryAttempts']=3
   elif change=='wrong-boot-device':rows[idx+1]['stdout']=rows[idx+1]['stdout'].replace('Booted','Shutdown')
   elif change=='post-runtime-missing':rows[4]['stdout']=js({'runtimes':[]}).decode()
   elif change=='wrong-case':rows[-2]['stdout']=rows[-2]['stdout'].replace('testNativePoseMapping','testWrong')
   rows[-1]['diagnostic']=copy.deepcopy(report)
   with self.subTest(change=change),self.assertRaises((ValueError,RuntimeError)):self.replay(report,rows)
  report,rows=self.receipt(True,True);report.update(nativeHingeVerified=False,mappingObserved=False,afterBootInventoryReady=False,blocker='two timeouts')
  self.assertEqual(self.replay(report,rows)['classification'],'blocked-or-incomplete-no-pose-proof')
if __name__=='__main__':unittest.main()
