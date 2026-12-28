import hashlib,os,time,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from launcher import launch,BLOCK

class Tests(unittest.TestCase):
    def test_real_local_subprocess_matrix(self):
        with TemporaryDirectory() as d, patch.dict(os.environ,{"GITHUB_ENV":"dummy","GITHUB_OUTPUT":"dummy","GITHUB_TOKEN":"dummy"}):
            p=Path(d).resolve()
            status="DUO_P0_SIGNED_LOCAL_ONLY signed-build-complete 2m"
            for body,good in [
                ("import os; assert not any(k.startswith('GITHUB_') for k in os.environ); print("+repr(status)+")",True),
                ("print("+repr(status)+"); raise SystemExit(1)",False),
                ("print("+repr(status)+"); print('unexpected')",False),
                ("import sys; sys.stderr.write('x'); print("+repr(status)+")",False),
                ("print('a'*100000)",False),
                ("import time; time.sleep(5)",False),
            ]:
                raw=body.encode()
                out,reaped=launch(p,raw,hashlib.sha256(raw).hexdigest(),time.monotonic()+0.4,reap_seconds=0.15)
                self.assertTrue(reaped)
                self.assertEqual(out,(status+"\n").encode() if good else BLOCK)
            self.assertEqual(launch(p,b"raise AssertionError", "wrong", time.monotonic()+3),(BLOCK,False))
            p.chmod(0o755)
            b=b"raise AssertionError"
            self.assertEqual(launch(p,b,hashlib.sha256(b).hexdigest(),time.monotonic()+3),(BLOCK,False))
if __name__=="__main__": unittest.main()
