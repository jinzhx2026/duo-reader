"""Offline gates, no simulator or network."""
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import unittest
import prepare as p


class PrepareTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.repo = Path(__file__).resolve().parents[2]
        for path in (*p.PRE, *p.SUPPORT, p.PATCH):
            dest = self.root / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.repo / path, dest)

    def test_exact_regular_pre_post_images_and_patch_scope(self):
        p.check_files(self.root, p.PRE)
        p.check_files(self.root, p.SUPPORT)
        p.check_patch(self.root)
        p.git(self.root, "apply", "--check", "--whitespace=error", str(p.PATCH))
        p.git(self.root, "apply", "--whitespace=error", str(p.PATCH))
        p.check_files(self.root, p.POST)
        p.check_files(self.root, p.SUPPORT)
        with self.assertRaisesRegex(RuntimeError, "exact input drift"):
            p.check_files(self.root, p.PRE)

    def test_patch_and_preimage_mutations_fail_closed(self):
        patch = self.root / p.PATCH
        original = patch.read_bytes()
        patch.write_bytes(original + b"\n")
        with self.assertRaisesRegex(RuntimeError, "exact input drift"):
            p.check_patch(self.root)
        patch.write_bytes(original)
        target = self.root / next(iter(p.PRE))
        target.write_bytes(target.read_bytes() + b"\n")
        with self.assertRaisesRegex(RuntimeError, "exact input drift"):
            p.check_files(self.root, p.PRE)

    def test_links_rejected_even_if_digest_matches(self):
        target = self.root / next(iter(p.PRE))
        content = target.read_bytes()
        duplicate = target.with_name("duplicate")
        duplicate.write_bytes(content)
        target.unlink()
        target.symlink_to(duplicate)
        with self.assertRaisesRegex(RuntimeError, "linked patch input"):
            p.check_files(self.root, p.PRE)
        target.unlink()
        os.link(duplicate, target)
        with self.assertRaisesRegex(RuntimeError, "unsafe patch input"):
            p.check_files(self.root, p.PRE)

    def test_wrapper_requires_native_success_before_strict_sample_gate(self):
        script = (self.repo / "ci/cancel-deselect-draft/run.sh").read_text()
        sequence = ("set -euo pipefail",
                    "prepare.py apply-disposable",
                    "unittest discover -s ci/d09",
                    "unittest discover -s ci/format-candidates",
                    "unittest discover -s ci/txt-passage-d09",
                    "bash ci/d09/run.sh --combined-cancel-hevc",
                    "ci/d09_original_gate.py --case DuoReaderUITests/FilesRootTests/testExportCancelTwice >>citation-proof/run.log 2>&1")
        pos = 0
        for phrase in sequence:
            pos = script.index(phrase, pos) + len(phrase)
        self.assertNotIn("|| true", script)
        self.assertNotIn("|| exit 0", script)
        self.assertNotIn("git push", script)
        self.assertEqual(script.count("ci/d09/run.sh --combined-cancel-hevc"), 1)
        self.assertEqual(script.count("ci/d09_original_gate.py --case"), 1)
        sp.run(["bash", "-n", str(self.repo/"ci/cancel-deselect-draft/run.sh")], check=True)


if __name__ == "__main__":
    unittest.main()
