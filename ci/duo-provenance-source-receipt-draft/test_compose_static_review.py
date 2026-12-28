"""Only verified local helper imports are executed; no App, codesign or Git."""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase,main
import compose_static_review as c
import source_receipt as r

HERE=Path(__file__).resolve().parent
class StaticReview(TestCase):
    def test_isolated_pinned_no_collision(self):
        parts,body=c.exact_review_transport(HERE,True)
        self.assertEqual(sum(map(len,parts)),26744)
        with TemporaryDirectory() as td:
            l=Path(td).resolve()
            out=subprocess.run([sys.executable,"-I","-B","-c",body.decode("utf8")],cwd=l,
                env={"PATH":"/usr/bin:/bin","HOME":str(l),"LANG":"C"},capture_output=True,timeout=10)
        self.assertEqual((out.returncode,out.stdout,out.stderr),(0,b"CAPSULE-IMPORT-ONLY\n",b""))
        print("exact import-only capsule transport bytes:",len(body))
    def test_no_unpinned_source_or_symlink(self):
        with TemporaryDirectory() as td:
            l=Path(td).resolve()
            for n,_,_ in c.INPUTS:
                p=l/n;p.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(HERE/n,p)
            p=l/"reviewed/xcent_relation.py"
            raw=p.read_bytes();p.write_bytes(b"#"+raw[1:])
            with self.assertRaisesRegex(r.ReceiptError,"file-pin"):c.exact_review_transport(l)
            p.unlink();p.symlink_to(HERE/"reviewed/xcent_relation.py")
            with self.assertRaises(OSError):c.exact_review_transport(l)
if __name__=="__main__":main()
