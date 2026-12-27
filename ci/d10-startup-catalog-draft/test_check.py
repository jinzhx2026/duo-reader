"""Actual frozen source preparation and synthetic fixture negative checks, no native."""
import copy,os,sys,tempfile,unittest
from pathlib import Path
import fixture as f,prepare as p,seed
REPO=Path(sys.argv.pop(1)).resolve();REF=p.git(REPO,'rev-parse','HEAD').decode().strip()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.t=tempfile.TemporaryDirectory();cls.out=Path(cls.t.name)/'build';cls.result=p.prepare(REPO,REF,cls.out)
 @classmethod
 def tearDownClass(cls):cls.t.cleanup()
 def test_exact_source(self):
  self.assertEqual(len(self.result['changed']),37);self.assertEqual(self.result['changed'][p.TEST],p.TEST_SHA)
  raw=(self.out/p.TEST).read_text();self.assertIn('app.launchArguments = []',raw);self.assertNotIn('UserDefaults',raw);self.assertNotIn('fiveRackTest',raw)
  for stage in sum(f.STAGES.values(),()):self.assertEqual(raw.count('checkpoint("'+stage+'")'),1)
  for case in p.CASES.values():self.assertIn('func '+case.split('/')[-1]+'()',raw)
  self.assertIn('guard ArchiveRecoveryPlan.validHistory(decoded)',(self.out/'DuoReader/CollectionStore.swift').read_text())
  self.assertIn('guard ArchiveRecoveryPlan.validHistory(next)',(self.out/'DuoReader/CollectionStore.swift').read_text())
 def test_malformed_raw_unchanged(self):
  want=f.files('malformed');rows={s:dict(want) for s in f.STAGES['malformed']};f.verify_sequence('malformed',rows)
  repaired=copy.deepcopy(f.manifest('malformed'));repaired['volumes']=[];repaired['removed']=[]
  for stage in f.STAGES['malformed']:
   bad=copy.deepcopy(rows);bad[stage]['index.json']=f.canonical(repaired)
   with self.assertRaises(ValueError):f.verify_sequence('malformed',bad)
 def test_healthy_atomic_failure_and_retry(self):
  want=f.files('healthy');rows={s:dict(want) for s in f.STAGES['healthy']}
  for s in f.STAGES['healthy'][2:]:rows[s]['index.json']=f.canonical(f.normal_manifest('healthy'))
  f.verify_sequence('healthy',rows)
  bad=copy.deepcopy(rows);bad['healthy-batch-rejected']['index.json']=f.canonical(f.normal_manifest('healthy'))
  with self.assertRaises(ValueError):f.verify_sequence('healthy',bad)
  bad=copy.deepcopy(rows);bad['healthy-relaunched']['index.json']+=b'\n'
  with self.assertRaises(ValueError):f.verify_sequence('healthy',bad)
  bad=copy.deepcopy(rows);bad['healthy-individual-retry'][f.book('missing')['file']]=f.TEXT['missing']
  with self.assertRaises(ValueError):f.verify_sequence('healthy',bad)
 def test_exclusive_seed_primitive(self):
  with tempfile.TemporaryDirectory() as t:
   c=Path(t).resolve();self.assertEqual(seed.write_fixture(c,'malformed'),f.files('malformed'))
   with self.assertRaises(FileExistsError):seed.write_fixture(c,'healthy')
   self.assertEqual(f.capture(c,'malformed','malformed-launched'),f.files('malformed'))
  with tempfile.TemporaryDirectory() as t:
   c=Path(t).resolve();other=c/'other';other.mkdir();(c/'Library').symlink_to(other,target_is_directory=True)
   with self.assertRaises(OSError):seed.write_fixture(c,'healthy')
   self.assertEqual(list(other.iterdir()),[])
 def test_read_only_capture_safety(self):
  with tempfile.TemporaryDirectory() as t:
   c=Path(t).resolve();root=c/'Library/Application Support/Collection';root.mkdir(parents=True)
   for n,b in f.files('healthy').items():(root/n).write_bytes(b)
   expected=f.files('healthy');self.assertEqual(f.capture(c,'healthy','healthy-launched'),expected)
   x=root/f.book('healthy')['file'];x.unlink();x.symlink_to(root/'index.json')
   with self.assertRaises(ValueError):f.capture(c,'healthy','healthy-launched')
   x.unlink();x.write_bytes(expected[x.name]);(root/f.book('missing')['file']).write_bytes(f.TEXT['missing'])
   with self.assertRaises(ValueError):f.capture(c,'healthy','healthy-launched')
if __name__=='__main__':unittest.main()
