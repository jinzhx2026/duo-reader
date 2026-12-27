"""Source checks and synthetic command separation. No Swift or simulator."""
import subprocess as sp,sys,unittest
from pathlib import Path
import run as r
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
class Tests(unittest.TestCase):
 def test_exact_source(self):
  sp.run([sys.executable,'-I','-B',str(Path(__file__).with_name('run.py').resolve()),'check','--ref',REF],cwd=REPO,check=True,timeout=180)
 def test_independent_skip_and_marker(self):
  for fail in (None,'compile-tail','compile-state','probe-tail','probe-state','simulator-helper-typecheck'):
   calls=[]
   def invoke(name,seconds,cmd):
    calls.append(name)
    if name==fail:return 1,''
    return 0,r.MARKERS[0] if name=='probe-tail' else r.MARKERS[1] if name=='probe-state' else ''
   result=r.run_phases('/MacSDK','/SimSDK',invoke,lambda _: 'same')
   self.assertEqual(all(result.values()),fail is None)
   self.assertIn('compile-state',calls);self.assertIn('simulator-helper-typecheck',calls)
   if fail=='compile-tail':self.assertNotIn('probe-tail',calls)
   if fail=='compile-state':self.assertNotIn('probe-state',calls)
  for invalid in ('',r.MARKERS[0]+'\n'+r.MARKERS[0]):
   res=r.run_phases('/MacSDK','/SimSDK',lambda n,s,c:(0,invalid if n=='probe-tail' else r.MARKERS[1]),lambda _: 'hash')
   self.assertFalse(res['probe-tail']);self.assertTrue(res['probe-state'])
 def test_no_device_or_app(self):
  flat=repr(r.phase_commands('/MacSDK','/SimSDK'))
  self.assertNotIn('simctl',flat);self.assertNotIn('xcodebuild',flat);self.assertNotIn('XCTest',flat)
  self.assertIn('arm64-apple-ios27.3-simulator',flat);self.assertIn('-typecheck',flat)
if __name__=='__main__':unittest.main()
