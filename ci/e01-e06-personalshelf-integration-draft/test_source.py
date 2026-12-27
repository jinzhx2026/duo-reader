"""Exact ordered source paths, independent extraction equality and negative gates; no Swift."""
import importlib.util,os,shutil,stat,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import prepare as r
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
BASE="f37a9432078a6ac77e05f75cf5f9d5380f5e9a04"
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=120)
class Tests(unittest.TestCase):
    def test_region_boundary_rejects_overlap_or_hidden_edit(self):
        boundary=r.BOUNDARY;base=b"old prefix\n"+boundary+b"old suffix\n"
        one=b"old prefix\n"+boundary+b"new suffix\n";six=b"new prefix\n"+boundary+b"old suffix\n";merged=b"new prefix\n"+boundary+b"new suffix\n"
        self.assertEqual(r.compose_regions(base,one,six,merged),merged)
        for a,b,c in ((one.replace(b"old prefix",b"wrong"),six,merged),(one,six.replace(b"old suffix",b"wrong"),merged),(one,six,merged+b"hidden"),(one,six,merged+r.BOUNDARY)):
            with self.assertRaises(RuntimeError):r.compose_regions(base,a,b,c)
    def test_private_patch_mask_restored_after_failure(self):
        with tempfile.TemporaryDirectory() as t:
            tree=Path(t).resolve();patch=tree/"invalid.patch";patch.write_text("not a patch")
            original=os.umask(0o077)
            try:
                with self.assertRaises(sp.CalledProcessError):r.apply_private_patch(tree,patch)
                observed=os.umask(0o077)
                self.assertEqual(observed,0o077)
            finally:os.umask(original)
    def test_exact_combined37_source_and_negative_scope(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve()/"repo";sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(root)],check=True)
            git(root,"checkout","-q","--detach",BASE)
            folder=root/r.DIR;folder.mkdir()
            for n in HERE.iterdir():
                if n.is_file():shutil.copy(n,folder/n.name)
            git(root,"add",r.DIR);git(root,"-c","user.name=Offline","-c","user.email=offline@example.invalid","commit","-qm","synthetic independent E01 E06 composition")
            ref=git(root,"rev-parse","HEAD").decode().strip()
            cmd=[sys.executable,"-I","-B",str(folder/"prepare.py")]
            for mode in ("check","prepare","verify"):sp.run([*cmd,mode,"--ref",ref],cwd=root,check=True,timeout=240)
            saved=Path.cwd();os.chdir(root)
            try:
                old,follow,g,expected,filelists=r.load(root,ref)
                initial,final=follow.reconstruct(root,ref)
                self.assertEqual(len(expected),37);self.assertEqual(r.mapsha(expected),r.MAP37)
                self.assertEqual(sum(n.startswith("DuoReader/") for n in expected),36);self.assertEqual(sum(n.startswith("DuoReaderUITests/") for n in expected),1)
                self.assertEqual(len(old.verify_prepared(root,ref,follow,g)),37)
                self.assertEqual(r.sha(final[r.SHELF]),r.POST);self.assertEqual(r.sha(final[r.HELPER]),r.HELPER_SHA)
                self.assertTrue(all(stat.S_IMODE((root/n).stat().st_mode)==0o644 for n in (r.SHELF,r.HELPER)))
                self.assertEqual(final[r.SHELF].count(b"static func annotationTarget("),1);self.assertEqual(final[r.SHELF].count(b"func chapterAvailability("),1)
                self.assertEqual(final[r.SHELF].count(b".onTapGesture(count: 2) { openAnnotation(i) }"),1)
                self.assertEqual(final[r.SHELF].count(b"ChapterSnapshotProvenance.bind("),1)
                # Exact strict parser on synthetic compiler files only, not a Swift claim.
                inter=Path(t)/"derived/Build/Intermediates.noindex"
                for target,prefix in filelists.TARGETS:
                    path=inter/(target+".build/Objects-normal/arm64/actual.SwiftFileList");path.parent.mkdir(parents=True)
                    path.write_bytes(b"\n".join(sorted(filelists.expected(root,set(expected),prefix)))+b"\n")
                strict=filelists.verify(root,set(expected),inter)
                self.assertEqual({k:v["required"] for k,v in strict.items()},{"DuoReader":36,"DuoReaderUITests":1})
                path=inter/"DuoReader.build/Objects-normal/arm64/actual.SwiftFileList";before=path.read_bytes();path.write_bytes(before.replace(b"ChapterSnapshotProvenance.swift",b"ChapterSnapshotProvenance.swift.disabled"))
                with self.assertRaises(RuntimeError):filelists.verify(root,set(expected),inter)
                path.write_bytes(before)
                shelf=root/r.SHELF;before=shelf.read_bytes();shelf.write_bytes(before+b"\n")
                with self.assertRaises(RuntimeError):old.verify_prepared(root,ref,follow,g)
                shelf.write_bytes(before)
                helper=root/r.HELPER;before=helper.read_bytes();helper.unlink()
                with self.assertRaises(RuntimeError):old.verify_prepared(root,ref,follow,g)
                helper.write_bytes(before);helper.chmod(0o644)
                inp=root/r.P01;before=inp.read_bytes();inp.write_bytes(before+b"\n")
                with self.assertRaises(RuntimeError):r.load(root,ref)
                inp.write_bytes(before)
                self.assertEqual(len(old.verify_prepared(root,ref,follow,g)),37)
            finally:os.chdir(saved)
if __name__=="__main__":unittest.main()
