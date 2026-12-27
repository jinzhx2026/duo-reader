"""Exact extraction and source-only disposable stage checks, not Swift execution."""
import sys,tempfile,unittest
from pathlib import Path
import prepare as p
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 def test_exact_region_and_generated_fixture(self):
  facts,raw=p.source(REPO)
  self.assertEqual(facts['regionSHA256'],p.REGION)
  self.assertEqual(facts['generatedSHA256'],p.GENERATED)
  self.assertEqual(p.sha(raw),p.GENERATED)
  s=raw.decode()
  self.assertNotIn('// EXACT_PURGE_REGION',s)
  self.assertIn('typealias UserDefaults = SyntheticDefaults',s)
  self.assertNotIn('Foundation.UserDefaults.standard',s)
  self.assertEqual(s.count('private static func unlinkPurgeLeaf('),1)
  self.assertEqual(s.count('func purge(_ book: OwnedVolume) -> Bool'),1)
  self.assertEqual(s.count('UserDefaults.standard.removeObject(forKey:'),3)
  self.assertIn('if Darwin.unlink(path) == 0 { return true }\n            return errno == ENOENT',s)
  self.assertNotIn('CollectionStore()',s)
  self.assertIn('D04_EXTRACTED_PURGE_REAL_LEAF_SYNTHETIC_ROLLBACK_OK',s)
 def test_fresh_disjoint_stage_only(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();dest=root/'new'
   facts=p.prepare(REPO,dest)
   self.assertEqual({x.name for x in dest.iterdir()},{'PurgeHarness.swift'})
   self.assertEqual(p.sha((dest/'PurgeHarness.swift').read_bytes()),facts['generatedSHA256'])
   with self.assertRaises(ValueError):p.prepare(REPO,dest)
if __name__=='__main__':unittest.main()
