"""Offline exact preflight and synthetic command paths; no actual Swift or Mac."""
import copy,os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import probe as p
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.sources,cls.runner=p.preflight(REPO)
 def test_exact_source_preflight(self):
  self.assertEqual(p.sha(self.sources[3]),p.OLD_SHA);self.assertEqual(p.sha(self.sources[4]),p.NEW_SHA);self.assertEqual(self.sources[3].replace(b'final class DOCXRootTests:',b'final class DOCXFormalBaselineRestoreTests:',1),self.sources[4]);self.assertEqual(self.sources[:3],p.PROBES);self.assertTrue(callable(self.runner))
 def test_canonical_path_and_wrong_sdk(self):
  with tempfile.TemporaryDirectory() as d:
   dev=Path(d)/'Developer';root=dev/'Platforms/iPhoneSimulator.platform/Developer/SDKs';sdk=root/'iPhoneSimulator27.3.sdk';sdk.mkdir(parents=True);(root/'iPhoneSimulator.sdk').symlink_to(sdk,target_is_directory=True)
   frameworks=dev/'Platforms/iPhoneSimulator.platform/Developer/Library/Frameworks';(frameworks/'XCTest.framework').mkdir(parents=True)
   self.assertEqual(p.canonical(dev,sdk),(str(dev),str(sdk),str(frameworks)))
   other=root/'Other.sdk';other.mkdir()
   with self.assertRaises(ValueError):p.canonical(dev,other)
   (root/'iPhoneSimulator.sdk').unlink();(root/'iPhoneSimulator.sdk').symlink_to(Path(d),target_is_directory=True)
   with self.assertRaises(ValueError):p.canonical(dev,Path(d))
 def test_fixed_categories(self):
  path=Path('/private/source.swift')
  for rc,raw,want in ((0,b'warning: synthetic','pass'),(0,b'error: contradictory','unknown-diagnostic'),(1,b"error: no such module 'XCTest'",'module-not-found'),(1,b"error: could not build Objective-C module 'XCTest'",'module-load-or-dependency'),(1,b'/private/source.swift:3:2: error: sentinel private token','source-diagnostic'),(1,b'other arbitrary private output','unknown-diagnostic'),(-9,b'','compiler-crash'),(1,b'Stack dump:\nprivate','compiler-crash')):
   with self.subTest(want=want):self.assertEqual(p.classify(sp.CompletedProcess([],rc,b'',raw),path),want)
 def case(self,kind):
  seen=[]
  def fake(argv,**kw):
   idx=len(seen);seen.append((argv,kw));src=Path(argv[-1]);cache=Path(argv[-3])
   self.assertEqual(argv,p.FLAGS+['-sdk','sdk','-F','frameworks','-module-cache-path',str(cache),'-typecheck',str(src)])
   self.assertEqual(src.read_bytes(),self.sources[idx]);self.assertEqual(kw['timeout'],p.TIMEOUTS[idx]);self.assertEqual(list(cache.iterdir()),[])
   if kind=='frontend-no-module' and idx==0:return sp.CompletedProcess(argv,1,b'',b'error: no such module X')
   if kind=='xctest-load' and idx==1:return sp.CompletedProcess(argv,1,b'',b'error: could not build module X')
   if kind=='xcui-body' and idx==2:return sp.CompletedProcess(argv,1,b'',(str(src)+':1:1: error: unsupported type').encode())
   if kind=='old-source' and idx==3:return sp.CompletedProcess(argv,1,b'',(str(src)+':1:1: error: private').encode())
   if kind=='old-timeout' and idx==3:raise sp.TimeoutExpired(argv,kw['timeout'])
   if kind=='wrong-timeout' and idx==1:raise sp.TimeoutExpired(['other'],99)
   if kind=='unknown-child' and idx==1:raise RuntimeError('owned inventory child exit unconfirmed')
   if kind=='new-fail' and idx==4:return sp.CompletedProcess(argv,1,b'',b'private content')
   return sp.CompletedProcess(argv,0,b'',b'')
  with tempfile.TemporaryDirectory() as d:rows=p.run_layers(self.sources,fake,'sdk','frameworks',d)
  self.assertEqual(len({x[0][-3] for x in seen}),len(seen))
  return rows,p.validate(rows)
 def test_admission_and_prefix(self):
  for kind,count,last,ok in [('pass',5,'pass',True),('frontend-no-module',1,'module-not-found',False),('xctest-load',2,'module-load-or-dependency',False),('xcui-body',3,'source-diagnostic',False),('old-source',5,'pass',False),('old-timeout',4,'timeout-owned-child-exited',False),('wrong-timeout',2,'command-error',False),('unknown-child',2,'owned-child-exit-unconfirmed',False),('new-fail',5,'unknown-diagnostic',False)]:
   with self.subTest(kind=kind):
    rows,complete=self.case(kind);self.assertEqual((len(rows),rows[-1]['category'],complete),(count,last,ok));self.assertNotIn('private',str(rows))
 def test_strict_negative(self):
  rows,_=self.case('pass')
  for bad in (rows[:2],[dict(phase='xcui-types',category='pass')],rows+rows[:1],[dict(rows[0],raw='private')], [dict(phase=p.PHASES[0],category='unknown')]):
   with self.assertRaises(ValueError):p.validate(bad)
  x=copy.deepcopy(rows);x[1]['category']='module-not-found'
  with self.assertRaises(ValueError):p.validate(x)
  x,_=self.case('old-source')
  with self.assertRaises(ValueError):p.validate(x[:4])
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError):p.run_layers((b'invalid',)+self.sources[1:],lambda *_:None,'sdk','frameworks',d)
 def test_no_host_admission(self):
  with patch.dict(os.environ,{'GITHUB_ACTIONS':'false'}):
   with self.assertRaises(ValueError):p.admit(lambda *_:self.fail('no command admitted'))
if __name__=='__main__':unittest.main()
