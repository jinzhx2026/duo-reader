"""Synthetic transport/actual-source pins only; no model/native/real receipt."""
import copy,io,json,os,subprocess as sp,sys,tarfile,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import receipt as r,setup as s
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
RUN='52000000001';U='12345678-9ABC-4DEF-8012-3456789ABCDE'
def report():
 return dict(version=r.VERSION,kind=r.KIND,case=r.CASE,commit=REF,device=U,build={n:dict(required=i,sha256='a'*64) for n,i in (('DuoReader',73),('BookShare',2),('DuoReaderUITests',17))},ui=dict(fixedPage=2,continuousToolCycleUnchanged=True,flowAnchorStored=False,lastCheckpoint=30,firstUI=10,lastUI=40),span=dict(span=45,required=42,maxGap=3),strictCleanup=True,visual='not-evaluated',visualReview='pending',formalIntegration=False)
def file(root,n,b):
 p=root/n;p.write_bytes(b);p.chmod(0o600)
class Tests(unittest.TestCase):
 def test_exact_source_and_setup_replay(self):
  r.sender(REPO,REF);c,rt,m=s.modules(REPO,REF)
  def rows(install):
   ls=[];now=1
   def add(label,argv,stdout='',stderr='',code=0):
    nonlocal now
    ls.append(dict(label=label,argv=argv,started=now,finished=now+.1,code=code,stdout=stdout,stderr=stderr));now+=1
   for (n,args,t),out in zip(s.BASE,['arm64','Xcode 27.3\nBuild version 27C47','27.3']):add(n,args,out)
   ready=json.dumps({'runtimes':[{'identifier':rt.RT,'version':'27.3','buildversion':'24C64','isAvailable':True}]})
   add('runtimes',rt.LIST,'{"runtimes":[]}' if install else ready)
   if install:add('runtime-install',rt.INSTALL);add('runtimes-post-install',rt.LIST,ready)
   version='Apple metal version 31001.1\n';add('metal-probe',m.PROBE,'' if install else version,('error: error: '+m.MISSING+'\n') if install else '',1 if install else 0)
   if install:add('metal-install',m.INSTALL);add('metal-post-install',m.PROBE,version)
   add('xcodegen-distribution',['/usr/bin/python3',*s.GEN_ARGS]);add('xcodegen-version',s.GENVER,'Version: 2.46.0')
   return dict(version=s.VERSION,commit=REF,completed=True,generatorZipSHA256=s.GEN_ZIP,commands=ls)
  for install in (False,True):self.assertTrue(s.verify(REPO,REF,rows(install)))
  for bad in ('metal','runtime','generator','guess','time'):
   v=rows(True)
   if bad=='metal':v['commands'][6]['stderr']='generic missing'
   elif bad=='runtime':v['commands'][5]['stdout']=v['commands'][5]['stdout'].replace('24C64','24C65')
   elif bad=='generator':v['generatorZipSHA256']='b'*64
   elif bad=='guess':v['commands'].insert(8,copy.deepcopy(v['commands'][7]))
   else:v['commands'][0]['finished']=300
   with self.subTest(bad=bad),self.assertRaises((ValueError,RuntimeError)):s.verify(REPO,REF,v)
 def test_bounded_exact_archive_and_fail_only(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d).resolve()
   for n in r.PASS:file(root,n,b'synthetic fixture')
   b=io.BytesIO();m=r.pack(root,b,RUN,REF,report=report());self.assertEqual(m['result'],'native-pass');b.seek(0);self.assertEqual(r.check(b,RUN,REF)[1],report())
   for data in (b.getvalue()+b'evil',b.getvalue()[:-1]):
    with self.assertRaises(ValueError):r.check(io.BytesIO(data),RUN,REF)
   with self.assertRaises(ValueError):r.check(io.BytesIO(b.getvalue()),str(int(RUN)+1),REF)
   file(root,'state-prefs.plist',b'must never enter archive');r.failure(root,'lifecycle-incomplete',ValueError())
   with self.assertRaises(ValueError):r.pack(root,io.BytesIO(),RUN,REF,report=report())
   out=io.BytesIO();e=r.pack(root,out,RUN,REF,reason='lifecycle-incomplete');self.assertNotIn('state-prefs.plist',e['files']);self.assertEqual(e['result'],'fail');out.seek(0);self.assertEqual(r.replay(REPO,out,RUN,REF)['semanticReplay'],'not-claimed')
   (root/'failure.json').unlink();(root/'phone.json').unlink();(root/'phone.json').symlink_to(root/'toolchain.json')
   with self.assertRaises(ValueError):r.pack(root,io.BytesIO(),RUN,REF,report=report())
   before=r.MAX_TOTAL;r.MAX_TOTAL=128
   try:
    with self.assertRaises(ValueError):r.pack(root,io.BytesIO(),RUN,REF,report=report())
    z=io.BytesIO();q=r.pack(root,z,RUN,REF,reason='lifecycle-incomplete');self.assertLessEqual(sum(x['bytes'] for x in q['files'].values()),128)
   finally:r.MAX_TOTAL=before
 def test_optional_ephemeral_age_roundtrip(self):
  age=os.environ.get('A03_TEST_AGE');keygen=os.environ.get('A03_TEST_AGE_KEYGEN')
  if not age or not keygen:self.skipTest('ephemeral age binaries unavailable')
  with tempfile.TemporaryDirectory() as d:
   p=Path(d).resolve();key=p/'new-test-key.txt';sp.run([keygen,'-o',str(key)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=30)
   recipient=sp.check_output([keygen,'-y',str(key)],text=True,timeout=30).strip();file(p,'toolchain.json',b'synthetic setup')
   packet=io.BytesIO();r.pack(p,packet,RUN,REF,reason='lifecycle-incomplete')
   encrypted=sp.check_output([age,'--encrypt','--recipient',recipient],input=packet.getvalue(),timeout=30)
   decrypted=sp.check_output([age,'--decrypt','-i',str(key)],input=encrypted,timeout=30)
   self.assertEqual(decrypted,packet.getvalue());self.assertEqual(r.check(io.BytesIO(decrypted),RUN,REF)[0]['result'],'fail')
if __name__=='__main__':unittest.main()
