"""Offline candidate exact source/patch/OS fixture assertions, not Swift execution."""
import hashlib,subprocess as sp,sys,tempfile,unittest,zipfile,io,runpy
from pathlib import Path
REPO=Path(sys.argv.pop(1)).resolve();D=Path(__file__).resolve().parent
BASE="a57f7ebd8e2a68eb06ad920723eb201a8fb225a3"
PRIOR="2f630c85f9e405e68a0e163ebaf9c2a61d68271df10541f9c3b1126153e01815"
PATCH="b1dad5f98549829092706007fe98397160f2e87d22035313bff5c318e2411b4d"
POST={"DuoReader/ArchiveRecoveryPlan.swift":"e7eb4bba593b66d440fd4dd7ea153756126852410b93e208d46eb638270cc43f",
      "DuoReader/CollectionStore.swift":"da289e27d296b49c819cf2e617f30593a5001e723c9e00aa56db036751548ad4",
      "DuoReader/ArchiveFileCheck.swift":"da16708792f6deaa9a0f917ca13d86b0f911ea8850e9bb34274e5c304f75fbbd"}
sha=lambda raw:hashlib.sha256(raw).hexdigest()
class Offline(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/"repo"
  sp.run(["git","clone","-q","--shared",str(REPO),str(cls.repo)],check=True)
  cls.git("checkout","-q","--detach",BASE)
  prior=REPO/"ci/archive-transaction-draft/archive-transaction.patch";patch=D/"archive-recovery-followup.patch"
  assert sha(prior.read_bytes())==PRIOR and sha(patch.read_bytes())==PATCH
  cls.git("apply","--check","--whitespace=error",str(prior));cls.git("apply","--whitespace=error",str(prior))
  cls.git("add","DuoReader/ArchiveFileCheck.swift","DuoReader/CollectionStore.swift","DuoReader/PersonalShelf.swift","DuoReaderUITests/DrawerTests.swift")
  cls.before={p:(cls.repo/p).read_bytes() for p in POST if (cls.repo/p).exists()}
  cls.git("apply","--check","--whitespace=error",str(patch));cls.git("apply","--whitespace=error",str(patch))
  cls.git("add","-N","DuoReader/ArchiveRecoveryPlan.swift");cls.git("diff","--check")
  cls.plan=(cls.repo/"DuoReader/ArchiveRecoveryPlan.swift").read_text()
  cls.store=(cls.repo/"DuoReader/CollectionStore.swift").read_text()
  cls.file=(cls.repo/"DuoReader/ArchiveFileCheck.swift").read_text()
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @classmethod
 def git(cls,*args):return sp.check_output(["git","-C",str(cls.repo),*args],text=True).rstrip("\n")
 def test_exact_patch_and_scope(self):
  self.assertEqual(set(self.git("diff","--name-only").splitlines()),set(POST))
  for path,digest in POST.items():self.assertEqual(sha((self.repo/path).read_bytes()),digest)
 def test_model_unchanged(self):
  self.assertEqual(self.store.split("@MainActor",1)[0],self.before["DuoReader/CollectionStore.swift"].decode().split("@MainActor",1)[0])
  self.assertNotIn("SourcePolicy",self.git("diff","--name-only"))
 def test_archive_exact_selection(self):
  self.assertIn("ArchiveRecoveryPlan.canArchive(ids, in: index)",self.store)
  self.assertIn("ids.isSubset(of: Set(index.volumes.map(\\.id)))",self.plan)
  for x in ("liveSet.count == live.count","binSet.count == archived.count","liveSet.isDisjoint(with: binSet)"):self.assertIn(x,self.plan)
 def test_actual_recover_path_and_single_publication(self):
  r=self.store.split("private func recoverVerified",1)[1].split("    func purge",1)[0]
  for x in ("ArchiveRecoveryPlan(ids, in: index","let inputs = plan.originals","Task.detached","Task.checkCancellation()","plan.commit(current: index","publish: { candidate in change { $0 = candidate } }"):self.assertIn(x,r)
  self.assertEqual(r.count("change { $0 = candidate }"),1)
  self.assertNotIn("removeItem",r)
  self.assertIn("try JSONEncoder().encode(next).write(to: manifest, options: .atomic)\n            let previous = index",self.store)
 def test_plan_complete_witness(self):
  for x in ("!Task.isCancelled","Stamp(current) == stamp","generation == self.generation","zip(proofs, entries)","pair.0.id == pair.1.book.id","pair.0.file == pair.1.book.file","ArchiveFileCheck.stillMatches","candidate.volumes.count == current.volumes.count + ids.count","archived.subtracting(ids)"):self.assertIn(x,self.plan)
  self.assertEqual(self.plan.count("publish(candidate)"),1)
  self.assertLess(self.plan.index("Self.validHistory(candidate)"),self.plan.index("publish(candidate)"))
 def test_staged_duplicate_identity(self):
  self.assertEqual(self.store.count("ArchiveRecoveryPlan.acceptsDuplicate("),2)
  self.assertEqual(self.store.count("ArchiveFileCheck.verifyIncoming("),2)
  self.assertIn("recoverVerified([id], incoming: (url, staged))",self.store)
  self.assertIn("ArchiveFileCheck.stillMatchesIncoming(url, proof: proof)",self.plan)
  self.assertIn("book.file == id + \".\" + ext",self.plan)
  self.assertIn("return try verifyURL(incoming, id: id, file: file)",self.file)
  self.assertIn("Darwin.open(path, O_RDONLY | O_NOFOLLOW",self.file)
  self.assertIn("Darwin.link(from, to)",self.file)
  self.assertNotIn("removeItem(at: dest)",self.file)
 def test_valid_same_length_epub_mutation(self):
  raw=runpy.run_path(str(REPO/"ci/epub-d09/build_fixture.py"))["build"]()
  changed=bytearray(raw);changed[changed.index(b"PK\x01\x02")+12]^=1
  self.assertEqual(len(raw),len(changed));self.assertNotEqual(sha(raw),sha(changed))
  with zipfile.ZipFile(io.BytesIO(raw)) as a,zipfile.ZipFile(io.BytesIO(changed)) as b:
   self.assertIsNone(a.testzip());self.assertIsNone(b.testzip());self.assertEqual(a.namelist(),b.namelist())
   for name in a.namelist():self.assertEqual(a.read(name),b.read(name))
 def test_host_cases_and_script_syntax(self):
  s=(D/"ArchivePlanChecks.swift").read_text()
  for x in ("stale generation","uncounted catalog mutation","swapped proofs","duplicate proof","unrelated duplicate bin","live/bin overlap","same-length valid EPUB change","healthy individual","exact duplicate refill","manifest publication failure","cancelled commit","stale incoming must not restore","deleted group fallback","durable publication","repeat restore refused"):self.assertIn(x,s)
  sp.run(["bash","-n",str(D/"run_host.sh")],check=True)
if __name__=="__main__":unittest.main()
