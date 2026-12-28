import hashlib,time,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from assemble import run,SUPPORT
from worker import BLOCK,marker,family,work,RESULT
from adapter import render as real_render
from launcher import launch
PACKAGE=Path(__file__).resolve().parent
REPO=PACKAGE.parents[1]

class Tests(unittest.TestCase):
 def test_body(self):
    import platform
    if platform.system()=="Darwin": self.skipTest("no Apple")
    with TemporaryDirectory() as d:
        d=Path(d).resolve();r=d/"repo";p=d/"private";p.mkdir(mode=0o700)
        for path in SUPPORT:
            f=r/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((REPO/path).read_bytes())
        self.assertEqual(run(PACKAGE,r,p,d/"nonexistent",time.monotonic()),(BLOCK+marker("python-bootstrap"),True))
        self.assertEqual(list(p.iterdir()),[])
 def test_pipe_no_forgery(self):
    with TemporaryDirectory() as d:
        root=Path(d).resolve()
        good=b"DUO_P0_SIGNED_LOCAL_ONLY signed-build-complete 2m\n"
        for output,expected in ((good,good),(good+marker("metal"),BLOCK),(BLOCK+marker("metal"),BLOCK+marker("metal")),(BLOCK+b"DUO_P0_SIGNED_WORKER /tmp/secret=blocked\n",BLOCK)):
            body=("import sys;sys.stdout.buffer.write("+repr(output)+")").encode()
            self.assertEqual(launch(root,body,hashlib.sha256(body).hexdigest(),time.monotonic()+4),(expected,True))
 def test_controlled_darwin_worker_and_cleanup(self):
    from contextlib import ExitStack
    import worker
    files=[(REPO/path).read_bytes() for path in SUPPORT]
    for scenario in ("pass","builder-fails","cleanup-fails","builder-and-cleanup-fail"):
        with self.subTest(scenario=scenario), TemporaryDirectory() as d:
            d=Path(d).resolve();r=d/"repo";p=d/"private";r.mkdir();p.mkdir(mode=0o700)
            events=[]
            real_module=worker.module
            def support(raw, pin):
                ns=real_module(raw,pin)
                if pin==worker.SCOPE_SHA:
                    ns["prepare"]=lambda repo,src:(events.append("prepare"),src.mkdir())
                return ns
            def compiled(raw):
                events.append("render")
                text=real_render(raw)
                tail=("\ndef run(*args,**kw):\n _mark(_family('metal-probe'))\n"+
                    (" raise ValueError('private')\n" if "builder" in scenario else
                     " return dict(scope='precreate-signed-generic-build-only',deviceCreated=False,appInstalled=False,nativeTest=False)\n"))
                return text+tail.encode()
            with ExitStack() as mocks:
                for name,value in (("platform.system","Darwin"),("platform.machine","arm64")):
                    mocks.enter_context(patch("worker."+name,return_value=value))
                mocks.enter_context(patch("worker.module",side_effect=support))
                mocks.enter_context(patch("worker.render",side_effect=compiled))
                mocks.enter_context(patch("worker.pinned_archive",side_effect=lambda a,b:(events.append("archive"),b.write_bytes(b"metadata-only"))))
                if "cleanup" in scenario:
                    mocks.enter_context(patch("worker.shutil.rmtree",side_effect=OSError("private")))
                line=work(r,p,d/"metadata",*files,time.monotonic())
                self.assertEqual(events,["render","archive","prepare"])
                if scenario=="pass":
                    self.assertEqual(line,b"DUO_P0_SIGNED_LOCAL_ONLY signed-build-complete 0m\n")
                elif "cleanup" in scenario:
                    self.assertEqual(line,BLOCK+marker("workspace"))
                else:
                    self.assertEqual(line,b"DUO_P0_SIGNED_LOCAL_ONLY blocked 0m\n"+marker("metal"))
            self.assertEqual(bool(list(p.iterdir())),"cleanup" in scenario)
 def test_labels(self):
    self.assertEqual(family("verify-xctest"), "post-sign")
    self.assertEqual(family("verify-/tmp/private"),"builder-unclassified")
if __name__=="__main__": unittest.main()
