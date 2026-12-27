"""Synthetic V4 probe/install and exact receipt gate; no actual Mac/tool download."""
import copy,json,os,subprocess as sp,sys,types,unittest
from pathlib import Path
import run as r,diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve()
VERSION='Apple metal version 32023.404 (metalfe-32023.404)\nTarget: air64-apple-darwin\n'
MISSING='error: '+r.MISSING+'\n'
def row(label,args,code=0,stdout='',stderr=''):return dict(label=label,argv=args,code=code,stdout=stdout,stderr=stderr)
def initial():return dict(metalInitialStatus='unknown',metalPostStatus='unknown',metalReady=False,metalInstallAttempted=False)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.native=r.load(REPO);cls.receiver=d.load(REPO);cls.old,_,cls.v3text=r.previous(REPO)
  ref=r.git(REPO,'rev-parse','HEAD').decode().strip()
  olddiag=r.module(r.exact(REPO,ref,d.OLD,d.OLD_SHA),REPO/d.OLD,'v3_fixture_d')
  name='ci/duo-pose-afterboot-retry-draft/test_retry.py'
  raw=r.exact(REPO,ref,name,'27f85719d71ed8423311a88c3e7d9654842bf7c8709024bf03010e1396b9c74b')
  text=raw.decode().replace('import run as r,diagnostic as d','').replace('\nREPO=Path(sys.argv.pop(1)).resolve()\n','\n')
  m=types.ModuleType('v3_metal_test_fixture');m.__dict__.update(r=cls.old,d=olddiag,REPO=REPO);exec(compile(text,str(REPO/name),'exec'),m.__dict__)
  m.Tests.setUpClass();cls.fixture=m.Tests()
 def test_exact_source_and_existing_runtime_afterboot(self):
  v4=r.derive(self.v3text)
  self.assertEqual(v4.replace("            ensure_metal(v2,strict_inventory_run,emit,report)\n","").replace("'kind':'duo-native-pose-mapping-metal-toolchain-v4','metalInitialStatus':'unknown','metalPostStatus':'unknown','metalReady':False,'metalInstallAttempted':False","'kind':'duo-native-pose-mapping-afterboot-retry-v3'"),self.v3text)
  self.assertEqual(v4.count("cmd('build',"),1)
  self.assertLess(v4.index("cmd('xcodegen'"),v4.index("ensure_metal(v2,strict_inventory_run,emit,report)"))
  self.assertLess(v4.index("ensure_metal(v2,strict_inventory_run,emit,report)"),v4.index("cmd('build',"))
  old=Path.cwd()
  try:os.chdir(REPO);self.native.check()
  finally:os.chdir(old)
 def fake(self,results):
  calls=[];rows=[];report=initial()
  def run(args,timeout,**kw):
   calls.append((args,timeout));x=results.pop(0)
   if isinstance(x,BaseException):raise x
   code,a,b=x
   return sp.CompletedProcess(args,code,a.encode(),b.encode())
  return calls,rows,report,run
 def test_ready_and_one_conditional_install(self):
  for results,expected in (([(0,VERSION,'')],[(r.PROBE,45)]),([(1,'',MISSING),(0,'',''),(0,VERSION,'')],[(r.PROBE,45),(r.INSTALL,540),(r.PROBE,45)])):
   calls,rows,report,run=self.fake(list(results))
   r.ensure_metal(self.fixture.fixture.v,run,rows.append,report)
   self.assertEqual(calls,expected);self.assertTrue(report['metalReady'])
   self.assertEqual(report['metalInstallAttempted'],len(expected)==3)
   self.assertEqual([row['label'] for row in rows],['metal-probe'] if len(expected)==1 else ['metal-probe','metal-install','metal-post-install'])
 def test_fail_closed_no_other_retry(self):
  cases=([(1,'','unknown tool failure')],[(0,'','')],[(1,'',MISSING+'unrelated\n')],
         [(1,'',MISSING),(1,'','install failed')],[(1,'',MISSING),(0,'',''),(1,'',MISSING)],
         [(1,'',MISSING),(0,'',''),(0,'','')],[sp.TimeoutExpired(r.PROBE,45)],
         [(1,'',MISSING),sp.TimeoutExpired(r.INSTALL,540)],[(1,'',MISSING),(0,'',''),sp.TimeoutExpired(r.PROBE,45)])
  for results in cases:
   with self.subTest(results=results):
    calls,rows,report,run=self.fake(list(results))
    with self.assertRaises((RuntimeError,sp.TimeoutExpired)):r.ensure_metal(self.fixture.fixture.v,run,rows.append,report)
    self.assertEqual(len(calls),len(results));self.assertFalse(report['metalReady'])
    if len(results)==1:self.assertFalse(report['metalInstallAttempted'])
 def receipt(self,runtime_install=False,retried=False,metal_install=False):
  report,rows=self.fixture.receipt(runtime_install,retried)
  report.update(kind=r.KIND,metalInitialStatus='missing' if metal_install else 'ready',metalPostStatus='ready' if metal_install else 'not-needed',metalReady=True,metalInstallAttempted=metal_install)
  i=next(i for i,x in enumerate(rows) if x.get('label')=='build')
  new=[row('metal-probe',r.PROBE,1,'',MISSING),row('metal-install',r.INSTALL),row('metal-post-install',r.PROBE,0,VERSION)] if metal_install else [row('metal-probe',r.PROBE,0,VERSION)]
  rows[i:i]=new;rows[-1]['diagnostic']=copy.deepcopy(report);return report,rows
 def replay(self,report,rows):return self.receiver.positive(self.fixture.fixture.pack(report,rows),self.fixture.fixture.r,self.fixture.fixture.v,self.fixture.fixture.rec)
 def test_receiver_eight_exact_variants(self):
  for runtime_install in (False,True):
   for retried in (False,True):
    for metal_install in (False,True):
     with self.subTest(runtime=runtime_install,retry=retried,metal=metal_install):
      report,rows=self.receipt(runtime_install,retried,metal_install);x=self.replay(report,rows)
      self.assertTrue(x['metalReady']);self.assertEqual(x['metalInstallAttempted'],metal_install)
      self.assertEqual(x['afterBootInventoryRetryAttempted'],retried);self.assertEqual(x['runtimeInstallAttempted'],runtime_install);self.assertFalse(x['productEvidence'])
 def test_receiver_blocked_metal_prefixes(self):
  for branch in ('unknown','install-failed','post-missing','probe-timeout','install-timeout','post-timeout','build-failed'):
   report,rows=self.receipt(True,False,True);i=next(i for i,x in enumerate(rows) if x.get('label')=='metal-probe')
   report.update(nativeHingeVerified=False,mappingObserved=False,blocker='synthetic failed command',rows=[])
   if branch=='unknown':
    report.update(initial());report['metalInitialStatus']='unknown';rows=rows[:i]+[row('metal-probe',r.PROBE,1,'','other error')]
   elif branch=='install-failed':
    report.update(metalReady=False,metalPostStatus='unknown');rows=rows[:i+2];rows[-1]['code']=1
   elif branch=='post-missing':
    report.update(metalReady=False,metalPostStatus='missing');rows=rows[:i+3];rows[-1]=row('metal-post-install',r.PROBE,1,'',MISSING)
   elif branch=='probe-timeout':
    report.update(initial());rows=rows[:i]
   elif branch=='install-timeout':
    report.update(metalReady=False,metalPostStatus='unknown');rows=rows[:i+1]
   elif branch=='post-timeout':
    report.update(metalReady=False,metalPostStatus='unknown');rows=rows[:i+2]
   else:
    rows=rows[:i+4];rows[-1]['code']=65
   rows.append({'diagnostic':copy.deepcopy(report)})
   self.assertEqual(self.replay(report,rows)['classification'],'blocked-or-incomplete-no-pose-proof')
 def test_receiver_rejects_malformed_metal_and_prior_gates(self):
  for bad in ('old-kind','probe-missing','duplicate','reordered','wrong-command','unknown-missing','install-failed','post-failed','wrong-flags','build-before','bad-code','wrong-summary','cleanup','no-build-pose','build-failed-pose','signal-missing'):
   report,rows=self.receipt(True,True,True);i=next(i for i,x in enumerate(rows) if x.get('label')=='metal-probe')
   if bad=='old-kind':report['kind']='duo-native-pose-mapping-afterboot-retry-v3'
   elif bad=='probe-missing':rows.pop(i)
   elif bad=='duplicate':rows.insert(i,copy.deepcopy(rows[i]))
   elif bad=='reordered':rows[i],rows[i+1]=rows[i+1],rows[i]
   elif bad=='wrong-command':rows[i]['argv']=['xcrun','metal','--version']
   elif bad=='unknown-missing':rows[i]['stderr']='other error'
   elif bad=='install-failed':rows[i+1]['code']=1
   elif bad=='post-failed':rows[i+2]['code']=1
   elif bad=='wrong-flags':report['metalReady']=False
   elif bad=='build-before':rows[i],rows[i+3]=rows[i+3],rows[i]
   elif bad=='bad-code':rows[i]['code']=True
   elif bad=='wrong-summary':rows[-2]['stdout']=rows[-2]['stdout'].replace('testNativePoseMapping','testWrong')
   elif bad=='cleanup':report['cleanupConfirmed']=False
   elif bad=='no-build-pose':rows.pop(i+3);report.update(nativeHingeVerified=False,mappingObserved=False,blocker='synthetic')
   elif bad=='build-failed-pose':rows[i+3]['code']=65;report.update(nativeHingeVerified=False,mappingObserved=False,blocker='synthetic')
   elif bad=='signal-missing':rows[i]['code']=-9
   rows[-1]['diagnostic']=copy.deepcopy(report)
   with self.subTest(bad=bad),self.assertRaises((ValueError,RuntimeError)):self.replay(report,rows)
if __name__=='__main__':unittest.main()
