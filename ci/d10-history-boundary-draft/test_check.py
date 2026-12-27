"""Static actual-source checks and synthetic catalog rows; no Swift/native."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
import check as c
REPO=Path(sys.argv.pop(1)).resolve();REF=c.git(REPO,'rev-parse','HEAD').decode().strip()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cwd=Path.cwd();paths=sys.path[:]
  cls.old,cls.new,cls.plan,cls.m,cls.r=c.reconstruct(REPO,REF)
  if Path.cwd()!=cwd or sys.path!=paths:raise AssertionError("caller cwd/import scope changed")
 def test_exact_one_path_two_maps(self):
  self.assertEqual(c.sha(self.old),c.OLD);self.assertEqual(c.sha(self.new),c.NEW)
  self.assertEqual(len(self.m),36);self.assertEqual(len(self.r),42);self.assertEqual(self.m[c.PATH],self.r[c.PATH]);self.assertEqual(self.m[c.PLAN],c.PLAN_SHA);self.assertTrue(c.guard_contract(self.old,self.new,self.plan))
 def test_source_order_counterexamples(self):
  for bad in (self.old,self.new.replace(b'guard ArchiveRecoveryPlan.validHistory(decoded) else',b'guard true else',1),self.new.replace(b'guard ArchiveRecoveryPlan.validHistory(index) else',b'guard true else',1),self.new.replace(b'guard ArchiveRecoveryPlan.validHistory(next) else',b'guard true else',1)):
   with self.assertRaises(ValueError):c.guard_contract(self.old,bad,self.plan)
 def test_model_counterexamples(self):
  # Independently mirror the exact existing Swift predicate; explicitly not Swift.
  def valid(v):
   live=[b['id'] for b in v['volumes']];arch=[e['book']['id'] for e in (v.get('removed') or [])]
   return len(set(live))==len(live) and len(set(arch))==len(arch) and set(live).isdisjoint(arch)
  a={'id':'a'*64};b={'id':'b'*64};healthy={'volumes':[a],'removed':[{'book':b}]}
  for change in ('duplicate-live','duplicate-bin','overlap'):
   bad=copy.deepcopy(healthy)
   if change=='duplicate-live':bad['volumes'].append(a)
   elif change=='duplicate-bin':bad['removed'].append({'book':b})
   else:bad['volumes'].append(b)
   with tempfile.TemporaryDirectory() as t:
    manifest=Path(t)/'index.json';raw=json.dumps(bad).encode();manifest.write_bytes(raw)
    self.assertFalse(valid(json.loads(manifest.read_bytes())))
    self.assertEqual(manifest.read_bytes(),raw)
   self.assertTrue(valid(healthy))
  self.assertTrue(valid({'volumes':[],'removed':None}));self.assertTrue(valid({'volumes':[]}))
if __name__=='__main__':unittest.main()
