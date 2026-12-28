"""Standalone exact Markdown no-follow map and explicit non-composition checks."""
import sys,types,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1))
m=types.ModuleType('derive');exec(compile(Path(__file__).with_name('derive.py').read_bytes(),'derive.py','exec'),m.__dict__)
class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old,cls.new=m.derive(REPO)
        cls.guard=m.exact(REPO,m.ACT,m.GUARD,m.GUARD_SHA)
        cls.integration=m.exact(REPO,m.ACT,m.INTEGRATE,m.INTEGRATE_SHA)
    def test_exact_standalone_one_path_map(self):
        self.assertEqual(m.mapsha(self.old),m.MAP_PRE);self.assertEqual(m.mapsha(self.new),m.MAP_POST)
        self.assertEqual(len(self.new),7);self.assertEqual(set(self.old),set(self.new))
        self.assertEqual({p for p in self.old if self.old[p]!=self.new[p]},{m.VOLUME})
        self.assertEqual(m.sha(self.old[m.STORE]),m.RECOVERY_STORE)
        self.assertEqual(m.sha(self.new[m.PARSER]),m.PARSER_SHA)
    def test_exact_tested_reader_extraction_and_view_bytes(self):
        old=self.old[m.VOLUME];new=self.new[m.VOLUME]
        self.assertEqual(m.sha(old),m.PRE);self.assertEqual(m.sha(new),m.POST)
        self.assertEqual(m.sha(m.extract(new)),m.ARCHIVE_POST)
        self.assertEqual(old[old.index(b'\nstruct MarkdownVolume:'):],new[new.index(b'\nstruct MarkdownVolume:'):])
        self.assertIn(b'O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC',new)
        self.assertIn(b'Darwin.fstat(fd, &info)',new)
        self.assertIn(b'FileHandle(fileDescriptor: fd, closeOnDealloc: false)',new)
        with self.assertRaises(ValueError):m.map_volume(old+b'\n',self.guard,self.integration)
    def test_explicit_other_lane_blockers(self):
        self.assertEqual(len(m.audit_dependencies(REPO)),5)
        # The standalone winner helper remains exact, not an invented merge
        # replacing D10's same-format and generation transaction.
        self.assertIn(b'MarkdownRecoveryAdmission.check(file: book.file, digest: book.id)',self.new[m.STORE])
        self.assertIn(b'guard change({ $0.recover(ids) }) else',self.new[m.STORE])
        self.assertNotIn(b'ArchiveRecoveryPlan.commit',self.new[m.STORE])
if __name__=='__main__':unittest.main()
