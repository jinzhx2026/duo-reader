import sys,unittest,re,subprocess as sp
from pathlib import Path
from unittest.mock import Mock
import classifier as c
ROOT=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 def test_exact_missing_only(self):
  self.assertEqual(c.classify(1,b'',c.MISSING),'missing-exact')
  for rc,out,err in ((0,b'',c.MISSING),(-9,b'',c.MISSING),(1,b'x',c.MISSING),(1,b'',c.MISSING.rstrip()),(1,b'',c.MISSING+b'other\n'),(1,b'',b'unknown'),(1,b'',b'error: '+c.MISSING)):
   self.assertNotEqual(c.classify(rc,out,err),'missing-exact')
 def test_ready_exact_old_regex(self):
  for out,err in ((b'Apple metal version 1.2\n',b''),(b'',b'Apple LLVM version 999\n'),(b'different',b'APPLE METAL VERSION 2\n')):
   self.assertEqual(c.classify(0,out,err),'ready')
  for out,err in ((b'Apple clang version 1',b''),(b'Apple LLVM version unknown',b''),(b'',b''),(b'prefixed Apple metal version 1',b'')):
   self.assertEqual(c.classify(0,out,err),'version-unrecognized')
  self.assertEqual(c.classify(1,b'Apple metal version 1',b''),'nonzero-unknown')
 def test_stream_and_error_categories_once(self):
  self.assertEqual(c.classify(1,b'x'*65537,c.MISSING),'stream-bound')
  self.assertEqual(c.classify(0,b'Apple metal version 1',b'x'*65537),'stream-bound')
  self.assertEqual(c.classify(True,b'',b''),'invalid-result')
  args=['/usr/bin/xcrun','--sdk','iphonesimulator','metal','--version']
  for error,want in ((sp.TimeoutExpired(args,35),'timeout'),(TimeoutError(),'deadline'),(OSError(),'execution-error'),(ValueError(),'execution-error')):
   f=Mock(side_effect=error);self.assertEqual(c.diagnose(f,args,35),want);f.assert_called_once_with(args,35)
  f=Mock(return_value=sp.CompletedProcess(args,1,b'',c.MISSING));self.assertEqual(c.diagnose(f,args,35),'missing-exact');f.assert_called_once_with(args,35)
 def test_exact_owner_source_unchanged_compile_tail(self):
  raw=c.exact_owner(ROOT);derived=c.derive_python(raw);compile(derived,'passive-source-fixture','exec')
  original='\n'.join(l[10:] for l in raw.decode().split("          python3 -I -B - >&4 <<'PY'\n",1)[1].split('\n          PY\n',1)[0].splitlines())+'\n'
  marker="    shader = work / 'probe.metal'"
  self.assertEqual(original.split(marker,1)[1],derived.split(marker,1)[1]);self.assertEqual(original.split("    v = call(xr + ['metal', '--version'], 35)",1)[0],derived.split('    def metal_version_call(args, ceiling):',1)[0])
  self.assertIn("air64-apple-ios27.3-simulator",derived);self.assertNotIn('downloadComponent',derived);self.assertNotIn('codesign',derived)
  with self.assertRaises(ValueError):c.derive_python(raw+b'\n')
if __name__=='__main__':unittest.main()
