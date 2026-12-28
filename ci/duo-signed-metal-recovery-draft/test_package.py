"""Actual local isolated child for format and no-host gates; no Apple/network."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import sys,time
from unittest import TestCase,main
BASE=Path(__file__).resolve().parent
PACKAGE=BASE
REPO=BASE.parents[1]
sys.path.insert(0,str(PACKAGE))
from assemble import run,SUPPORT
from launcher import launch,BLOCK
from worker import marker
from metal_repair import STAGES

class Tests(TestCase):
 def test_exact_nested_package(self):
    import platform
    if platform.system()=="Darwin": self.skipTest("never run Apple in offline tests")
    with TemporaryDirectory() as d:
        d=Path(d).resolve();repo=d/"repo";private=d/"private";private.mkdir(mode=0o700)
        for path in SUPPORT:
            rel=Path(path);(repo/rel).parent.mkdir(parents=True,exist_ok=True)
            data=(REPO/rel).read_bytes()
            (repo/rel).write_bytes(data)
        self.assertEqual(run(PACKAGE,repo,private,d/"nonexistent",time.monotonic()),
                         (BLOCK+marker("python-bootstrap"),True))
        self.assertEqual(list(private.iterdir()),[])
 def test_fixed_outer_worker_lines(self):
    with TemporaryDirectory() as d:
        root=Path(d).resolve()
        old_ok=b"DUO_P0_SIGNED_LOCAL_ONLY signed-build-complete 2m\n"
        samples=[(BLOCK+marker(x),BLOCK+marker(x)) for x in STAGES]
        samples += [(old_ok,old_ok),(old_ok+marker("metal-install"),BLOCK),
                    (BLOCK+b'DUO_P0_SIGNED_WORKER metal-install /private=blocked\n',BLOCK),
                    (BLOCK+marker("metal-install")+b"\x00",BLOCK)]
        for out,want in samples:
            body=("import sys;sys.stdout.buffer.write("+repr(out)+")").encode()
            self.assertEqual(launch(root,body,sha256(body).hexdigest(),time.monotonic()+4),(want,True))

if __name__=="__main__": main()
