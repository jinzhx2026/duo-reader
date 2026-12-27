"""Synthetic exact runtime/Metal/RC gates, no Apple toolchain."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import setup as s
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.mods=s.modules(REPO)
 def run_fake(self,phase,kind):
  v,metal,c,col,rt,pure=self.mods;seen=[];counter=0
  def fake(args,**kwargs):
   nonlocal counter
   seen.append(args);rc=0;out=b'';err=b''
   if args==['uname','-m']:out=b'arm64\n'
   elif args==['xcodebuild','-version']:out=(v.XCODE+'\n').encode()
   elif args==['xcrun','--sdk','iphonesimulator','--show-sdk-version']:out=b'27.3\n'
   elif args[1:4]==['-I','-B','-c']:out=(v.DEVELOPER_RC+'\n').encode()
   elif args==['xcrun','--sdk','iphonesimulator','--show-sdk-path']:out=((v.DEVELOPER if kind=='sdk-mismatch' else v.DEVELOPER_RC)+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk\n').encode()
   elif args==['xcrun','--sdk','iphonesimulator','swiftc','--version']:out=b'Apple Swift version synthetic\nTarget: arm64-apple-macosx27.3\n'
   elif args==metal.PROBE:
    counter+=1
    if counter==1 and kind=='metal-missing':rc=1;err=('error: error: '+metal.MISSING+'\n').encode()
    elif kind=='metal-unknown':rc=1;err=b'unknown failure'
    else:out=b'Apple metal version 1.0\n'
   elif args==metal.INSTALL:pass
   elif args==['xcrun','--no-cache','--sdk','iphonesimulator','metal','--version']:out=b'Apple metal version 1.0\n'
   elif args[0]=='xcrun' and 'metallib' in args:Path('../probe.metallib').write_bytes(b'synthetic-link-test')
   elif args[0]=='xcrun' and 'metal' in args:Path('../probe.air').write_bytes(b'synthetic-compile-test')
   elif args==rt.LIST:
    counter+=1
    target=dict(identifier=rt.RT,version='27.3',buildversion='24C64',isAvailable=True,supportedDeviceTypes=[{'identifier':'com.apple.CoreSimulator.SimDeviceType.iPhone-17'}])
    if kind=='runtime-missing' and counter==1:rows=[]
    elif kind=='runtime-unavailable':rows=[dict(target,isAvailable=False)]
    elif kind=='runtime-wrong':rows=[dict(target,buildversion='other')]
    elif kind=='runtime-conflict':rows=[target,dict(target,identifier=rt.RT+'-other')]
    elif kind=='runtime-malformed':rows=[{'identifier':'unknown'}]
    else:rows=[target]
    import json
    out=json.dumps({'runtimes':rows}).encode()
   elif args==rt.INSTALL:pass
   else:raise AssertionError('unexpected command '+str(args))
   return sp.CompletedProcess(args,rc,out,err)
  with tempfile.TemporaryDirectory() as td:
   old=Path.cwd();root=Path(td)/'repo';root.mkdir();os.chdir(root)
   try:
    with patch.dict(os.environ,{'DEVELOPER_DIR':v.DEVELOPER}):
     if kind in ('sdk-mismatch','metal-unknown','runtime-unavailable','runtime-wrong','runtime-conflict','runtime-malformed'):
      with self.assertRaises((ValueError,RuntimeError)):s.setup(phase,self.mods,fake)
     else:s.setup(phase,self.mods,fake)
   finally:os.chdir(old)
  return seen
 def test_exact_rc_sdk(self):
  self.assertTrue(self.run_fake('toolchain','ready'))
  self.assertTrue(self.run_fake('toolchain','sdk-mismatch'))
 def test_exact_metal_observed_only(self):
  m=self.mods[1]
  self.assertEqual(self.run_fake('metal','metal-missing').count(m.INSTALL),1)
  self.assertNotIn(m.INSTALL,self.run_fake('metal','ready'))
  self.assertNotIn(m.INSTALL,self.run_fake('metal','metal-unknown'))
 def test_exact_runtime_absent_only(self):
  rt=self.mods[4]
  self.assertEqual(self.run_fake('runtime','runtime-missing').count(rt.INSTALL),1)
  for kind in ('ready','runtime-unavailable','runtime-wrong','runtime-conflict','runtime-malformed'):
   with self.subTest(kind=kind):self.assertNotIn(rt.INSTALL,self.run_fake('runtime',kind))
if __name__=='__main__':unittest.main()
