import hashlib,sys,types,subprocess as sp,json,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import setup as s
C,M,R,B=s.inputs(Path.cwd())
class Test(unittest.TestCase):
 def test_runtime(self):
  uid=R.RT;ready={'runtimes':[dict(identifier=uid,version='27.3',buildversion='24C64',isAvailable=True)]}
  def test(seq,expected,success):
   calls=[]
   def fake(args,**kw):
    calls.append((args,kw['timeout']));p=seq.pop(0);return sp.CompletedProcess(args,p[0],p[1],b'')
   try:s.runtime_gate(R,B,fake);ok=True
   except (ValueError,RuntimeError):ok=False
   self.assertEqual((ok,calls),(success,expected));self.assertFalse(seq)
  rows=lambda x:(0,json.dumps(x).encode())
  read=(R.LIST,75);install=(R.INSTALL,540)
  test([rows(ready)],[read],True)
  test([rows({'runtimes':[]}),rows({}),rows(ready)],[read,install,read],True)
  test([rows({'runtimes':[dict(ready['runtimes'][0],isAvailable=False)]}),rows({}),rows(ready)],[read,install,read],True)
  test([rows({'runtimes':ready['runtimes']*2})],[read],False)
  test([rows({'runtimes':[dict(ready['runtimes'][0],buildversion='other')]})],[read],False)
  test([rows({'runtimes':[dict(ready['runtimes'][0],isAvailable=1)]})],[read],False)
  test([(0,b'{"runtimes":[],"runtimes":[]}')],[read],False)
  test([rows({'runtimes':[]}),rows({}),rows({'runtimes':[]})],[read,install,read],False)
  test([(1,b'{}')],[read],False)
 def test_metal(self):
  from unittest.mock import patch
  ready=(0,b'Apple metal version 1.0 synthetic\n',b'')
  missing=(1,b'',('error: error: '+M.MISSING+'\n').encode())
  good=(0,b'',b'');bad=(1,b'',b'unknown')
  def test(seq,expected,success):
   calls=[];c=types.SimpleNamespace(xcode=lambda:calls.append('xcode'),generator_fetch=lambda:calls.append('fetch'),generator_install=lambda:calls.append('installgen'))
   def fake(args,**kw):
    calls.append((args,kw['timeout']));p=seq.pop(0);return sp.CompletedProcess(args,*p)
   p=types.SimpleNamespace(write_text=lambda t:None,stat=lambda:types.SimpleNamespace(st_size=1))
   with patch.object(s,'Path',lambda *a:p):
    try:s.toolchain(c,M,B,fake);ok=True
    except RuntimeError:ok=False
   self.assertEqual((ok,calls),(success,expected));self.assertFalse(seq)
  probe=(M.PROBE,45);install=(M.INSTALL,540)
  link=[(['xcrun','--sdk','iphonesimulator','metal','-c','-target','air64-apple-ios27.3-simulator','../probe.metal','-o','../probe.air'],60),(['xcrun','--sdk','iphonesimulator','metallib','../probe.air','-o','../probe.metallib'],60),'fetch','installgen']
  test([ready,good,good],['xcode',probe]+link,True)
  test([missing,good,ready,good,good],['xcode',probe,install,probe]+link,True)
  test([bad],['xcode',probe],False)
  test([missing,bad],['xcode',probe,install],False)
  test([missing,good,missing],['xcode',probe,install,probe],False)
  test([(1,b'extra',missing[2])],['xcode',probe],False)
  test([ready,bad],['xcode',probe,link[0]],False)
if __name__=='__main__':unittest.main()
