from dataclasses import replace
import json,os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from passive_ack import Receipt,publish

N='12345678-1234-4ABC-8DEF-123456789ABC'
class Test(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name)
        self.fd=os.open(self.p,os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        self.addCleanup(os.close,self.fd)
        self.request=self.p/'cancel-1.json';self.ack=self.p/'cancel-1.json.ack'
        self.request.write_text(json.dumps(dict(stage='cancel-1',nonce=N,epoch=1700000000)))
        self.r=Receipt('session-A','session-A',1,'cancelled',1,2,3,True,('catalog','archive','prefs','incoming'),('catalog','archive','prefs','incoming'))
    def call(self,r=None,now=lambda:4,**kw):
        return publish(self.fd,'cancel-1',N,r or self.r,9,now=now,**kw)
    def test_atomic_exact_and_refuse_existing(self):
        self.assertEqual(self.call(),'published-exact-ack')
        self.assertEqual(self.ack.read_bytes(),N.encode())
        self.assertEqual(self.ack.stat().st_nlink,1)
        before=self.ack.stat()
        with self.assertRaises(FileExistsError):self.call()
        self.assertEqual(before.st_ino,self.ack.stat().st_ino)
        self.assertFalse(list(self.p.glob('.ack-*')))
    def test_validation_fails_closed(self):
        for r in (replace(self.r,event='picked'),replace(self.r,step=0),
                  replace(self.r,expected_session='session-B'),replace(self.r,approved_stores=False),
                  replace(self.r,snapshot=10),replace(self.r,after=('different',))):
            with self.assertRaises(ValueError):self.call(r)
        self.assertFalse(self.ack.exists())
        with self.assertRaises(ValueError):self.call(now=lambda:9)
        with self.assertRaises(ValueError):self.call(cancelled=lambda:True)
        self.assertFalse(self.ack.exists())
    def test_cancellation_or_changed_request_before_rename(self):
        n=iter([False,True])
        with self.assertRaises(ValueError):self.call(cancelled=lambda:next(n))
        self.assertFalse(self.ack.exists())
        self.assertFalse(list(self.p.glob('.ack-*')))
        self.request.rename(self.p/'original')
        self.request.symlink_to(self.p/'original')
        with self.assertRaises(OSError):self.call()
        self.assertFalse(self.ack.exists())
if __name__=='__main__':unittest.main()
