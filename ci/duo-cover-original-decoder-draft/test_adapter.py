"""Actual frozen source and synthetic metadata/row tests only: no native video."""
import ast
import pathlib
import struct
import subprocess
import sys
import tempfile
import unittest
import adapter as a
REPO=pathlib.Path(sys.argv.pop(1)).resolve()
REF="814e391"
def git(name):
    return subprocess.check_output(["git","--no-replace-objects","-C",str(REPO),"show",REF+":"+name],timeout=20)
raw=git("ci/duo-files-d09/test_sample_table.py")
assert a.sha(raw)=="5df8cb824b9989f671f2f22ebb19b9d43274c3bea03a866709af420cbf1475bd"
nodes=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name in ("box","full","make_fixture")]
assert [n.name for n in nodes]==["box","full","make_fixture"]
ns={"struct":struct}
exec(compile(ast.Module(body=nodes,type_ignores=[]),"<exact metadata fixture>","exec"),ns)
fixture=ns["make_fixture"]
def rows(pts):
    return ("".join(f"02-book {i} {v}\n" for i,v in enumerate(pts))+
            f"DECODED 02-book {len(pts)} maxGap {max(y-x for x,y in zip(pts,pts[1:]))}\n").encode()
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=pathlib.Path(t.name)/"02-book.mp4"
    def seed(self,pts=(0,.25,.5),**kw):
        fixture(self.p,pts,**{"codec":b"avc1",**kw});return a.snapshot(self.p)
    def check(self,b,pts=(0,.25,.5),raw=None):
        return a.verify(REPO,self.p,rows(pts) if raw is None else raw,b,b["sha256"])
    def test_exact_source(self):
        raw=git("ci/phone_decode.swift");new=a.render(raw)
        self.assertEqual(a.sha(new),a.POST_SHA)
        for old,post in reversed(a.OPS):new=a.once(new,post,old)
        self.assertEqual(raw,new)
        with self.assertRaises(ValueError):a.render(raw+b"\n")
    def test_metadata_only_avc_variants_original_unchanged(self):
        for codec in (b"avc1",b"avc3"):
            b=self.seed(codec=codec,order=[0,300,150]);r=self.check(b)
            self.assertEqual((r["codec"],r["pixels"],r["count"],r["nativeProvenance"],r["visual"]),
                             (codec.decode(),[1398,2034],3,False,"not-evaluated"))
            self.assertEqual(a.snapshot(self.p),b)
    def test_hevc_and_dimensions_rejected(self):
        for kw in (dict(codec=b"hvc1"),dict(codec=b"hev1"),dict(pixels=(1206,2622))):
            b=self.seed(**kw)
            with self.assertRaisesRegex(ValueError,"wrong H264"):self.check(b)
    def test_original_duplicate_even_if_decoder_suppressed(self):
        b=self.seed((0,.25,.25))
        with self.assertRaisesRegex(RuntimeError,"duplicate original encoded"):self.check(b,(0,.25))
    def test_omitted_extra_shifted_offclock(self):
        b=self.seed()
        for pts in ((0,.5),(0,.25,.5,.75),(0,.25,.75),(0,.251,.5)):
            with self.assertRaises(RuntimeError):self.check(b,pts)
    def test_native_rows_reject_invalid(self):
        b=self.seed();base=rows((0,.25,.5))
        for malformed in (
            rows((0,.25,.25)),rows((0,.5,.25)),
            base.replace(b"02-book 1",b"02-book 0"),
            base.replace(b"02-book",b"03-turn76"),
            base.replace(b"0.25",b"nan"),base.replace(b"0.25",b"1e999"),
            base.replace(b"DECODED 02-book 3",b"DECODED 02-book 2"),
            base.replace(b"maxGap 0.25",b"maxGap 0.5"),
            base+b"DECODED 02-book 3 maxGap 0.25\n",
            base.rstrip(b"\n"),base.replace(b"\n",b"\r\n"),base+b"\n"):
            with self.subTest(raw=malformed),self.assertRaises(ValueError):self.check(b,raw=malformed)
    def test_original_changed_and_link_rejected(self):
        b=self.seed();self.p.write_bytes(self.p.read_bytes()+b"x")
        with self.assertRaisesRegex(ValueError,"before-decode"):self.check(b)
        b=self.seed();other=self.p.with_name("other");other.hardlink_to(self.p)
        with self.assertRaises(ValueError):a.snapshot(self.p)
        other.unlink();self.p.unlink();self.p.symlink_to(other)
        with self.assertRaises(OSError):a.snapshot(self.p)
    def test_wrong_original_sha_and_stem_rejected(self):
        b=self.seed()
        with self.assertRaises(ValueError):a.verify(REPO,self.p,rows((0,.25,.5)),b,"0"*64)
        with self.assertRaises(ValueError):a.snapshot(self.p.with_name("03-turn76.mp4"))
if __name__=="__main__":unittest.main()
