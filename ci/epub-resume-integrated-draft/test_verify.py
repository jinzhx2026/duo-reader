"""Actual local Git fixtures for immutable integrated EPUB source gate."""
from pathlib import Path
import subprocess as sp
import tempfile
import unittest
import verify as v

REPO=Path.cwd().resolve()
# Immutable first reviewed restore patch commit, with original product unchanged.
# Allows the same regression after a future integrated product ref exists.
FIXTURE_PARENT="8a5f058e7f1ba52bc93ae4adb9900b196dd35a60"

def git(repo,*args):
    return sp.check_output(["git","-C",str(repo),*args],stderr=sp.DEVNULL).decode().strip()

def commit(repo,message,*paths):
    git(repo,"add","--",*paths)
    git(repo,"-c","user.name=Offline EPUB integrated gate","-c","user.email=offline@example.invalid",
        "commit","--no-verify","-m",message)
    return git(repo,"rev-parse","HEAD")

class IntegratedGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix="epub-integrated-fixtures-")
        cls.root=Path(cls.temp.name)/"repo"
        cls.parent=FIXTURE_PARENT
        assert not git(REPO,"diff","--name-only",v.BASE,cls.parent,"--",*v.SCOPE)
        assert v.sha(v.exact_regular_blob(REPO,cls.parent,v.PATCH))==v.PATCH_SHA
        sp.run(["git","clone","--shared","--no-checkout",str(REPO),str(cls.root)],check=True,
               stdout=sp.DEVNULL,stderr=sp.DEVNULL)
        git(cls.root,"checkout","--detach",cls.parent)
        git(cls.root,"apply","--check","--whitespace=error",v.PATCH)
        git(cls.root,"apply","--whitespace=error",v.PATCH)
        cls.candidate=commit(cls.root,"Offline exact EPUB integration fixture",v.FILE)
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()
    def setUp(self):
        git(self.root,"reset","--hard",self.candidate)
        git(self.root,"clean","-fd")
    def modify(self,path,raw=None):
        target=self.root/path
        if raw is None:target.write_bytes(target.read_bytes()+b"\n// fixture drift\n")
        else:
            target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        return commit(self.root,"offline adversarial fixture",path)
    def reject(self,ref,message):
        with self.assertRaisesRegex(v.Drift,message):
            v.verify(self.root,ref)
    def test_actual_exact_candidate(self):
        self.assertEqual(v.verify(self.root,self.candidate),dict(
            version=v.VERSION,baseline=v.BASE,ref=self.candidate,path=v.FILE,
            mode="100644",sha256=v.POST,patch_sha256=v.PATCH_SHA))
        # Positive fixture is not a proxy for actual native acceptance.
        self.assertEqual(git(self.root,"diff","--name-only",v.BASE,self.candidate,"--",*v.SCOPE),v.FILE)
    def test_cli_source_only_success_and_failure(self):
        script=Path(v.__file__).resolve()
        good=sp.run(["python3","-I","-B",str(script),"--repo",str(self.root),"--ref",self.candidate],
                    capture_output=True,text=True,check=True)
        self.assertIn(v.VERSION+" SOURCE ONLY "+self.candidate,good.stdout)
        self.assertNotIn("PASS",good.stdout)
        bad=sp.run(["python3","-I","-B",str(script),"--repo",str(self.root),"--ref",self.parent],
                   capture_output=True,text=True)
        self.assertNotEqual(bad.returncode,0)
        self.assertIn("DRIFT GATE FAILED",bad.stdout)
    def test_nonproduct_doc_commit_remains_valid(self):
        changed=self.modify("README.md")
        self.assertEqual(v.verify(self.root,changed)["ref"],changed)
    def test_dirty_worktree_cannot_affect_pinned_commit(self):
        for path in (v.FILE,v.PATCH,"ci/format-candidates/check.py","ci/format-candidates/check_combined.py"):
            target=self.root/path
            target.write_bytes(b"dirty worktree, not committed")
        self.assertEqual(v.verify(self.root,self.candidate)["sha256"],v.POST)
    def test_local_replace_ref_does_not_replace_immutable_baseline(self):
        git(self.root,"replace",v.BASE,self.candidate)
        try:self.assertEqual(v.verify(self.root,self.candidate)["baseline"],v.BASE)
        finally:git(self.root,"replace","-d",v.BASE)
    def test_noop_baseline_and_missing_candidate_rejected(self):
        self.reject(v.BASE,"must descend")
        self.reject(self.parent,"exactly one formal product path")
        self.reject("HEAD","explicit full candidate")
        self.reject("0"*40,"Git object or check unavailable")
    def test_nondescendant_rejected(self):
        self.reject(v.COMBINED_BASE,"merge-base")
    def test_wrong_restored_bytes_and_instrumentation_rejected(self):
        changed=self.modify(v.FILE)
        self.reject(changed,"pure reviewed postimage")
        git(self.root,"reset","--hard",self.candidate)
        target=self.root/v.FILE
        target.write_bytes(target.read_bytes()+b"\n// d09-epub-close-anchor\n")
        changed=commit(self.root,"offline instrumentation fixture",v.FILE)
        self.reject(changed,"pure reviewed postimage")
    def test_added_other_product_source_rejected(self):
        changed=self.modify("DuoReader/UnapprovedFixture.swift",b"// fixture\n")
        self.reject(changed,"exactly one formal product path")
    def test_modified_other_product_source_rejected(self):
        changed=self.modify("DuoReader/LibraryView.swift")
        self.reject(changed,"exactly one formal product path")
    def test_modified_product_project_rejected(self):
        changed=self.modify("project.yml")
        self.reject(changed,"exactly one formal product path")
    def test_deleted_other_product_source_rejected(self):
        path="DuoReader/LibraryView.swift";(self.root/path).unlink()
        changed=commit(self.root,"offline deletion fixture",path)
        self.reject(changed,"exactly one formal product path")
    def test_mode_changed_product_candidate_rejected(self):
        (self.root/v.FILE).chmod(0o755)
        # Git core.filemode on this controlled local fixture is true; force
        # index executable bit explicitly to test the actual committed mode.
        git(self.root,"update-index","--chmod=+x",v.FILE)
        git(self.root,"-c","user.name=Offline EPUB integrated gate","-c","user.email=offline@example.invalid",
            "commit","--no-verify","-m","offline mode fixture")
        changed=git(self.root,"rev-parse","HEAD")
        self.reject(changed,"wrong regular mode")
    def test_symlink_candidate_rejected(self):
        target=self.root/v.FILE;target.unlink();target.symlink_to("LibraryView.swift")
        changed=commit(self.root,"offline link fixture",v.FILE)
        self.reject(changed,"exactly one formal product path")
    def test_known_patch_drift_rejected(self):
        changed=self.modify(v.PATCH)
        self.reject(changed,"restore patch digest drift")
    def test_historical_gate_drift_rejected(self):
        for path in v.HISTORICAL:
            changed=self.modify(path)
            self.reject(changed,"candidate changed historical gate/patch")
            git(self.root,"reset","--hard",self.candidate)

if __name__=="__main__":unittest.main()
