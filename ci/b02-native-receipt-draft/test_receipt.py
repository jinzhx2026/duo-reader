"""Synthetic B02 gate/transport negatives; never actual native evidence."""
import copy,io,json,os,subprocess as sp,sys,tarfile,tempfile,unittest,zipfile
from pathlib import Path
from PIL import Image
import observation as o,receipt as r
SOURCE_REPO=Path(sys.argv.pop(1)).resolve();SOURCE_REF=sys.argv.pop(1);HERE=Path(__file__).resolve().parent;REPO=SOURCE_REPO;REF=SOURCE_REF
def encoded(x):return o.canonical(x)
def screenshot(art):
 i=Image.new('RGB',(1206,2622),(2,6,15));a=Image.open(io.BytesIO(art)).convert('RGB').resize((1206,1407),Image.Resampling.LANCZOS);i.paste(a,(0,480));b=io.BytesIO();i.save(b,format='PNG');return b.getvalue()
def ledger(tags,t0=10,pid=123):
 return '\n'.join(f'{pid}\t{t0+i*.1:.2f}\t{100+t0+i*.1:.2f}\t{tag}' for i,tag in enumerate(tags)).encode()
UID='12345678-9abc-4def-8012-3456789abcde'
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  global REPO,REF
  # Independent disposable exact package commit if root hasn't frozen the
  # receipt yet. Nothing is written to supplied authoritative checkout.
  if not r.git(REPO,'ls-tree',REF,'--',r.FOLDER):
   cls.tmp=tempfile.TemporaryDirectory();REPO=Path(cls.tmp.name).resolve()/'repo'
   sp.run(['git','clone','--shared','--no-checkout',str(SOURCE_REPO),str(REPO)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL,umask=0o022)
   def g(*a,data=None):return sp.check_output(['git','-C',str(REPO),*a],input=data,stderr=sp.DEVNULL,umask=0o022)
   g('config','user.name','Offline B02 receipt');g('config','user.email','offline@example.invalid');g('read-tree',SOURCE_REF)
   for n in ('README.md','observation.py','receipt.py','pack_worker.py','run.py','test_receipt.py'):
    oid=g('hash-object','-w','--stdin',data=(HERE/n).read_bytes()).decode().strip()
    g('update-index','--add','--cacheinfo','100644,'+oid+','+r.FOLDER+'/'+n)
   REF=g('commit-tree',g('write-tree').decode().strip(),'-p',SOURCE_REF,'-m','offline B02 receipt package only').decode().strip()
   g('checkout','-f','--detach',REF)
  cls.cwd=Path.cwd();os.chdir(REPO)
  cls.e=o.exact_module(REPO,r.git,REF);cls.rest=r.git(REPO,'show',REF+':'+o.REST);cls.book=r.git(REPO,'show',REF+':'+o.BOOK)
  cls.before=ledger(['threshold-shown','canopy-decoder-failed','canopy-complete'])
  cls.after=cls.before+b'\n'+ledger(['threshold-tap','threshold-ready','controls-enabled'],t0=15)
  cls.png=screenshot(cls.rest);cls.visual=cls.e.poster(cls.png,cls.rest,cls.book)
 @classmethod
 def tearDownClass(cls):
  os.chdir(cls.cwd)
  if hasattr(cls,'tmp'):cls.tmp.cleanup()
 def fixture(self):
  files={'launch.json':encoded({'epoch':110}),'gate.json':encoded({'epoch':111,'width':402,'height':874}),
   'audit-before.tsv':self.before,'audit-gate.tsv':self.before,'audit-final.tsv':self.after,'canopy-rest.png':self.png,
   'tap.json':encoded({'epoch':114.5}),'end.json':encoded({'epoch':116}),
   'gate.ack.json':encoded({'requestEpoch':111,'captureEnd':113,'snapshotSHA256':o.sha(self.png),'auditSHA256':o.sha(self.before)})}
  accepted={**self.e.gate(self.before,110,111,112,113),**self.visual,'udid':UID,
   'appContainer':UID[:-1]+'f','runnerContainer':UID[:-1]+'0','bundleContainer':UID[:-1]+'1','resourceSHA256':o.BAD_SHA,
   'captureStart':112.,'captureEnd':113.,'ackStart':113.5,'ackEnd':114.}
  finished=self.e.final(self.before,self.after,110,114,114.5,116)
  return files,accepted,finished
 def evaluate(self,files,a,b):
  return o.evaluate(REPO,r.git,REF,files.__getitem__,a,b,UID.upper())
 def test_synthetic_gate_and_wrong_png_ack_pid(self):
  f,a,b=self.fixture();result=self.evaluate(f,a,b);self.assertEqual(result['pid'],123);self.assertEqual(result['poster']['snapshotSHA256'],o.sha(self.png))
  self.assertLess(result['failureEpoch'],result['tapEpoch'])
  for n,x in [('canopy-rest.png',screenshot(self.book)),('gate.ack.json',encoded({'requestEpoch':111,'captureEnd':113,'snapshotSHA256':'a'*64,'auditSHA256':o.sha(self.before)})),('audit-gate.tsv',self.before.replace(b'canopy-decoder-failed',b'canopy-timer')),('audit-final.tsv',self.after.replace(b'123\t15.00',b'124\t15.00')),('tap.json',encoded({'epoch':110})),('gate.json',encoded({'epoch':111,'width':874,'height':402}))]:
   with self.subTest(name=n),self.assertRaises(ValueError):self.evaluate(dict(f,**{n:x}),a,b)
  for k,v in [('pid',999),('snapshotSHA256','b'*64),('ackEnd',170),('runnerContainer',a['appContainer']),('resourceSHA256','c'*64)]:
   with self.subTest(k=k),self.assertRaises(ValueError):self.evaluate(f,dict(a,**{k:v}),b)
  with self.assertRaises(ValueError):self.evaluate(f,a,dict(b,pid=999))
 def test_failure_transport_never_positive(self):
  t=r.transport(REPO,REF)
  with tempfile.TemporaryDirectory() as d:
   p=Path(d).resolve();(p/'build.log').write_bytes(b'synthetic diagnostic only');(p/'build.log').chmod(0o600)
   (p/'unrelated-private-file').write_bytes(b'do not pack')
   out=io.BytesIO();m=t.pack(p,out,'123',REF,reason='lifecycle-incomplete')
   self.assertEqual(m['result'],'fail');self.assertEqual(set(m['files']),{'build.log'})
   raw=out.getvalue();self.assertNotIn(b'do not pack',raw)
   self.assertEqual(t.check(io.BytesIO(raw),'123',REF)[0],m)
   self.assertEqual(r.replay(REPO,io.BytesIO(raw),'123',REF)['semanticReplay'],'not-claimed')
   for data in (raw+b'\0',raw[:-1]):
    with self.assertRaises(ValueError):t.check(io.BytesIO(data),'123',REF)
   with self.assertRaises(ValueError):t.check(io.BytesIO(raw),'124',REF)
   with self.assertRaises(ValueError):t.check(io.BytesIO(raw),'123','0'*40)
   # Failure must not become a native report through hash relabel or a
   # subset of required members. Rebuild an otherwise canonical forged tar.
   forged=dict(m,result='native-pass',visualReview='pending',reason=None,missing=[])
   bad=io.BytesIO()
   with tarfile.open(fileobj=bad,mode='w|') as z:
    t.add(z,'build.log',b'synthetic diagnostic only');t.add(z,'manifest.json',encoded(forged))
   with self.assertRaises(ValueError):t.check(io.BytesIO(bad.getvalue()),'123',REF)
 def test_unsafe_archive_and_zip_before_age(self):
  t=r.transport(REPO,REF)
  for name,link in (('../escape',False),('build.log',True),('raw-user-container.zip',False)):
   out=io.BytesIO()
   with tarfile.open(fileobj=out,mode='w|') as z:
    entry=tarfile.TarInfo(name);entry.mode=0o600
    if link:entry.type=tarfile.SYMTYPE;entry.linkname='/tmp/escape';z.addfile(entry)
    else:entry.size=1;z.addfile(entry,io.BytesIO(b'x'))
   with self.assertRaises(ValueError):t.check(io.BytesIO(out.getvalue()),'123',REF)
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);sentinel=root/'STARTED';fake=root/'age';fake.write_text("#!/bin/sh\ntouch '"+str(sentinel)+"'\nexit 2\n");fake.chmod(0o700)
   cipher=b'age-encryption.org/v1\n-> X25519'+b'synthetic-not-authenticated'
   archive=root/'artifact.zip'
   with zipfile.ZipFile(archive,'w') as z:z.writestr('object.age',cipher)
   with self.assertRaises(ValueError):r.verify_zip(REPO,archive,o.sha(archive.read_bytes()),'a'*64,'123',REF,root/'never-key',fake)
   self.assertFalse(sentinel.exists())
   with zipfile.ZipFile(archive,'a') as z:z.writestr('extra',b'x')
   with self.assertRaises(ValueError):r.verify_zip(REPO,archive,o.sha(archive.read_bytes()),o.sha(cipher),'123',REF,root/'never-key',fake)
   self.assertFalse(sentinel.exists())
 def test_transport_source_and_allowlist(self):
  t=r.transport(REPO,REF)
  self.assertEqual(t.PASS,r.PASS);self.assertEqual(t.MAX_TOTAL,500<<20);self.assertEqual(t.MAX_CIPHER,512<<20)
  self.assertEqual(t.VERSION,r.VERSION);self.assertEqual(t.CASE,r.CASE)
  self.assertTrue(set(o.LIMITS)<=set(t.PASS))
  self.assertIn('01-b02-canopy.mp4',t.PASS)
  self.assertNotIn('source-tree',t.PASS)
if __name__=='__main__':unittest.main()
