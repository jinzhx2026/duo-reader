from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,main
from hashlib import sha256
from launcher import launch,BLOCK
from adapter import render
from worker import family,marker
import time
class Split(TestCase):
 def test_exact_builder_anchors(self):
    source=render((Path(__file__).resolve().parents[2]/"ci/duo-cover-signed-build-draft/build.py").read_bytes())
    compile(source,"<pinned-derived>","exec")
    self.assertEqual(source.count(b"_status_mark"),0)
    self.assertEqual(source.count(b"_mark(_family(label))"),1)
    self.assertIn(b'iPhoneSimulator27.3.sdk',source)
 def test_real_pipe_and_fixed_labels(self):
    with TemporaryDirectory() as d:
        for orig,stage in (("xcode","xcode-version"),("sdk-path","sdk-path"),("sdk-version","sdk-version"),("swift-version","swift-version")):
            out=BLOCK+marker(family(orig))
            self.assertEqual(out,BLOCK+("DUO_P0_SIGNED_WORKER "+stage+"=blocked\n").encode())
            body=("import sys;sys.stdout.buffer.write("+repr(out)+")").encode()
            self.assertEqual(launch(Path(d).resolve(),body,sha256(body).hexdigest(),time.monotonic()+4),(out,True))
        self.assertEqual(family("sdk-path\n/private"),"builder-unclassified")
if __name__=="__main__": main()
