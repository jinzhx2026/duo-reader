"""Offline exact source extraction and owned direct-child control only."""
import os,sys,tempfile,time,unittest
from pathlib import Path
import run as r
ROOT=Path.cwd().resolve()
class Tests(unittest.TestCase):
 def test_original_caps_and_whole(self):
  self.assertEqual(r.budget(0),1990);self.assertLess(r.budget(0),r.WHOLE)
  self.assertEqual([dict(r.PLAN)[n] for n in ('fixture-bytes','zip-init','zip-fetch','zip-checkout','zip-compile','host-compile','host-run')],[60,30,120,30,300,300,120])
  self.assertEqual(r.STOP,5);self.assertEqual(r.TERMINAL,120)
  r.admit(100,0,210)
  with self.assertRaises(ValueError):r.admit(100,0,210.001)
  for i in range(len(r.PLAN)):
   now=100+r.WHOLE-r.budget(i);r.admit(100,i,now)
   with self.assertRaises(ValueError):r.admit(100,i,now+.01)
 def test_runtime_pinned_local_only(self):
  import ast
  raw=Path(r.__file__).read_text()
  node=next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='execute')
  names=[x.func.id for x in ast.walk(node) if isinstance(x,ast.Call) and isinstance(x.func,ast.Name)]
  self.assertFalse({'git','module','exact'} & set(names))
  self.assertEqual(names.count('local_module'),4);self.assertEqual(names.count('local_exact'),1)
  self.assertIn("index=4;admit(start,index)",raw);self.assertNotIn("E06_E01_RETAINED_APPLE_HOST_ONLY_OK",raw);self.assertIn("outer-final-status",raw)
  self.assertEqual(r.sha(r.local_exact(ROOT,r.OWNER,r.OWNER_SHA)),r.OWNER_SHA)
  with self.assertRaises(ValueError):r.local_exact(ROOT,r.OWNER,'0'*64)
 def test_source_retained_exact(self):
  # Disposable synthetic test workspace, real retained preparation; no native.
  outer=Path(tempfile.mkdtemp(prefix='e06-retained-source-test-')).resolve();work=outer/'work';work.mkdir(mode=0o700);tmp=outer/'tmp';tmp.mkdir(mode=0o700)
  owner=r.module(ROOT,r.OWNER,r.OWNER_SHA);env=dict(os.environ,TMPDIR=str(tmp))
  out,_=r.bounded([sys.executable,'-I','-B',ROOT/r.DIR/'run.py','prepare','--ref',r.git(ROOT,'rev-parse','HEAD').decode().strip(),'--work',work],180,owner.stop_direct,cwd=ROOT,env=env)
  self.assertEqual(out,b'E06 RETAINED EXACT SOURCE OK\n')
  old=r.module(ROOT,r.OLD,r.OLD_SHA)
  self.assertEqual({p.name:r.sha(p.read_bytes()) for p in (work/'extract').iterdir()},old.EXPECTED)
  self.assertEqual(r.sha((work/'fixture-expected.json').read_bytes()),'ccd20f599c33056746c67dbda69a265db0ee0eb7838b01e0f0cbb5bff99741ed')
  self.assertTrue(any(tmp.iterdir()))
 def test_direct_synthetic_success_timeout(self):
  owner=r.module(ROOT,r.OWNER,r.OWNER_SHA);out,err=r.bounded([sys.executable,'-c','print("synthetic")'],3,owner.stop_direct)
  self.assertEqual(out,b'synthetic\n');self.assertEqual(err,b'')
  t=time.monotonic()
  with self.assertRaises((ValueError, __import__('subprocess').TimeoutExpired)):r.bounded([sys.executable,'-c','import time;time.sleep(30)'],.15,owner.stop_direct)
  self.assertLess(time.monotonic()-t,6)
if __name__=='__main__':unittest.main()
