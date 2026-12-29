"""Actual source preparation and destination refusal tests, never Swift."""
import sys
import tempfile
import unittest
from pathlib import Path
import stage_inputs as s

ROOT = Path(sys.argv.pop(1)).resolve()
GROUP = Path(sys.argv.pop(1)).resolve()


class StageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=ROOT.parent)
        self.addCleanup(self.tmp.cleanup)
        self.external = Path(self.tmp.name).resolve()

    def test_exact_two_source_files(self):
        out = self.external / "fresh"
        result = s.stage(ROOT, GROUP, out)
        self.assertEqual(result["files"], s.OUTPUTS)
        self.assertFalse(result["compiled"] or result["executed"] or result["decisionsReadOrWritten"])
        self.assertEqual({p.name for p in out.iterdir()}, set(s.OUTPUTS))
        for p in out.iterdir():
            self.assertEqual(s.blob(p.read_bytes()), s.OUTPUTS[p.name])
            self.assertEqual(p.stat().st_mode & 0o777, 0o400)

    def test_existing_output_kept_unchanged(self):
        out = self.external / "existing"
        out.mkdir()
        marker = out / "marker"
        marker.write_bytes(b"synthetic unchanged")
        with self.assertRaises(ValueError):
            s.stage(ROOT, GROUP, out)
        self.assertEqual(marker.read_bytes(), b"synthetic unchanged")
        self.assertEqual({p.name for p in out.iterdir()}, {"marker"})

    def test_source_and_group_descendants_refused(self):
        for out in (ROOT / "fresh-inside-root", GROUP / "fresh-inside-group"):
            self.assertFalse(out.exists())
            with self.subTest(out=out), self.assertRaises(ValueError):
                s.stage(ROOT, GROUP, out)
            self.assertFalse(out.exists())

    def test_missing_and_symlink_parent_refused(self):
        out = self.external / "absent" / "new"
        with self.assertRaises(ValueError):
            s.stage(ROOT, GROUP, out)
        self.assertFalse(out.parent.exists())
        target = self.external / "physical"
        target.mkdir()
        link = self.external / "link"
        link.symlink_to(target, target_is_directory=True)
        with self.assertRaises(ValueError):
            s.stage(ROOT, GROUP, link / "new")
        self.assertEqual(list(target.iterdir()), [])

    def test_output_symlink_refused(self):
        target = self.external / "target"
        target.mkdir()
        link = self.external / "output"
        link.symlink_to(target, target_is_directory=True)
        with self.assertRaises(ValueError):
            s.stage(ROOT, GROUP, link)
        self.assertEqual(list(target.iterdir()), [])

    def test_forbid_parent_traversal(self):
        physical = self.external / "physical"
        physical.mkdir()
        out = physical / ".." / "new"
        with self.assertRaises(ValueError):
            s.stage(ROOT, GROUP, out)
        self.assertFalse((self.external / "new").exists())

    def test_bad_public_pin_no_output(self):
        clone = self.external / "clone"
        # Copy only the pinned, explicitly named public source inputs,
        # never the whole checkout, history, unrelated files or credentials.
        pins = {
            "DuoReader/CitationReview.swift": "0ef0b53816dbef37132516bf0026410427b60ac6",
            "DuoReader/CitationDecision.swift": "7c6a635c9510b3923a0820953790599485fa18ee",
            "DuoReader/AtlasPresentation.swift": "68f49d5185bc205558c758e2d5f1a319be51cd34",
            "ci/e01-strict-citation-group-draft/recipe.json": "aabadc00943dfdf223a7b24615e43b71407f19a1",
            "ci/AtlasOverlayProbe.swift": "fe49a19a8f0ca8e19fd45cc9ebaa765a48f3ed26",
            "ci/DecisionProbe.swift": "1ce335b1c0847b89e069349e7e6ea7412edf1c2c",
            "ci/f04-decision-failclosed-draft/DecisionFailClosedTests.swift": "dac22d4505addfb4e7051e5bb9a7f55d3aacc11e",
        }
        for relative, want in pins.items():
            source = ROOT / relative
            self.assertTrue(source.is_file() and source.resolve() == source)
            data = source.read_bytes()
            self.assertEqual(s.blob(data), want)
            target = clone / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        invalid_group = clone / "ci/f04-group-release-current-rebind-draft"
        invalid_group.mkdir(parents=True)
        group_recipe = GROUP / "recipe.json"
        self.assertTrue(group_recipe.is_file() and group_recipe.resolve() == group_recipe)
        data = group_recipe.read_bytes()
        self.assertEqual(s.blob(data), "83a6a65173c8015f72bfd7b3d9172ae4f1685fc3")
        (invalid_group / "recipe.json").write_bytes(data)
        p = clone / "DuoReader/CitationDecision.swift"
        p.write_bytes(p.read_bytes() + b"\n")
        out = self.external / "new"
        with self.assertRaises(ValueError):
            s.stage(clone, invalid_group, out)
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
