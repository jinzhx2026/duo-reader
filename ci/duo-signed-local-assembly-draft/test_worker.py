from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
from unittest import TestCase,main
from unittest.mock import patch
from worker import pinned_archive, signed_only, work, module, BLOCK, RESULT, SCOPE_SHA, OUT_SHA

class Tests(TestCase):
 def test_pinned_support(self):
    self.assertEqual(sha256(Path('scope.py.txt').read_bytes()).hexdigest(),SCOPE_SHA)
    self.assertEqual(sha256(Path('outward.py.txt').read_bytes()).hexdigest(),OUT_SHA)
    with self.assertRaises(ValueError): module(b'raise AssertionError',SCOPE_SHA)
 def test_bounded_archive(self):
    with TemporaryDirectory() as d:
        d=Path(d); p=d/'public'; p.write_bytes(b'synthetic')
        digest=sha256(p.read_bytes()).hexdigest()
        pinned_archive(p,d/'good',expected=digest,cap=9)
        self.assertEqual((d/'good').read_bytes(),b'synthetic')
        for cap,sha in ((8,digest),(9,'wrong')):
            with self.assertRaises(ValueError): pinned_archive(p,d/str(cap),expected=sha,cap=cap)
        alias=d/'alias'; alias.symlink_to(p)
        with self.assertRaises(OSError): pinned_archive(alias,d/'bad',expected=digest)
        self.assertEqual(p.read_bytes(),b'synthetic')
 def test_scope_and_nonmac_no_io(self):
    r=dict(scope=RESULT,deviceCreated=False,appInstalled=False,nativeTest=False)
    self.assertTrue(signed_only(r));self.assertFalse(signed_only(dict(r,deviceCreated=0)))
    with patch('worker.platform.system',return_value='Linux'):
        self.assertEqual(work(None,None,None,b'',b'',b'',0),BLOCK)
if __name__=='__main__': main()
