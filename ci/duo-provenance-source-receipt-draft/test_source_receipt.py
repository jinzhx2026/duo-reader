"""Local receipt-only tests. No Apple executable, signing, or remote invocation."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from unittest import TestCase, main
from unittest.mock import patch
import source_receipt as s

HERE=Path(__file__).resolve().parent
DATA=HERE/"data"
REPO=Path(os.environ["DUO_RECEIPT_REPO"]).resolve(strict=True)
HEAD="f475ae7f3b4be6d57431f5767677c33bdb6b480c"
def end():return time.monotonic()+45

class ReceiptTests(TestCase):
    def test_real_private_receipt_and_protected_postimages(self):
        with TemporaryDirectory() as td:
            base=Path(td).resolve()
            received=s.prepare_source(REPO,HEAD,DATA,base,end())
            self.assertEqual(received,{"scope":"source-receipt-only","head":HEAD,
                "formalTree":s.FORMAL_TREE,"files":122,"before":s.PRE,"after":s.POST,"appleEvidence":False})
            for n,(_,size,digest) in s.IMAGES.items():
                p=base/"source"/n
                self.assertEqual(p.stat().st_size,size)
                self.assertEqual(s.sha(p.read_bytes()),digest)
                self.assertNotEqual(s.sha((REPO/n).read_bytes()),digest)
    def test_pin_manifest_duplicate_and_cross_role(self):
        raw=(DATA/"manifest.json").read_bytes()
        good=s.manifest(raw)
        bad=bytearray(raw);bad[-2]^=1
        with self.assertRaisesRegex(s.ReceiptError,"manifest-pin"):
            s.manifest(bytes(bad))
        with self.assertRaisesRegex(s.ReceiptError,"duplicate"):
            s.uniq((("field",1),("field",2)))
        app=next(n for n in good["files"] if n.startswith("DuoReader/") and n not in s.IMAGES)
        suffix=app[len("DuoReader/"):]
        for new,msg in (("Untrusted/"+suffix,"receipt-role"),("Share/ABCD"+suffix,"receipt-map")):
            m={**good,"files":dict(good["files"])}
            m["files"][new]=m["files"].pop(app)
            changed=s.canon(m)
            self.assertEqual(len(changed),len(raw))
            # An adversarial test-only manifest pin does not change the independently
            # pinned original PRE/POST digests and protected destination roles.
            with patch.object(s,"DATA_PIN",s.sha(changed)):
                with self.assertRaisesRegex(s.ReceiptError,msg):
                    s.manifest(changed)
    def test_synthetic_path_alias_and_unexpected_ownership(self):
        with TemporaryDirectory() as td:
            b=Path(td).resolve()
            with s.rootfd(b,True) as fd:
                s.write_new(fd,"A/one",b"data",end())
                self.assertEqual(s.read_exact(fd,"A/one",4,end(),s.sha(b"data"),0o644),b"data")
                for n in ("A/../A/one","/A/one","A//one","other\\evil"):
                    with self.assertRaises(s.ReceiptError):
                        s.read_exact(fd,n,4,end())
                (b/"alias").symlink_to(b/"A",target_is_directory=True)
                (b/"A"/"symlink").symlink_to(b/"A"/"one")
                for alias in ("alias/one","A/symlink"):
                    with self.assertRaises((s.ReceiptError,OSError)):
                        s.read_exact(fd,alias,4,end())
                os.link(b/"A"/"one",b/"A"/"hardlink")
                with self.assertRaisesRegex(s.ReceiptError,"owned-file"):
                    s.read_exact(fd,"A/one",4,end())
                (b/"A"/"hardlink").unlink()
                (b/"A").chmod(0o777)
                with self.assertRaisesRegex(s.ReceiptError,"owned-dir"):
                    s.read_exact(fd,"A/one",4,end())
                (b/"A").chmod(0o700)
                with self.assertRaisesRegex(s.ReceiptError,"file-pin"):
                    s.read_exact(fd,"A/one",4,end(),s.sha(b"wrong"))
    def test_wrong_HEAD_and_tampered_raw_postimage(self):
        with TemporaryDirectory() as td:
            w=Path(td).resolve();lease=w/"lease";lease.mkdir(mode=0o700);other=w/"data"
            shutil.copytree(DATA,other)
            with self.assertRaisesRegex(s.ReceiptError,"receipt-head"):
                s.prepare_source(REPO,"0"*40,other,lease,end())
            self.assertFalse(list(lease.iterdir()))
            p=other/"book-paper.postimage.data"
            b=p.read_bytes();p.write_bytes(bytes([b[0]^1])+b[1:])
            with self.assertRaisesRegex(s.ReceiptError,"file-pin"):
                s.prepare_source(REPO,HEAD,other,lease,end())
            self.assertFalse(list(lease.iterdir()))
    def test_materialized_role_and_empty_foreign_directory_fail(self):
        with TemporaryDirectory() as td:
            w=Path(td).resolve();s.prepare_source(REPO,HEAD,DATA,w,end())
            root=w/"source";m=s.manifest((DATA/"manifest.json").read_bytes())
            self.assertEqual(s.verify_source(root,m,end()),s.POST)
            foreign=root/"Share"/"unexpected";foreign.mkdir(mode=0o700)
            with self.assertRaisesRegex(s.ReceiptError,"foreign-dir"):
                s.verify_source(root,m,end())
            foreign.rmdir()
            (root/"DuoReader"/"BookPaper.swift").rename(root/"Share"/"BookPaper.swift")
            with self.assertRaisesRegex(s.ReceiptError,"materialized-inventory"):
                s.verify_source(root,m,end())
    def test_raw_and_transport_admission_and_true_isolated_smoke(self):
        source=(HERE/"source_receipt.py").read_bytes()
        body=source+b"\nimport sys\nr=prepare_source(sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4],time.monotonic()+30)\nif r['scope']!='source-receipt-only' or r['appleEvidence'] is not False: raise RuntimeError('scope')\nprint('SOURCE-RECEIPT-ONLY')\n"
        s.capsule((source,body[len(source):]),body)
        for components,transport in (((b"x"*65536,b"x"),b"x"),((b"x",),b"x"*65537),((b"",),b"x")):
            with self.assertRaises(s.ReceiptError):
                s.capsule(components,transport)
        with TemporaryDirectory() as td:
            lease=Path(td).resolve()
            p=subprocess.run([sys.executable,"-I","-B","-c",body.decode("utf8"),str(REPO),HEAD,str(DATA),str(lease)],
                cwd=lease,env={"PATH":"/usr/bin:/bin","LANG":"C","HOME":str(lease)},capture_output=True,timeout=45)
            self.assertEqual((p.returncode,p.stdout,p.stderr),(0,b"SOURCE-RECEIPT-ONLY\n",b""))
        print("isolated Python source-only transport bytes:",len(body))

if __name__=="__main__":main()
