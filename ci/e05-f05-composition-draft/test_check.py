"""Actual independent source patch commutation, new host closure and negatives."""
import json,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import check as c
ROOT=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.m,cls.initial,cls.final,cls.host,cls.fixture=c.load(ROOT,REF)
 def test_exact_composed38_and_actual_host_closure(self):
  m=self.m;self.assertEqual(len(self.final),38);self.assertEqual(c.hashes(self.final),m['newMap'])
  self.assertEqual({n for n,h in m['newMap'].items() if m['previousMap'].get(n)!=h},set(c.PRODUCT))
  self.assertEqual(c.sha(self.final[c.CHECK]),c.CHECK_SHA)
  self.assertEqual(c.hashes(self.host),m['host']);self.assertEqual(set(self.host),set(c.HOST))
  self.assertIn(b'-> TurnPickup',self.host['DuoReader/ReadingWindow.swift']);self.assertIn(b'struct TurnPickup {',self.host['DuoReader/ReaderLayout.swift'])
  self.assertIn(b'partialRoute.resolve(unseen, in: wholeTopic, root: nil) == nil',self.fixture)
  self.assertIn(b'wholeRoute.resolve(unseen, in: partTopic, root: nil) == nil',self.fixture)
  self.assertIn(c.MARKER.encode(),self.fixture)
 def test_actual_independent_hunks_and_exact_reversal(self):
  m=self.m;out=self.final[c.STAR];patch=c.reviewed(ROOT,REF,c.DIR+'/composition.patch',m['patchSHA'])
  # Read exact original StarAtlas/KnowledgeMap by reversing the tested
  # union, then independently apply both historical patch files again.
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);(root/'DuoReader').mkdir()
   for n in c.PRODUCT:p=root/n;p.write_bytes(self.final[n]);p.chmod(0o644)
   pf=Path(d).parent/(Path(d).name+'-patch');pf.write_bytes(patch)
   try:c.git(root,'apply','--reverse','--check',str(pf));c.git(root,'apply','--reverse',str(pf))
   finally:pf.unlink()
   before={n:(root/n).read_bytes() for n in (c.STAR,c.KNOW)}
  self.assertEqual(c.hashes(before),m['pre'])
  e=c.reviewed(ROOT,REF,c.E+'/scope-caption.patch',m['inputs'][c.E+'/scope-caption.patch'])
  f=c.reviewed(ROOT,REF,c.F+'/topic-source.patch',m['inputs'][c.F+'/topic-source.patch'])
  e_only=c.apply_chain(before,[(e,(c.STAR,c.KNOW),m['e05Intermediate'])])
  f_only=c.apply_chain(before,[(f,(c.STAR,),m['f05Intermediate'])])
  c.semantics(before,{n:self.final[n] for n in c.PRODUCT},e_only,f_only)
  for changed in (out.replace(b'KnowledgeMap.offersWholeBook(sources)',b'true',1),out.replace(b'offset = next',b'offset = 0',1),out.replace(b'.id(topicSourceRecheck)',b'.id("fake")',1)):
   with self.assertRaises(RuntimeError):c.semantics(before,{c.STAR:changed,c.KNOW:self.final[c.KNOW],c.HELPER:self.final[c.HELPER]},e_only,f_only)
  with self.assertRaises(RuntimeError):c.apply_chain(before,[(patch,(c.STAR,c.KNOW),m['post'])])
  with self.assertRaises(RuntimeError):c.load(ROOT,REF[:8])
 def test_cli_exact_output_and_existing_sources_not_modified(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)/'out';report=c.prepare(ROOT,REF,out)
   self.assertEqual(report['mapSHA'],self.m['newMapSHA']);self.assertEqual(set(report['changed']),set(c.PRODUCT))
   self.assertEqual({str(p.relative_to(out)) for p in out.rglob('*') if p.is_file()},set(c.PRODUCT)|{'manifest.json'})
   for n in c.PRODUCT:self.assertEqual((out/n).read_bytes(),self.final[n])
   with self.assertRaises(RuntimeError):c.prepare(ROOT,REF,out)
  self.assertEqual(c.git(ROOT,'show',REF+':'+c.STAR),(ROOT/c.STAR).read_bytes())
  self.assertFalse((ROOT/c.HELPER).exists())
 @unittest.skipUnless(shutil.which('swiftc'),'actual Swift host compiler unavailable')
 def test_actual_new_composition_swift_host(self):
  self.assertEqual(c.swift_host(ROOT,REF,shutil.which('swiftc')),c.MARKER)
if __name__=='__main__':unittest.main()
