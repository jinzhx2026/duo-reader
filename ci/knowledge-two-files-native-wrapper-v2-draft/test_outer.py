import os,sys,tempfile,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import outer as o
ROOT=Path.cwd().resolve();RUN='123456';COMMIT='a'*40;U='12345678-1234-1234-1234-123456789ABC'
class Clock:
    def __init__(self):self.t=1000.
    def __call__(self):return self.t
class Outer(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.top=Path(t.name).resolve();self.top.chmod(0o700);self.folder=self.top/'boundary';self.transfer=self.top/'transfer';self.transfer.mkdir(mode=0o700);self.clock=Clock();self.cancel=o.Cancel()
        o.init(ROOT,self.folder,900.,RUN,COMMIT,self.cancel,clock=self.clock)
    def fake_pipeline(self,left,right,*args,**kw):
        p=Path(right[-1]);p.write_bytes(b'age-encryption.org/v1\n-> X25519 synthetic-only');p.chmod(0o600)
    def seal(self,pipe=None):return o.seal(self.folder,self.transfer,RUN,COMMIT,U,['synthetic'],Path('/not-real-age'),self.cancel,clock=self.clock,pipe=pipe or self.fake_pipeline)
    def test_success_guard_final_and_tamper(self):
        digest=self.seal();self.assertEqual(o.guard(self.folder,self.transfer,RUN,COMMIT,self.cancel,clock=self.clock),digest)
        out=self.top/'output';o.guard(self.folder,self.transfer,RUN,COMMIT,self.cancel,clock=self.clock,output=out);self.assertEqual(out.read_text(),'allowed=true\n')
        self.assertEqual(o.finalize(self.folder,self.transfer,RUN,COMMIT,'success','1','b'*64,self.cancel,clock=self.clock),digest)
        with self.assertRaises(RuntimeError):o.finalize(self.folder,self.transfer,RUN,COMMIT,'skipped','','',self.cancel,clock=self.clock)
        p=self.transfer/'object.age';p.write_bytes(p.read_bytes()+b'x')
        with self.assertRaisesRegex(RuntimeError,'ciphertext changed'):o.guard(self.folder,self.transfer,RUN,COMMIT,self.cancel,clock=self.clock)
    def test_old_transfer_and_boundary_identity_rejected(self):
        self.seal();state=self.folder/'transfer.json';original=state.read_bytes();s=o.read(state);s['receiptVersion']='K2-STRUCTURAL-1';s['stateSchema']='K2-STATE-2';state.write_bytes(o.canonical(s))
        with self.assertRaises(RuntimeError):o.guard(self.folder,self.transfer,RUN,COMMIT,self.cancel,clock=self.clock)
        state.write_bytes(original);b=self.folder/'boundary.json';obj=o.read(b);obj['version']='K2-OUTER-1';b.write_bytes(o.canonical(obj))
        with self.assertRaisesRegex(RuntimeError,'boundary drift'):o.guard(self.folder,self.transfer,RUN,COMMIT,self.cancel,clock=self.clock)
    def test_late_fsync_and_rename_no_publication(self):
        orig=o.exclusive
        def late(p,raw):
            orig(p,raw)
            if p.name=='transfer.json':self.clock.t+=o.SEAL+1
        with patch.object(o,'exclusive',side_effect=late):
            with self.assertRaisesRegex(RuntimeError,'outside seal'):self.seal()
        self.assertFalse((self.transfer/'object.age').exists());self.assertFalse((self.folder/'transfer.json').exists())
        self.clock.t=1000.;rename=o.os.rename
        def late_rename(a,b):rename(a,b);self.clock.t+=o.SEAL+1
        with patch.object(o.os,'rename',side_effect=late_rename):
            with self.assertRaisesRegex(RuntimeError,'outside seal'):self.seal()
        self.assertFalse((self.transfer/'object.age').exists())
    def test_pipeline_failure_and_known_cancel(self):
        def failure(*a,**k):self.fake_pipeline(*a,**k);raise RuntimeError('synthetic failed child')
        with self.assertRaisesRegex(RuntimeError,'failed child'):self.seal(failure)
        self.assertEqual(list(self.transfer.iterdir()),[])
        def cancel(*a,**k):self.fake_pipeline(*a,**k);self.cancel.request()
        with self.assertRaisesRegex(RuntimeError,'known cancellation'):self.seal(cancel)
        self.assertFalse((self.transfer/'object.age').exists());self.assertTrue((self.folder/'cancelled.json').exists())
    def test_decode_late_guard_and_final_late(self):
        self.clock.t=900.+o.JOB-o.DECODE-o.SEAL-o.STOP-o.UPLOAD-o.MARGIN+1
        with self.assertRaisesRegex(RuntimeError,'reserve unavailable'):o.before_decode(self.folder,RUN,COMMIT,self.cancel,clock=self.clock)
        self.clock.t=1000.;self.seal();self.clock.t=900.+o.JOB-o.UPLOAD-o.MARGIN+1
        with self.assertRaisesRegex(RuntimeError,'transfer allowance'):o.guard(self.folder,self.transfer,RUN,COMMIT,self.cancel,clock=self.clock)
        self.clock.t=900.+o.JOB+1
        with self.assertRaises(RuntimeError):o.finalize(self.folder,self.transfer,RUN,COMMIT,'success','1','b'*64,self.cancel,clock=self.clock)
        self.assertTrue((self.transfer/'object.age').exists()) # may be immutable remote already
    def test_actual_local_age_synthetic_pipe(self):
        age=ROOT.parent/'tools-local/age/age'
        if not age.is_file():self.skipTest('authorized local age unavailable')
        # Test actual owned pipeline only, never native K2 receipt/data/key.
        self.assertEqual(__import__('subprocess').check_output([str(age),'--version'],text=True).strip(),'v1.3.1')
        left=[sys.executable,'-I','-B','-c','import sys;sys.stdout.buffer.write(b"synthetic K2 pipe only")']
        d=o.seal(self.folder,self.transfer,RUN,COMMIT,U,left,age,self.cancel,clock=self.clock)
        self.assertEqual(o.guard(self.folder,self.transfer,RUN,COMMIT,self.cancel,clock=self.clock),d)
if __name__=='__main__':unittest.main()
