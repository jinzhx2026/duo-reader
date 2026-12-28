"""Exact source and disposable POSIX descriptor interleaving, not actual Swift."""
import errno,os,stat,sys,tempfile,types,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1))
m=types.ModuleType('derive');exec(compile(Path(__file__).with_name('derive.py').read_bytes(),'derive.py','exec'),m.__dict__)
class SourceChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=m.original(REPO);cls.new=m.transform(cls.raw)
    def test_exact_reader_only_and_unchanged_pdf_behavior(self):
        self.assertEqual(m.sha(self.new),m.POST)
        a=self.raw.decode();b=self.new.decode()
        # Exact old reader guards are replaced; no other PDF/UI source changes.
        self.assertEqual(b.replace(m.NEW,m.OLD,1).replace('import CryptoKit\nimport Darwin\n','import CryptoKit\n',1),a)
        self.assertIn('O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC',m.NEW)
        self.assertIn('before.st_size <= off_t(128 << 20)',m.NEW)
        self.assertIn('Darwin.read(fd, raw.baseAddress, raw.count)',m.NEW)
        self.assertIn('same(before, after), same(before, atPath)',m.NEW)
        self.assertIn('SHA256.hash(data: data)',m.NEW)
        self.assertNotIn('Data(contentsOf: url)',m.NEW)
        with self.assertRaises(ValueError):m.transform(self.raw+b'\n')
    def test_exact_host_rendezvous_and_synthetic_image_bytes(self):
        host=m.host_extract(self.raw)
        self.assertEqual(m.sha(host),m.HOST_SHA)
        self.assertEqual(host.count(b'try hook?()'),2)
        self.assertIn(b'try hook?()\n        let data = try Data(contentsOf: url)',host)
        self.assertIn(b'let size = Int(before.st_size)\n        try hook?()',host)
        self.assertEqual(m.sha(m.donor()),m.PDF_SHA)
        self.assertIn(b'/Subtype /Image',m.donor())
        self.assertNotIn(b' Tj',m.donor())
class FilesystemChecks(unittest.TestCase):
    def test_real_controlled_second_open_terminal_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);path=root/'original.pdf';target=root/'known-target.pdf'
            donor=m.donor();expected=m.sha(donor)
            path.write_bytes(donor);target.write_bytes(donor)
            # Old source performs regular/size metadata, then independent path read.
            info=path.lstat();self.assertTrue(stat.S_ISREG(info.st_mode))
            path.unlink();path.symlink_to(target)
            data=path.read_bytes()
            self.assertEqual(len(data),info.st_size);self.assertEqual(m.sha(data),expected)
            self.assertTrue(stat.S_ISLNK(path.lstat().st_mode))
            with self.assertRaises(OSError) as e:os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            self.assertEqual(e.exception.errno,errno.ELOOP)
            self.assertEqual(target.read_bytes(),donor)
    def test_real_open_descriptor_path_replacement_detected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);path=root/'original.pdf';target=root/'known-target.pdf'
            donor=m.donor();path.write_bytes(donor);target.write_bytes(donor)
            fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
            try:
                before=os.fstat(fd);self.assertTrue(stat.S_ISREG(before.st_mode))
                path.unlink();path.symlink_to(target)
                opened=os.read(fd,len(donor)+1);after=os.fstat(fd);atpath=path.lstat()
                self.assertEqual(opened,donor)
                self.assertEqual(before.st_ino,after.st_ino)
                self.assertFalse(stat.S_ISREG(atpath.st_mode))
                self.assertNotEqual((before.st_dev,before.st_ino),(atpath.st_dev,atpath.st_ino))
            finally:os.close(fd)
            self.assertEqual(target.read_bytes(),donor)
if __name__=='__main__':unittest.main()
