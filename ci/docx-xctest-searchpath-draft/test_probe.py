"""Exact source preflight and synthetic same-host search directory gates; no Apple."""
import contextlib,copy,io,json,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import probe as p
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.prior,cls.lines,cls.old,cls.sources,cls.runner=p.preflight(REPO)
 def fixture(self,d):
  dev=Path(d).resolve()/'Developer';platform=dev/'Platforms/iPhoneSimulator.platform';pd=platform/'Developer';sdk=pd/'SDKs/iPhoneSimulator27.3.sdk';sdk.mkdir(parents=True);fw=pd/'Library/Frameworks';fw.mkdir(parents=True)
  inc=pd/'physical-test-module';inc.mkdir();mod=inc/'XCTest.swiftmodule';mod.mkdir();(mod/'arm64-apple-ios-simulator.swiftinterface').write_text('// swift-module-flags: -target arm64-apple-ios18.0-simulator -module-name XCTest\n// synthetic compatible file')
  x=dict(TARGET_NAME=p.TARGET,PRODUCT_TYPE=p.PRODUCT,PLATFORM_NAME='iphonesimulator',IPHONEOS_DEPLOYMENT_TARGET='27.3',SWIFT_VERSION='5.0',CODE_SIGNING_ALLOWED='NO',SDKROOT=str(sdk),PLATFORM_DIR=str(platform),DEVELOPER_DIR=str(dev),ENABLE_TESTING_SEARCH_PATHS='YES',SWIFT_INCLUDE_PATHS=str(inc))
  return sdk,fw,inc,x
 def raw(self,x):return json.dumps([dict(target=p.TARGET,buildSettings=x)]).encode()
 def test_exact_source_and_no_app_project(self):
  self.assertEqual(self.sources[3],self.prior.make(False));self.assertIn(b'productType = "com.apple.product-type.bundle.ui-testing"',p.PROJECT);self.assertIn(b'buildPhases = (); buildRules = (); dependencies = ();',p.PROJECT)
  self.assertNotIn(b'XCRemoteSwiftPackageReference',p.PROJECT);self.assertNotIn(b'ENABLE_TESTING_SEARCH_PATHS',p.PROJECT)
  cmd=p.settings_command(Path('/fixture/SettingsOnly.xcodeproj'));self.assertIn('-showBuildSettings',cmd);self.assertIn('-disableAutomaticPackageResolution',cmd);self.assertIn('CODE_SIGNING_ALLOWED=NO',cmd);self.assertNotIn('build',cmd);self.assertNotIn('test',cmd)
 def test_unique_physical_discovery(self):
  with tempfile.TemporaryDirectory() as d:
   sdk,fw,inc,x=self.fixture(d)
   self.assertEqual(p.discover(self.raw(x),str(sdk),str(fw)),(p.outcome('unique-compatible-xctest-module',1,1),inc))
   x['SWIFT_SYSTEM_INCLUDE_PATHS']=str(inc)
   self.assertEqual(p.discover(self.raw(x),str(sdk),str(fw)),(p.outcome('unique-compatible-xctest-module',1,1),inc))
 def test_discovery_negatives(self):
  for kind,want in [('no-setting','testing-setting-not-enabled'),('no-path','no-reported-swift-include'),('unexpanded','unresolved-reported-include'),('foreign','foreign-or-aliased-include'),('alias','foreign-or-aliased-include'),('module-alias','foreign-or-aliased-include'),('file-alias','foreign-or-aliased-include'),('wrong-arch','no-compatible-xctest-module'),('wrong-metadata','module-metadata-unconfirmed'),('framework','foreign-or-aliased-include'),('ambiguous','ambiguous-compatible-xctest-module'),('wrong-sdk','settings-invalid'),('wrong-target','settings-invalid'),('wrong-platform','settings-invalid'),('sign','settings-invalid')]:
   with self.subTest(kind=kind),tempfile.TemporaryDirectory() as d:
    sdk,fw,inc,x=self.fixture(d);module=inc/'XCTest.swiftmodule';file=module/'arm64-apple-ios-simulator.swiftinterface'
    if kind=='no-setting':x.pop('ENABLE_TESTING_SEARCH_PATHS')
    elif kind=='no-path':x.pop('SWIFT_INCLUDE_PATHS')
    elif kind=='unexpanded':x['SWIFT_INCLUDE_PATHS']='$(inherited)'
    elif kind=='foreign':x['SWIFT_INCLUDE_PATHS']=d
    elif kind=='alias':q=inc.parent/'alias';q.symlink_to(inc,target_is_directory=True);x['SWIFT_INCLUDE_PATHS']=str(q)
    elif kind=='module-alias':q=inc/'real';module.rename(q);module.symlink_to(q,target_is_directory=True)
    elif kind=='file-alias':q=module/'other';file.rename(q);file.symlink_to(q)
    elif kind=='wrong-arch':file.rename(module/'arm64-apple-ios.swiftinterface')
    elif kind=='wrong-metadata':file.write_text('// swift-module-flags: -target arm64-apple-ios18.0 -module-name Other\n')
    elif kind=='framework':x['SWIFT_INCLUDE_PATHS']=str(fw)
    elif kind=='ambiguous':
     q=inc.parent/'other';m=q/'XCTest.swiftmodule';m.mkdir(parents=True);(m/'arm64-apple-ios-simulator.swiftmodule').write_bytes(b'synthetic');x['SWIFT_INCLUDE_PATHS']=[str(inc),str(q)]
    elif kind=='wrong-sdk':x['SDKROOT']=d
    elif kind=='wrong-target':x['PRODUCT_TYPE']='com.apple.product-type.application'
    elif kind=='wrong-platform':x['PLATFORM_NAME']='iphoneos'
    elif kind=='sign':x['CODE_SIGNING_ALLOWED']='YES'
    result,path=p.discover(self.raw(x),str(sdk),str(fw));self.assertEqual(result['status'],want);self.assertIsNone(path);self.assertNotIn(d,str(result))
 def case(self,kind):
  seen=[]
  with tempfile.TemporaryDirectory() as d,tempfile.TemporaryDirectory() as work:
   sdk,fw,inc,x=self.fixture(d)
   def fake(argv,**kw):
    i=len(seen);seen.append((argv,kw))
    if i==3:
     self.assertEqual(argv,p.settings_command(Path(work)/'SettingsOnly.xcodeproj'));self.assertEqual(kw['timeout'],45)
     if kind=='settings-fail':return sp.CompletedProcess(argv,1,b'',b'private path')
     if kind=='no-path':x.pop('SWIFT_INCLUDE_PATHS')
     return sp.CompletedProcess(argv,0,self.raw(x),b'private path')
    src=Path(argv[-1]);self.assertEqual(src.read_bytes(),self.sources[i if i<3 else 3]);self.assertEqual(argv[:len(self.old.FLAGS)],self.old.FLAGS)
    if i<3:
     self.assertNotIn('-I',argv)
     if kind=='prefix-block' and i==1:return sp.CompletedProcess(argv,1,b'',b'error: no such module secret')
    else:
     self.assertEqual(argv[argv.index('-I')+1],str(inc));self.assertEqual(argv.count('-I'),1);self.assertEqual(kw['timeout'],45)
     if kind=='assertion-fail':return sp.CompletedProcess(argv,1,b'',(str(src)+':5:1: error: cannot find secret in scope').encode())
    return sp.CompletedProcess(argv,0,b'',b'')
   rows,outcome=p.run(self.prior,self.lines,self.old,self.sources,fake,str(sdk),str(fw),work)
   with contextlib.redirect_stdout(io.StringIO()) as out:rc=p.emit(self.prior,self.lines,self.old,rows,outcome)
   self.assertNotRegex(out.getvalue(),r'private|secret|/tmp|\.swiftmodule|\.swiftinterface')
   return rows,outcome,rc,seen
 def test_admitted_only_unique_path(self):
  for kind,n,rc in [('prefix-block',2,2),('settings-fail',4,2),('no-path',4,2),('assertion-fail',5,2),('pass',5,0)]:
   with self.subTest(kind=kind):
    rows,outcome,status,seen=self.case(kind);self.assertEqual((len(seen),status),(n,rc))
    if kind=='pass':self.assertEqual(outcome['status'],'unique-compatible-xctest-module')
    if kind=='assertion-fail':self.assertEqual(rows[-1]['localization']['summary']['sites'][0]['publicCall'],'XCTAssertTrue')
 def test_sanitized_validation_and_retention(self):
  rows,discovery,_,_=self.case('pass')
  for x,y in ((rows,p.outcome('no-compatible-xctest-module',1)),(rows[:3],discovery),([dict(phase='private',category='pass')],None)):
   with contextlib.redirect_stdout(io.StringIO()) as out:
    with self.assertRaises(ValueError):p.emit(self.prior,self.lines,self.old,x,y)
   self.assertEqual(out.getvalue(),'')
  with tempfile.TemporaryDirectory() as d:
   work=None
   with self.assertRaises(ValueError):
    with p.RetainedTemporaryDirectory(dir=d) as work:
     (Path(work)/'public-synthetic').write_text('synthetic');raise ValueError('uncertain')
   self.assertTrue((Path(work)/'public-synthetic').is_file())
if __name__=='__main__':unittest.main()
