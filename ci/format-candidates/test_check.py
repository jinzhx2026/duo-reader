import base64
from pathlib import Path
import subprocess as sp
import tempfile
import unittest
import check

class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.repo=self.root/"repo"
        self.repo.mkdir()
        self.git("init","-q")
        self.git("config","user.email","fixture@example.invalid")
        self.git("config","user.name","Synthetic fixture")
        self.src=self.repo/"DuoReader"/"A.swift"
        self.src.parent.mkdir()
        self.src.write_text("let a = 1\n")
        self.base=self.commit()
        self.src.write_text("let a = 2\n")
        patch=self.git("diff","--","DuoReader/A.swift")
        self.git("checkout","--","DuoReader/A.swift")
        self.patch=self.repo/"candidate.patch"
        self.patch.write_bytes(patch)
        self.fixture=self.repo/"sample.b64"
        self.fixture.write_bytes(base64.b64encode(b"sample"))
        self.ref=self.commit()
        self.spec=dict(base=self.base,patch="candidate.patch",patch_sha=check.digest(patch),
                       files={"DuoReader/A.swift"},new=set(),
                       fix={"sample.b64":check.digest(b"sample")})

    def git(self,*args):
        return sp.check_output(["git","-C",str(self.repo),*args],stderr=sp.DEVNULL)
    def commit(self):
        self.git("add","-A")
        self.git("commit","-qm","synthetic")
        return self.git("rev-parse","HEAD").decode().strip()
    def run_gate(self,ref,spec=None):
        return check.verify_candidate(self.repo,ref,spec or self.spec,self.root/"out")

    def test_uses_pin_not_dirty_worktree(self):
        self.src.write_text("uncommitted change\n")
        self.assertEqual(self.run_gate(self.ref),{"DuoReader/A.swift":check.digest(b"let a = 2\n")})
        self.assertEqual(self.src.read_text(),"uncommitted change\n")

    def test_changed_product_ref_rejected(self):
        self.src.write_text("let a = 3\n")
        with self.assertRaisesRegex(check.Drift,"product source"):
            self.run_gate(self.commit())

    def test_patch_mutation_rejected(self):
        self.patch.write_bytes(self.patch.read_bytes()+b"\n")
        with self.assertRaisesRegex(check.Drift,"patch bytes"):
            self.run_gate(self.commit())

    def test_fixture_mutation_rejected(self):
        self.fixture.write_bytes(base64.b64encode(b"wrong"))
        with self.assertRaisesRegex(check.Drift,"fixture digest"):
            self.run_gate(self.commit())

    def test_wrong_patch_path_scope_rejected(self):
        spec=dict(self.spec,files={"DuoReader/A.swift","DuoReader/B.swift"},new={"DuoReader/B.swift"})
        with self.assertRaisesRegex(check.Drift,"path set"):
            self.run_gate(self.ref,spec)

if __name__=="__main__":
    unittest.main()
