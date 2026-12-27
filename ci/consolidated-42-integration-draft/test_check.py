"""Source-only exact actual reconstruction, reversible recipe, conflict negatives."""
import copy,hashlib,json,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import check as c
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def test_actual_frozen_product_map_recipe_and_package_drift(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)/"repo";sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(root)],check=True)
            git=lambda *a:sp.check_output(["git","-C",str(root),*a],timeout=120)
            git("checkout","-q","--detach",c.FREEZE)
            report,patch=c.derive(root,c.FREEZE)
            self.assertEqual(c.bytes_manifest(report),(HERE/"manifest.json").read_bytes())
            self.assertEqual(patch,(HERE/"integration.patch").read_bytes())
            self.assertEqual(report["finalMapSHA256"],c.mapsha(report["finalMap"]))
            self.assertEqual(report["recipeSHA256"],hashlib.sha256(patch).hexdigest())
            self.assertEqual((report["pathCount"],report["changedPaths"],report["unchangedPriorPaths"]),(42,14,28))
            self.assertEqual(set(report["newFiles"]),{c.CHAPTER,c.ROUTE})
            self.assertEqual(len({tuple(o) for o in report["tripleForwardAndReverseOrders"]}),6)
            self.assertEqual(report["recipePostSHA256"],c.EXACT_CHANGED)
            self.assertFalse(report["actualIntegratedCompile"] or report["actualIntegratedUI"] or report["formalMerge"])
            self.assertFalse(git("status","--short","--untracked-files=all"))
            name="e02-e05";entry=root/c.SOURCES[name][0];original=entry.read_bytes();entry.write_bytes(original+b"\n")
            with self.assertRaisesRegex(RuntimeError,"exact frozen package input"):c.module(root,c.FREEZE,name)
            entry.write_bytes(original);self.assertFalse(git("status","--short","--untracked-files=all"))
    def test_unexpected_overlap_and_missing_source_scope_rejected(self):
        # Synthetic membership only; actual source map reconstructed above.
        inputs={name:{} for name in c.GROUPS}
        for n in c.EXACT_CHANGED:
            for name in c.OVERLAPS.get(n,("group39-a",)):inputs[name][n]=b"changed"
        self.assertEqual(len(c.collision_inventory({},inputs)),14)
        bad=copy.deepcopy(inputs);bad["a02"]["DuoReader/LibraryThreshold.swift"]=b"unreviewed"
        with self.assertRaisesRegex(RuntimeError,"unexpected overlap"):c.collision_inventory({},bad)
        bad=copy.deepcopy(inputs);bad["group39-a"].pop(c.CHAPTER)
        with self.assertRaisesRegex(RuntimeError,"changed-path inventory"):c.collision_inventory({},bad)
    def test_reversible_recipe_mode_and_tamper(self):
        before={n:None if n in (c.CHAPTER,c.ROUTE) else b"old\n" for n in c.EXACT_CHANGED}
        after={n:b"new\n" for n in c.EXACT_CHANGED}
        patch=c.make_patch(before,after);c.reverse_recipe(before,after,patch)
        bad=dict(after);bad[c.STAR]=b"wrong\n"
        with self.assertRaisesRegex(RuntimeError,"exact consolidated forward recipe"):c.reverse_recipe(before,bad,patch)
        bad=dict(after);bad[c.KM]=b"missing newline"
        with self.assertRaisesRegex(RuntimeError,"newline"):c.make_patch(before,bad)
if __name__=="__main__":unittest.main()
