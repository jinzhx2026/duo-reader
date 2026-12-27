import hashlib,io,json,os,subprocess as sp,sys,tarfile,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));import receipt as r
RUN='123456';COMMIT='a'*40
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
def report():
 sample=dict(scope='original-encoded-sample-metadata-only',samples=dict(count=30,timescale=600,codec='hvc1'),visual='not-evaluated',receipt='not-created');span=dict(span=30,required=28,maxGap=.1)
 cap=dict(classification='layout-only-capture-shape',authenticated=False,visualParityProven=False,sourceRangeProof=False,readingProof=False,chapterEndProof=False,offerProof=False,baselinePID=123,probePID=456,packetSHA256='b'*64,observation=dict(classification='layout-observations-only',layoutSamples=1,usableLayoutSamples=1,diagnosticIssueCount=0,taggedParagraphs=[3],scrollEvents=2,sawInteractingAndIdle=True,sourceRangeProof=False,readingProof=False,chapterEndProof=False,authenticated=False))
 v=dict(capture=cap,originals={n:dict(sample=sample,span=span) for n in r.STEMS},visual='not-evaluated',commit=COMMIT,case=r.CASE,device='12345678-1234-1234-1234-123456789ABC',strictCleanup=True,actualLayoutObservation=True,actualNativeTest=True,visualParityProven=False,sourceRangeProof=False,readingProof=False,chapterEndProof=False,offerProof=False,formalIntegration=False,version=r.VERSION,kind=r.KIND,visualReview='pending')
 return v
class Tests(unittest.TestCase):
 def files(self,folder,all=True):
  names=r.PASS if all else {'lifecycle.json':1}
  for n in names:
   p=folder/n;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(n.encode());p.chmod(0o600)
 def test_exact_sender_freeze(self):
  sender=r.sender(REPO,REF);self.assertEqual(sender.CASE,r.CASE);self.assertEqual(sender.STEMS,r.STEMS)
  with self.assertRaises(ValueError):r.sender(REPO,'0'*40)
 def test_exact_two_and_scope(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);self.files(p);f=io.BytesIO();m=r.pack(p,f,RUN,COMMIT,report=report());f.seek(0);self.assertEqual(r.check(f,RUN,COMMIT),(m,report()))
   for k in ('sourceRangeProof','readingProof','chapterEndProof','offerProof','visualParityProven'):
    bad=report();bad[k]=True
    with self.assertRaises(ValueError):r.report_ok(bad,COMMIT)
   for key in ('inferredGlyphRange','unknown'):
    bad=report();bad['capture']['observation'][key]=[0,1]
    with self.assertRaises(ValueError):r.report_ok(bad,COMMIT)
   (p/'probe/02-r1-probe.mp4').unlink()
   with self.assertRaises(ValueError):r.pack(p,io.BytesIO(),RUN,COMMIT,report=report())
 def test_fail_never_relabel(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);self.files(p,False);f=io.BytesIO();m=r.pack(p,f,RUN,COMMIT,reason='lifecycle-incomplete');f.seek(0)
   self.assertEqual(r.check(f,RUN,COMMIT),(m,None));self.assertEqual(m['result'],'fail')
   raw=f.getvalue()
   for b in (raw+b'\x00',raw[:-1024],raw.replace(b'lifecycle.json',b'../escape.json',1)):
    with self.assertRaises((ValueError,tarfile.TarError)):r.check(io.BytesIO(b),RUN,COMMIT)
   with self.assertRaises(ValueError):r.check(io.BytesIO(raw),RUN,'c'*40)
 def test_ephemeral_age(self):
  age=os.environ.get('R1_TEST_AGE');keygen=os.environ.get('R1_TEST_AGE_KEYGEN')
  if not age or not keygen:self.skipTest('synthetic ephemeral age binaries not provided')
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);key=p/'synthetic-key';sp.run([keygen,'-o',str(key)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);recipient=sp.check_output([keygen,'-y',str(key)],text=True).strip()
   evidence=p/'evidence';evidence.mkdir(mode=0o700);self.files(evidence,False);f=io.BytesIO();r.pack(evidence,f,RUN,COMMIT,reason='lifecycle-incomplete');cipher=p/'receipt.age';sp.run([age,'--encrypt','--recipient',recipient,'-o',str(cipher)],input=f.getvalue(),check=True);cipher.chmod(0o600)
   # Independently authenticate the synthetic ciphertext; never access real key.
   decoded=sp.check_output([age,'--decrypt','--identity',str(key),str(cipher)]);self.assertEqual(r.check(io.BytesIO(decoded),RUN,COMMIT)[0]['result'],'fail')
   # Exercise receive's real AEAD/size/digest gates against a synthetic
   # fixture. Substitute only downstream exact-source replay in this test.
   from unittest.mock import patch
   with patch.object(r,'replay',side_effect=lambda repo,stream,run,commit:r.check(stream,run,commit)[0]['result']):
    self.assertEqual(r.receive(p,cipher,r.sha(cipher.read_bytes()),RUN,COMMIT,age=age,identity=key),'fail')
    with self.assertRaises(ValueError):r.receive(p,cipher,'0'*64,RUN,COMMIT,age=age,identity=key)
   raw=bytearray(cipher.read_bytes());raw[-1]^=1;bad=p/'tampered.age';bad.write_bytes(raw);bad.chmod(0o600)
   self.assertNotEqual(sp.run([age,'--decrypt','--identity',str(key),str(bad)],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode,0)
   with patch.object(r,'replay',side_effect=AssertionError('unauthenticated replay forbidden')):
    with self.assertRaises(ValueError):r.receive(p,bad,r.sha(bad.read_bytes()),RUN,COMMIT,age=age,identity=key)
if __name__=='__main__':os.umask(0o077);unittest.main()
