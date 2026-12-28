"""Exact source + actual disposable POSIX regressions; no Swift or user data."""
import errno
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess as sp
import sys
import tempfile
import unittest
import zipfile
import check as c
REPO=Path(sys.argv.pop(1)).resolve()
def identity(s):
    return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def verify(path,expected):
    try:fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    except OSError as e:
        if e.errno==errno.ENOENT:raise FileNotFoundError(path) from None
        raise ValueError("invalid destination") from e
    with os.fdopen(fd,"rb") as f:
        a=os.fstat(fd)
        if not stat.S_ISREG(a.st_mode) or not 0<a.st_size<=128<<20:raise ValueError("not regular")
        raw=f.read();b=os.fstat(fd);z=path.lstat()
        if c.sha(raw)!=expected or identity(a)!=identity(b) or identity(b)!=identity(z):raise ValueError("different or changed")
        return identity(b)
def still(path,proof):
    try:return stat.S_ISREG(path.lstat().st_mode) and identity(path.lstat())==proof
    except OSError:return False
def exact_missing_publish(root,dest,donor,expected,*,race=None):
    # Existing Swift helper's non-overwrite publication projected onto actual
    # scratch POSIX; no Swift implementation/behavior is claimed.
    if os.path.lexists(dest):raise ValueError("destination exists")
    verify(donor,expected)
    with tempfile.TemporaryDirectory(dir=root,prefix=".projection-") as d:
        stage=Path(d)/"original";shutil.copyfile(donor,stage);verify(stage,expected)
        if race:race()
        os.link(stage,dest)
        verify(dest,expected)
def projected_first_import(root,donor,*,stale=False,save=True,mutate_stage=None,race=None):
    # Pure control-flow projection solely for independently exercising
    # actual bytes/non-overwrite/path stats. Not actual catalog/Swift execution.
    expected=c.sha(donor.read_bytes());dest=root/(expected+donor.suffix)
    try:
        staged=verify(donor,expected)
        try:original=verify(dest,expected)
        except FileNotFoundError:
            exact_missing_publish(root,dest,donor,expected,race=race)
            original=verify(dest,expected)
        if mutate_stage:mutate_stage()
        if stale or not still(dest,original) or not still(donor,staged):return False
        if not save:return False
        if still(donor,staged):donor.unlink()
        return True
    except (ValueError,OSError):return False
def epub():
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        z.writestr("mimetype","application/epub+zip",compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml",'<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr("OEBPS/content.opf",'<package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Archive Orbit</dc:title><dc:identifier id="id">synthetic-1</dc:identifier><dc:language>en</dc:language></metadata><manifest><item id="p" href="p.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="p"/></spine></package>')
        z.writestr("OEBPS/p.xhtml",'<html xmlns="http://www.w3.org/1999/xhtml"><body><p>Orbit Harbor original.</p></body></html>')
    original=b.getvalue();changed=bytearray(original)
    offset=changed.index(b"PK\x01\x02");changed[offset+12]^=1 # DOS mtime metadata; data CRC and lengths intact.
    result=bytes(changed)
    for raw in (original,result):
        with zipfile.ZipFile(io.BytesIO(raw)) as z:assert z.testzip() is None
    assert len(original)==len(result) and original!=result
    return original,result
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows=c.reconstruct(REPO);cls.out=c.candidate(cls.rows)
    def test_exact_source_and_reverse_patch(self):
        p=c.patch(self.rows,self.out);self.assertEqual(p,(c.HERE/"first-import-collision.patch").read_bytes())
        h=json.loads((c.HERE/"hashes.json").read_bytes())
        self.assertEqual(h["post36"],c.mapsha({n:c.sha(v) for n,v in self.out.items()}))
        self.assertEqual(h["patch"],c.sha(p))
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for n in (c.PATH,c.HELPER):
                f=root/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(self.rows[n]);f.chmod(0o644)
            for reverse,want in ((False,self.out),(True,self.rows)):
                args=["git","apply","--whitespace=error",*(["--reverse"] if reverse else [])]
                sp.run(args+["--check","-"],cwd=root,input=p,check=True,timeout=20)
                sp.run(args+["-"],cwd=root,input=p,check=True,timeout=20)
                self.assertEqual({n:(root/n).read_bytes() for n in (c.PATH,c.HELPER)},{n:want[n] for n in(c.PATH,c.HELPER)})
    def test_actual_source_no_publish_before_both_proofs(self):
        t=self.out[c.PATH].decode();a=t.index(c.NEW_BODY)
        self.assertNotIn("fileExists(atPath: dest.path)",c.NEW_BODY)
        self.assertLess(c.NEW_BODY.index("verifyIncoming"),c.NEW_BODY.index("refillMissing"))
        self.assertLess(c.NEW_BODY.index("catalogGeneration == generation"),c.NEW_BODY.index("if change("))
        self.assertLess(c.NEW_BODY.index("stillMatchesIncoming"),c.NEW_BODY.index("if change("))
        self.assertLess(c.NEW_BODY.index("if change("),c.NEW_BODY.index("removeItem(at: url)"))
        self.assertEqual(t[:a],self.rows[c.PATH].decode().split(c.OLD_BODY)[0])
        self.assertIn("保留本机文件及待导入副本",c.NEW_BODY)
        # Existing purge/recover/history and helper implementation unchanged.
        self.assertEqual(self.rows[c.HELPER].decode().replace(c.OLD_COMMENT,c.NEW_COMMENT),self.out[c.HELPER].decode())
    def test_same_length_txt_and_epub_corrupt_orphan_old_predicate(self):
        for suffix,original,changed in ((".txt",b"Orbit Harbor A",b"Orbit Harbor B"),(".epub",*epub())):
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);donor=root/("incoming"+suffix);donor.write_bytes(original)
                dest=root/(c.sha(original)+suffix);dest.write_bytes(changed)
                self.assertEqual(len(original),len(changed));self.assertNotEqual(c.sha(original),c.sha(changed))
                # Actual old source skipped copy when existing and only gated
                # PDF/DOCX; this branch would allow publish for these formats.
                self.assertTrue(dest.exists() and suffix not in (".pdf",".docx"))
                old=identity(dest.stat());self.assertFalse(projected_first_import(root,donor))
                self.assertEqual(dest.read_bytes(),changed);self.assertEqual(identity(dest.stat()),old);self.assertEqual(donor.read_bytes(),original)
    def test_healthy_existing_and_absent_exact(self):
        for existing in (False,True):
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);donor=root/"incoming.txt";raw=b"Orbit exact";donor.write_bytes(raw);dest=root/(c.sha(raw)+".txt")
                if existing:dest.write_bytes(raw);old=identity(dest.stat())
                self.assertTrue(projected_first_import(root,donor));self.assertEqual(dest.read_bytes(),raw);self.assertFalse(donor.exists())
                if existing:self.assertEqual(identity(dest.stat()),old)
    def test_symlink_directory_fifo_refuse_preserve(self):
        for mode in ("link","dangling","directory","fifo"):
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);donor=root/"incoming.txt";raw=b"Orbit exact";donor.write_bytes(raw);dest=root/(c.sha(raw)+".txt");sentinel=root/"sentinel"
                if mode=="link":sentinel.write_bytes(b"untouched");dest.symlink_to(sentinel)
                elif mode=="dangling":dest.symlink_to(sentinel)
                elif mode=="directory":dest.mkdir();(dest/"child").write_bytes(b"untouched")
                else:os.mkfifo(dest)
                before=dest.lstat()
                self.assertFalse(projected_first_import(root,donor));self.assertEqual(donor.read_bytes(),raw)
                self.assertEqual(identity(dest.lstat()),identity(before))
                if mode=="link":self.assertEqual(sentinel.read_bytes(),b"untouched")
                if mode=="directory":self.assertEqual((dest/"child").read_bytes(),b"untouched")
    def test_competing_destination_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);donor=root/"incoming.txt";raw=b"Orbit exact";donor.write_bytes(raw);dest=root/(c.sha(raw)+".txt")
            self.assertFalse(projected_first_import(root,donor,race=lambda:dest.write_bytes(b"competing")))
            self.assertEqual(dest.read_bytes(),b"competing");self.assertEqual(donor.read_bytes(),raw)
            self.assertFalse(any(x.name.startswith(".projection-") for x in root.iterdir()))
    def test_stale_or_failed_publish_retains_donor_and_exact_original(self):
        for mode in ("stale","failed","changed"):
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);donor=root/"incoming.txt";raw=b"Orbit exact";donor.write_bytes(raw);dest=root/(c.sha(raw)+".txt")
                self.assertFalse(projected_first_import(root,donor,stale=mode=="stale",save=mode!="failed",mutate_stage=(lambda:donor.write_bytes(b"Orbit other")) if mode=="changed" else None))
                self.assertEqual(dest.read_bytes(),raw);self.assertEqual(donor.read_bytes(),b"Orbit other" if mode=="changed" else raw)
if __name__=="__main__":unittest.main()
