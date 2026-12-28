"""Exact owner milestone refinement checks; no actual Swift/native."""
import subprocess as sp,sys,types,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1))
m=types.ModuleType('derive');exec(compile(Path(__file__).with_name('derive.py').read_bytes(),'derive.py','exec'),m.__dict__)
OWNER_REF='a45b2897b8c43ea7af6554bf483a533baba010c2'
OWNER_PATH='ci/markdown-archive-recovery-milestone-draft/derive.py'
FIXTURE_REF='f821136ba2e7f30f6ac5dce52825c84aa1ebcd0a'
FIXTURE_PATH='ci/markdown-archive-recovery-draft/MarkdownRecoveryChecks.swift'
def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(REPO),*a],timeout=120)
def prefix(last):
    return b''.join(m.marker(n) for n in m.NAMES[:m.NAMES.index(last)+1])
class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=git('show',FIXTURE_REF+':'+FIXTURE_PATH)
        cls.owner=git('show',OWNER_REF+':'+OWNER_PATH)
        cls.old=m.owner_fixture(cls.raw);cls.new=m.derive(cls.raw)
    def test_exact_owner_and_reversible_fixture(self):
        self.assertEqual(self.owner,m.OWNER.encode());self.assertEqual(m.sha(self.owner),m.OWNER_SHA)
        self.assertEqual(m.sha(self.new),m.POST)
        new=self.new.decode()
        for line in ('        try fm.removeItem(at: md)\n','        try fm.createSymbolicLink(at: md, withDestinationURL: incoming)\n','        rejected { try restore() }\n'):
            self.assertIn(line,new)
        self.assertEqual(new.count('preconditionFailure("unexpected archive admission")'),1)
        self.assertEqual(new.count('resourceValues'),0)
        # Original assertion/action line minus exactly one added write.
        self.assertIn('do { try action(); FileHandle.standardOutput.write(Data("MD_FIXTURE unexpected-admission\\n".utf8)); preconditionFailure("unexpected archive admission") }',new)
    def test_signal_interval_and_exact_unexpected_admission(self):
        for last in ('names-rejected','symlink-removed','symlink-created'):
            self.assertEqual(m.classify(-6,True,prefix(last),b'raw exception'),('signal',last))
        self.assertEqual(m.classify(-6,True,prefix('symlink-created')+m.UNEXPECTED,b'raw exception'),('unexpected-admission','symlink-created'))
        self.assertEqual(m.classify(-6,False,prefix('symlink-created')+m.UNEXPECTED,b''),('window-late','symlink-created'))
        self.assertEqual(m.classify(0,True,prefix('symlink-created')+m.UNEXPECTED,b''),('fixture-check-blocked','symlink-created'))
        for bad in (prefix('names-rejected')+m.UNEXPECTED,prefix('symlink-rejected')+m.UNEXPECTED,
                    prefix('symlink-created')+m.UNEXPECTED+m.SUCCESS,prefix('symlink-created')+m.UNEXPECTED*2):
            self.assertEqual(m.classify(-6,True,bad,b''),('fixture-output-unrecognized','none'))
    def test_success_still_requires_all_fixed_completion_original_success_and_empty_stderr(self):
        out=prefix('symlink-rejected')+m.SUCCESS
        self.assertEqual(m.classify(0,True,out,b''),('success','symlink-rejected'))
        self.assertEqual(m.classify(1,True,out,b''),('exit-nonzero','symlink-rejected'))
        self.assertEqual(m.classify(0,True,out,b'raw'),('fixture-check-blocked','symlink-rejected'))
        self.assertEqual(m.classify(0,True,prefix('symlink-created')+m.SUCCESS,b''),('fixture-output-unrecognized','none'))
if __name__=='__main__':unittest.main()
