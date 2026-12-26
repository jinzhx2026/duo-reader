"""Synthetic transport/contract tests only. No native, age, or accepted result."""
import io,os,sys,tarfile,tempfile,unittest
from pathlib import Path
import receipt as r
REPO=Path(sys.argv.pop(1)).resolve();COMMIT='a'*40;RUN='123'
class T(unittest.TestCase):
 def test_pinned_actual_lifecycle(self):
  m=r.modules(REPO);self.assertEqual(m['lifecycle'].CASE,r.CASE);self.assertEqual(m['state'].STAGES,r.STAGES)
  with tempfile.TemporaryDirectory() as d:
   out=Path(d).resolve()/'build';manifest=m['prepare_runner'].prepare(REPO,out)
   self.assertEqual(len(manifest['sourceSHA256']),134);self.assertEqual(manifest['checkpointTestPostSHA256'],'d31ba67e29ca3b1620e120714a2204e2547fc9dafcdae5ab69c25130a6d92db8')
 def test_failure_roundtrip_and_flat_lossless(self):
  with tempfile.TemporaryDirectory() as d,tempfile.TemporaryDirectory() as e:
   out=Path(d).resolve();dest=Path(e).resolve();(out/'f04-state').mkdir(mode=0o700)
   raw=b'\0private raw test bytes\xff'
   p=out/'f04-state/baseline.json';p.write_bytes(raw);p.chmod(0o600)
   stream=io.BytesIO();m=r.pack(out,stream,RUN,COMMIT,reason='lifecycle-incomplete');stream.seek(0)
   self.assertEqual(r.check(stream,RUN,COMMIT,output=dest),(m,None));self.assertEqual((dest/'f04-state/baseline.json').read_bytes(),raw)
   stream.seek(0);self.assertEqual(r.replay(REPO,stream,RUN,COMMIT)['semanticReplay'],'not-claimed')
   stream.seek(0)
   with self.assertRaises(ValueError):r.check(stream,RUN,'b'*40)
 def test_partial_or_failure_not_positive(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d).resolve();p=out/'failure.json';p.write_bytes(b'failure');p.chmod(0o600)
   report=dict(version=r.VERSION,kind=r.KIND,case=r.CASE,commit=COMMIT,scope='structural-native-negative-only',visualReview='pending',checkpoints=7,sourceSHA256='0'*64,udid='synthetic',name='synthetic',original={},sampleCheck={})
   with self.assertRaises(ValueError):r.pack(out,io.BytesIO(),RUN,COMMIT,report=report)
   p.unlink()
   with self.assertRaises(ValueError):r.pack(out,io.BytesIO(),RUN,COMMIT,report=report)
 def test_traversal_duplicate_and_oversize(self):
  for mode in ('traversal','duplicate','oversize'):
   stream=io.BytesIO()
   with tarfile.open(fileobj=stream,mode='w') as t:
    if mode=='traversal':r.add(t,'../escape',b'x')
    elif mode=='duplicate':
     r.add(t,'phone.json',b'x');r.add(t,'phone.json',b'x')
    else:r.add(t,'phone.json',b'x'*4097)
   stream.seek(0)
   with self.assertRaises(ValueError):r.check(stream,RUN,COMMIT)
 def test_failure_reason_matches_actual_optional_detail(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d).resolve();p=out/'cleanup.json';p.write_bytes(b'{}');p.chmod(0o600);r.failure(out,'lifecycle-incomplete',ValueError('synthetic'))
   stream=io.BytesIO();valid=r.pack(out,stream,RUN,COMMIT,reason='lifecycle-incomplete');self.assertIn('failure.json',valid['files']);stream.seek(0);self.assertEqual(r.check(stream,RUN,COMMIT),(valid,None))
   wrong=r.pack(out,io.BytesIO(),RUN,COMMIT,reason='structural-gate-failed');self.assertNotIn('failure.json',wrong['files'])
 def test_failure_symlink_omitted_not_followed(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d).resolve();p=out/'cleanup.json';p.write_bytes(b'{}');p.chmod(0o600);(out/'phone.json').symlink_to(p)
   stream=io.BytesIO();m=r.pack(out,stream,RUN,COMMIT,reason='lifecycle-incomplete');self.assertEqual(set(m['files']),{'cleanup.json'})
if __name__=='__main__':unittest.main()
