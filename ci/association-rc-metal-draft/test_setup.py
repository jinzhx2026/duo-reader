import sys,unittest,types,subprocess as sp
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import setup as s
class Test(unittest.TestCase):
 def test_exact_alias_and_sdk(self):
  for selected in s.ALIASES:
   calls=[]
   def resolve(p):return s.RC+s.SDK if p.endswith(s.SDK) else s.RC
   def run(args,**kw):
    calls.append((args,kw['timeout']));return sp.CompletedProcess(args,0,(selected+s.SDK+'\n').encode(),b'')
   b=types.SimpleNamespace(bounded_run=run,decode=lambda x:x.decode())
   m=types.SimpleNamespace(inputs=lambda repo:(None,None,None,b),toolchain=lambda *args:calls.append('toolchain'),runtime_gate=lambda *args:calls.append('runtime'))
   s.setup(m,'toolchain',Path.cwd(),selected,resolve);s.setup(m,'runtime',Path.cwd(),selected,resolve)
   self.assertEqual(calls,[(['xcrun','--sdk','iphonesimulator','--show-sdk-path'],30),'toolchain','runtime'])
 def test_unknown_or_contradictory(self):
  for selected in (None,'/tmp/Xcode.app',s.RC):
   with self.assertRaises(RuntimeError):s.selection(selected,lambda p:s.RC)
  with self.assertRaises(RuntimeError):s.selection(s.ALIASES[0],lambda p:'/wrong/Developer')
  for raw in (b'/wrong/SDK\n',(s.RC+s.SDK+'\n').encode()):
   calls=[]
   b=types.SimpleNamespace(bounded_run=lambda *a,**kw:sp.CompletedProcess(a,0,raw,b''),decode=lambda x:x.decode())
   m=types.SimpleNamespace(inputs=lambda repo:(None,None,None,b),toolchain=lambda *args:calls.append('toolchain'))
   with self.assertRaises(RuntimeError):s.setup(m,'toolchain',Path.cwd(),s.ALIASES[0],lambda p:'/wrong/SDK' if p.endswith(s.SDK) else s.RC)
   self.assertFalse(calls)
if __name__=='__main__':unittest.main()
