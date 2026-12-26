import hashlib, json, os, shutil, subprocess as sp, sys, tempfile, unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
REPO=Path(sys.argv.pop(1)).resolve()
BASE="e3f0872bf09d988410641219b8a4d01973b7eb23"
DIR="ci/d07-url-followup"
def git(root,*a):return sp.check_output(["git","-C",str(root),*a],timeout=60)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(REPO),str(cls.root)],check=True)
        git(cls.root,"checkout","-q","--detach",BASE)
        dest=cls.root/DIR;dest.mkdir()
        for n in ("admission-key.patch","DownloadIdentityChecks.swift","followup.py","build_wiring.py","pins.json"):shutil.copyfile(HERE/n,dest/n)
        git(cls.root,"add",DIR);git(cls.root,"-c","user.name=test","-c","user.email=test@example.invalid","commit","-qm","Synthetic local D07 identity followup")
        cls.parent=git(cls.root,"rev-parse","HEAD").decode().strip()
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_exact_parent_generator(self):
        out=Path(self.tmp.name)/"out"
        cmd=[sys.executable,"-I","-B",str(self.root/DIR/"build_wiring.py"),"--parent",self.parent,"--out",str(out)]
        sp.run(cmd,cwd=self.root,check=True)
        files=[p for p in out.rglob("*") if p.is_file()];self.assertEqual(len(files),1)
        s=files[0].read_text()
        for x in ("github.event.before == '"+self.parent+"'","runs-on: xcode-27","group: duo-d09-root-273","--depth=256","SECOND_BATCH_D07_IDENTITY_AND_STRICT_COMPILE_ONLY OK","PRIOR_D07_PERMIT_RUN 51972860854 FIXTURE_EQUALITY_FAILED","D07_STAGE_IDENTITY_(RAW_EQUAL|REPRESENTATION_MISMATCH)","actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9","diagnostics.age"):
            self.assertIn(x,s)
        self.assertNotIn("D07_STAGE_URL_RAW_EQUAL",s)
        body=s.split("        run: |\n",1)[1].split("      - name: Transfer",1)[0]
        sp.run(["bash","-n"],input="\n".join(x[10:] for x in body.splitlines())+"\n",text=True,check=True)
        self.assertNotEqual(sp.run(cmd,cwd=self.root,capture_output=True).returncode,0)
    def test_layered_prepare_and_original_validation_unchanged(self):
        cmd=[sys.executable,"-I","-B",str(self.root/DIR/"followup.py")]
        sp.run([*cmd,"check","--ref",self.parent],cwd=self.root,check=True)
        sp.run([*cmd,"prepare","--ref",self.parent],cwd=self.root,check=True)
        try:
            m=json.loads((self.root/"ci/second-batch-compile-draft/manifest.json").read_text());pins=json.loads((HERE/"pins.json").read_text())
            final={**m["final"],**pins["post"]};self.assertEqual(len(final),30)
            for f,h in final.items():self.assertEqual(hashlib.sha256((self.root/f).read_bytes()).hexdigest(),h)
            c=(self.root/"DuoReader/CollectionStore.swift").read_text();s=(self.root/"DuoReader/SourcePolicy.swift").read_text()
            self.assertIn("let (url, source, key) = pending.removeFirst()",c)
            self.assertIn("defer { active.remove(key); busy = false; drain() }",c)
            self.assertIn("pending.append((url, source, key))",c)
            self.assertIn("absolute.deletingLastPathComponent().standardizedFileURL.resolvingSymlinksInPath().path.utf8",s)
            self.assertIn("leaf = Data(absolute.lastPathComponent.utf8)",s)
            self.assertIn("try FileManager.default.moveItem(at: staged, to: target)\n                enqueue(target, source: source)",c)
            fixture=(HERE/"DownloadIdentityChecks.swift").read_text()
            for text in ("after.count == 1","values.isRegularFile == true && values.isSymbolicLink == false","actualPath.utf8.elementsEqual(expectedPath.utf8)","adev == bdev && aino == bino","listedBytes == bytes","IncomingAdmissionKey(leafAlias) != key","IncomingAdmissionKey(hardlink) != key","active.remove(key) != nil"):
                self.assertIn(text,fixture)
            self.assertNotIn("precondition(after == [target])",fixture)
        finally:
            git(self.root,"reset","--hard",self.parent);git(self.root,"clean","-fd","--","DuoReader","DuoReaderUITests")
    def test_synthetic_parent_alias_leaf_distinct_filesystem_model(self):
        # This is POSIX/Python only, not proof of Swift Foundation URL behavior.
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);real=root/"real";real.mkdir();alias=root/"alias";alias.symlink_to(real,target_is_directory=True)
            target=real/"fixture.epub";target.write_bytes(b"PK\x03\x04\x00")
            leaf=real/"leaf.epub";leaf.symlink_to(target)
            hard=real/"hard.epub";os.link(target,hard)
            def key(p):return (os.fsencode(p.parent.resolve()),os.fsencode(p.name))
            self.assertEqual(key(target),key(alias/target.name))
            self.assertNotEqual(key(target),key(leaf));self.assertNotEqual(key(target),key(hard))
            self.assertEqual(os.stat(target).st_ino,os.stat(hard).st_ino)
            self.assertNotEqual(key(real/"café.epub"),key(real/"cafe\u0301.epub"))
if __name__=="__main__":unittest.main()
