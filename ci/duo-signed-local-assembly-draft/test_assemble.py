from pathlib import Path
from tempfile import TemporaryDirectory
import time,unittest,subprocess,sys
from assemble import run, body, SUPPORT, BLOCK
class Tests(unittest.TestCase):
 def test_nonmac_and_wrong_pin(self):
    import platform
    if platform.system()=="Darwin": self.skipTest("no actual Apple invocation")
    package=Path.cwd()
    with TemporaryDirectory() as d:
        d=Path(d).resolve();repo=d/"repo";parent=d/"private";parent.mkdir(mode=0o700)
        for key,name in zip(SUPPORT,("builder.txt","scope.py.txt","outward.py.txt")):
            path=repo/key;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes((package/name).read_bytes())
        raw=body(package,repo,parent,d/"nonexistent.zip",time.monotonic())
        p=subprocess.run([sys.executable,"-I","-B","-c",raw.decode()],capture_output=True,timeout=3)
        self.assertEqual((p.returncode,p.stdout,p.stderr),(0,BLOCK,b""))
        self.assertEqual(run(package,repo,parent,d/"nonexistent.zip",time.monotonic()),(BLOCK,True))
        self.assertEqual(list(parent.iterdir()),[])
        path.write_bytes(b"changed")
        self.assertEqual(run(package,repo,parent,d/"nonexistent.zip",time.monotonic()),(BLOCK,False))
        self.assertEqual(list(parent.iterdir()),[])
if __name__=="__main__": unittest.main()
