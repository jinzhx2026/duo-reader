"""Offline static/source preflight and synthetic OS semantics; NOT a Swift/native test."""
import hashlib, pathlib, re, subprocess as sp, sys, tempfile, unittest, zipfile, io, os, base64
from pathlib import Path
SOURCE=Path(sys.argv.pop(1)).resolve()
BASE="a57f7ebd8e2a68eb06ad920723eb201a8fb225a3"
D=Path(__file__).resolve().parent
HASH="2f630c85f9e405e68a0e163ebaf9c2a61d68271df10541f9c3b1126153e01815"
POST={
"DuoReader/ArchiveFileCheck.swift":"3ef0efb83912ff0f6d561bca55cf38ae7f675434bf4806a59066579961c132e7",
"DuoReader/CollectionStore.swift":"8177de7816bb885d7c3c836f1af654ab8c2ef264e2d3158f6ab11a1ea4def69c",
"DuoReader/PersonalShelf.swift":"c81efd649bb8ae072b12d3f416740c247e23067eee3e7e5ebf5d6e42d9f79f29",
"DuoReaderUITests/DrawerTests.swift":"5b09597bbaacfa6331a6ce3a4d77a9e7acfa372ce986aeaf0508c3cdbdd21935"}
sha=lambda b:hashlib.sha256(b).hexdigest()
class Candidate(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/"repo"
  sp.run(["git","clone","-q","--shared",str(SOURCE),str(cls.repo)],check=True)
  cls.git("checkout","-q","--detach",BASE)
  assert sha((D/"archive-transaction.patch").read_bytes())==HASH
  cls.git("apply","--check","--whitespace=error",str(D/"archive-transaction.patch"))
  cls.git("apply","--whitespace=error",str(D/"archive-transaction.patch"))
  cls.git("diff","--check")
  cls.store=(cls.repo/"DuoReader/CollectionStore.swift").read_text()
  cls.helper=(cls.repo/"DuoReader/ArchiveFileCheck.swift").read_text()
  cls.ui=(cls.repo/"DuoReader/PersonalShelf.swift").read_text()
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @classmethod
 def git(cls,*args):return sp.check_output(["git","-C",str(cls.repo),*args],text=True).rstrip("\n")
 def test_exact_postimages(self):
  for p,h in POST.items():self.assertEqual(sha((self.repo/p).read_bytes()),h)
  actual=self.git("status","--short","--untracked-files=all").splitlines()
  self.assertEqual({x[3:] for x in actual},set(POST))
 def test_async_batch_no_mutation_before_validation(self):
  code=self.store.split("private func recoverVerified",1)[1].split("    func purge",1)[0]
  for term in ("entries.count == ids.count","ids.isDisjoint","Task.detached","Task.checkCancellation()","catalogGeneration == generation","proofs.allSatisfy","ArchiveFileCheck.stillMatches"):
   self.assertIn(term,code)
  self.assertEqual(code.count("change({ $0.recover(ids) })"),1)
  self.assertLess(code.index("proofs.allSatisfy"),code.index("change({ $0.recover(ids) })"))
  self.assertNotIn("removeItem",code)
 def test_ui_and_queue_guards(self):
  self.assertEqual(self.ui.count("Task { await store.recover("),3)
  self.assertIn("guard !busy, !recovering, !pending.isEmpty",self.store)
  self.assertIn("guard !busy, !recovering, index.bin",self.store)
  self.assertIn("guard await recover([digest])",self.store)
  self.assertIn("catalogGeneration = UUID()\n            syncPassages()",self.store)
 def test_duplicate_guards_and_nonoverwrite(self):
  code=self.store.split("let matchesLive",1)[1].split("let fallback",1)[0]
  for term in ("matchesLive.count + matchesBin.count <= 1","ArchiveFileCheck.stillMatches","ArchiveFileCheck.Failure.missing",
               "ArchiveFileCheck.refillMissing","VolumePDF.read","await recoverVerified([id])"):
   self.assertIn(term,code)
  self.assertNotIn("FileManager.default.copyItem",code)
  self.assertIn("Darwin.link(from, to)",self.helper)
  self.assertNotIn("removeItem(at: dest)",self.helper)
  self.assertIn("errno == ENOENT",self.helper)
 def test_fixture_id_matches_actual_bytes(self):
  expected=sha("样本\n仅供楼层定位\n文学2".encode())
  ui=(self.repo/"DuoReaderUITests/DrawerTests.swift").read_text()
  self.assertIn('cycleID: String { "'+expected+'" }',ui)
  self.assertIn('Data((sample.hints + "\\n" + sample.title).utf8)',self.store)
 def test_real_txt_epub_docx_fixture_digest_mutation(self):
  sys.path.insert(0,str(self.repo/"ci/epub-d09"));from build_fixture import build
  txt="落潮时分，白鹭停在石桥尽头。\n木船绕过浅滩，驶向灯塔。\n".encode()
  docx=base64.b64decode((self.repo/"ci/docx-sdk273/Harbor.b64").read_bytes())
  self.assertEqual(sha(txt),"6d97c23a7da31503ece1749e3d25700cfb6f2b945820502de4eda78330412e17")
  self.assertEqual(sha(docx),"8a6e7e279d6d803a0f7868331c584555ce6e117acf2bb7e181f1dbaa28b4cde2")
  for original in (build(),docx):
   altered=bytearray(original);altered[altered.index(b"PK\x01\x02")+12]^=1
   self.assertEqual(len(original),len(altered));self.assertNotEqual(sha(original),sha(altered))
   with zipfile.ZipFile(io.BytesIO(original)) as a,zipfile.ZipFile(io.BytesIO(altered)) as b:
    self.assertIsNone(a.testzip());self.assertIsNone(b.testzip())
    self.assertEqual(a.namelist(),b.namelist())
    for name in a.namelist():self.assertEqual(a.read(name),b.read(name))
 def test_posix_no_overwrite_primitive(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);stage=p/"stage";dest=p/"dest"
   stage.write_bytes(b"accepted");dest.write_bytes(b"corrupt!")
   with self.assertRaises(FileExistsError):os.link(stage,dest)
   self.assertEqual(dest.read_bytes(),b"corrupt!")
   dest.unlink();os.link(stage,dest);stage.unlink()
   self.assertEqual(dest.read_bytes(),b"accepted")
if __name__=="__main__":unittest.main()
