"""Synthetic source preparation in isolated temporary clones of the real repository."""
import subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import prepare_native as p
SOURCE=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'checkout'
        sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(self.root)],check=True,timeout=60)
        self.g('checkout','-q','--detach',REF)
    def g(self,*args):return p.git(self.root,*args)
    def test_exact_three_postimages_and_prior_frozen_guard(self):
        r=p.prepare(self.root,REF,p.CASE);self.assertEqual(r['case'],p.CASE);self.assertEqual(r['sourcePaths'],3)
        self.assertEqual(r['paths'],p.POST)
        self.assertEqual(set(self.g('diff','--name-only',REF).decode().splitlines()),{p.EDITOR})
        self.assertEqual(set(self.g('ls-files','--others','--exclude-standard').decode().splitlines()),{p.POLICY,p.DEST})
        for path,h in p.POST.items():self.assertEqual(p.sha((self.root/path).read_bytes()),h)
        sp.run([sys.executable,'-B','-m','unittest','discover','-s','ci/group-draft-d05','-q'],cwd=self.root,check=True,timeout=60)
        with self.assertRaises(ValueError):p.prepare(self.root,REF,p.CASE)
    def test_wrong_route_ref_or_dirty_source_rejected_without_mutation(self):
        for case,ref in ((p.CASE+'Extra',REF),(p.CASE,REF[:10])):
            with self.assertRaises(ValueError):p.prepare(self.root,ref,case)
            self.assertEqual(self.g('status','--porcelain','--untracked-files=all'),b'')
        (self.root/p.EDITOR).write_bytes(b'unreviewed')
        with self.assertRaises(ValueError):p.prepare(self.root,REF,p.CASE)
        self.assertFalse((self.root/p.DEST).exists());self.assertFalse((self.root/p.POLICY).exists())
    def test_committed_fixture_or_formal_drift_rejected(self):
        for path in (p.UI,p.EDITOR):
            self.g('reset','--hard',REF)
            (self.root/path).write_bytes(b'changed')
            self.g('add',path)
            self.g('-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','synthetic drift')
            ref=self.g('rev-parse','HEAD').decode().strip()
            with self.assertRaises(ValueError):p.prepare(self.root,ref,p.CASE)
            self.assertFalse((self.root/p.DEST).exists());self.assertFalse((self.root/p.POLICY).exists())
if __name__=='__main__':unittest.main()
