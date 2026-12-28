"""Exact source preflight plus synthetic same-host path, full typecheck and budget negatives."""
import contextlib,copy,io,json,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import probe as p
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.search,cls.assertions,cls.lines,cls.old,cls.micro,cls.body,cls.runner=p.preflight(REPO)
 def fixture(self,d):
  dev=Path(d).resolve()/'Developer';platform=dev/'Platforms/iPhoneSimulator.platform';pd=platform/'Developer';sdk=pd/'SDKs/iPhoneSimulator27.3.sdk';sdk.mkdir(parents=True);fw=pd/'Library/Frameworks';fw.mkdir(parents=True)
  inc=pd/'effective-module';inc.mkdir();module=inc/'XCTest.swiftmodule';module.mkdir();artifact=module/'arm64-apple-ios-simulator.swiftinterface';artifact.write_text('// swift-module-flags: -target arm64-apple-ios18.0-simulator -module-name XCTest\n')
  context=dict(TARGET_NAME=self.search.TARGET,PRODUCT_TYPE=self.search.PRODUCT,PLATFORM_NAME='iphonesimulator',IPHONEOS_DEPLOYMENT_TARGET='27.3',SWIFT_VERSION='5.0',CODE_SIGNING_ALLOWED='NO',SDKROOT=str(sdk),PLATFORM_DIR=str(platform),DEVELOPER_DIR=str(dev),ENABLE_TESTING_SEARCH_PATHS='YES',SWIFT_INCLUDE_PATHS=str(inc))
  return sdk,fw,inc,artifact,context
 def test_exact_source_time_budget(self):
  self.assertEqual(p.sha(self.body),p.BODY_SHA);self.assertEqual(len(self.body.splitlines()),368);self.assertEqual((p.PRIOR_BOUND,p.FULL_BOUND,p.REQUIRED),(220,77,327))
  self.assertIn(b'XCTAssertTrue(restoredTogether',self.body);self.assertIn(b'let restoreDeadline = ProcessInfo.processInfo.systemUptime + 60',self.body)
  self.assertEqual(self.micro[3],self.assertions.make(False))
 def case(self,kind):
  seen=[];clock=[0];deadline=100 if kind=='initial-budget' else 400
  with tempfile.TemporaryDirectory() as d,tempfile.TemporaryDirectory() as work:
   sdk,fw,inc,artifact,context=self.fixture(d)
   def fake(argv,**kw):
    i=len(seen);seen.append((argv,kw))
    if i==3:
     self.assertEqual(argv,self.search.settings_command(Path(work)/'same-host'/'SettingsOnly.xcodeproj'));self.assertEqual(kw['timeout'],45)
     if kind=='settings-no-path':context.pop('SWIFT_INCLUDE_PATHS')
     return sp.CompletedProcess(argv,0,json.dumps([dict(target=self.search.TARGET,buildSettings=context)]).encode(),b'private hidden')
    src=Path(argv[-1]);self.assertEqual(src.read_bytes(),self.micro[i] if i<3 else self.micro[3] if i==4 else self.body)
    self.assertEqual(argv[:len(self.old.FLAGS)],self.old.FLAGS)
    if i<3:
     self.assertNotIn('-I',argv);self.assertEqual(kw['timeout'],p.PRIOR_CAPS[i])
     if kind=='prior-budget' and i==0:clock[0]=250
     if kind=='minimum-fail' and i==2:return sp.CompletedProcess(argv,1,b'',b'error: no such module private')
    else:
     self.assertEqual(argv.count('-I'),1);self.assertEqual(argv[argv.index('-I')+1],str(inc))
     if i==4:
      self.assertEqual(kw['timeout'],45)
      if kind=='physical-recheck':artifact.unlink()
      if kind=='full-budget':clock[0]=300
      if kind=='micro-fail':return sp.CompletedProcess(argv,1,b'',(str(src)+':5:1: error: cannot find private in scope').encode())
     if i==5:
      self.assertEqual(kw['timeout'],75);self.assertEqual(src.name,'DOCXFormalBaselineRestoreTests.swift')
      if kind=='full-fail':return sp.CompletedProcess(argv,1,b'',(str(src)+':13:2: error: cannot find private in scope').encode())
      if kind=='full-timeout':raise sp.TimeoutExpired(argv,kw['timeout'])
    return sp.CompletedProcess(argv,0,b'',b'')
   rows,discovery,full=p.run(self.search,self.assertions,self.lines,self.old,self.micro,self.body,fake,str(sdk),str(fw),work,deadline,lambda:clock[0])
   with contextlib.redirect_stdout(io.StringIO()) as out:rc=p.emit(self.search,self.assertions,self.lines,self.old,rows,discovery,full)
   self.assertNotRegex(out.getvalue(),r'private|/tmp|\.swiftmodule|\.swiftinterface|\.swift:')
   return seen,rows,discovery,full,rc
 def test_strict_route_and_budget(self):
  for kind,n,reason in [('initial-budget',0,'initial-budget-blocked'),('prior-budget',1,'prior-budget-blocked'),('minimum-fail',3,'minimum-or-micro-blocked'),('settings-no-path',4,'minimum-or-micro-blocked'),('micro-fail',5,'minimum-or-micro-blocked'),('physical-recheck',5,'physical-recheck-blocked'),('full-budget',5,'full-budget-blocked')]:
   with self.subTest(kind=kind):
    seen,rows,disc,full,rc=self.case(kind);self.assertEqual((len(seen),full,rc),(n,p.blocked(reason),2))
 def test_actual_exact_full_readonly_comparison_synthetic_commands(self):
  for kind,category,rc in [('pass','pass',0),('full-fail','source-diagnostic',2),('full-timeout','timeout-owned-child-exited',2)]:
   with self.subTest(kind=kind):
    seen,rows,disc,full,status=self.case(kind);self.assertEqual((len(seen),full['phase'],full['category'],status),(6,p.FULL,category,rc))
    self.assertEqual(disc['status'],'unique-compatible-xctest-module')
    if kind=='full-fail':self.assertEqual(full['localization']['summary']['lines'],[13])
 def test_fixed_result_and_no_early_full(self):
  seen,rows,disc,full,_=self.case('pass')
  for a,b,c in ((rows[:2],disc,full),(rows,None,full),(rows,disc,dict(full,raw='private')),(rows,disc,p.blocked('initial-budget-blocked'))):
   with contextlib.redirect_stdout(io.StringIO()) as out:
    with self.assertRaises(ValueError):p.emit(self.search,self.assertions,self.lines,self.old,a,b,c)
   self.assertEqual(out.getvalue(),'')
if __name__=='__main__':unittest.main()
