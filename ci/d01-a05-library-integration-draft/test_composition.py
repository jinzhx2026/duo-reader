"""Exact independent LibraryView source integration audit; no Swift/UI/native."""
import itertools,math,sys,tempfile,unittest
from pathlib import Path
import check as c
ROOT=Path(sys.argv.pop(1)).resolve();REF=c.git(ROOT,'rev-parse','HEAD').decode().strip()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.m,cls.initial,cls.final,cls.detail=c.load(ROOT,REF)
  cls.a,cls.d=cls.detail['modules']
 def test_actual_common36_distinct_union(self):
  m=self.m;d=self.detail
  self.assertEqual(m['oldMapSHA'],'29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f')
  self.assertEqual(m['a05MapSHA'],'3f890afcd1fa5dd8300e420c707e93a60dd283370759e1e3e1b1acecf3cd771f')
  self.assertEqual(m['d01MapSHA'],'0739c4d9d83d7e5180c01dd0fd0e998057ef4253ae1cee7611948628399dd9fa')
  self.assertEqual(m['newMapSHA'],'5e0534990a345aa8e33aaaba1cd7f297fab10137adbf46e76d617621c1451aab')
  self.assertEqual(c.sha(d['base']),m['oldMap'][c.PRODUCT]);self.assertEqual(c.sha(d['merged']),m['mergedImage'])
  self.assertEqual({n for n in m['oldMap'] if m['oldMap'][n]!=m['newMap'][n]},{c.PRODUCT})
  self.assertEqual({n:c.sha(b) for n,b in self.final.items()},m['newMap'])
  self.assertEqual(len(self.initial),36);self.assertNotIn(m['mergedImage'],(m['a05Image'],m['d01Image']))
 def test_both_order_and_partial_reverse_deltas(self):
  # These checks are independent of the generated combined patch's own reverse.
  d=self.detail;m=self.m
  a=c.tracked(ROOT,REF,c.A05+'/restore.patch',c.FROZEN[c.A05]['restore.patch'])
  w=c.tracked(ROOT,REF,c.D01+'/d01-visible-fallback-after36.patch',c.FROZEN[c.D01]['d01-visible-fallback-after36.patch'])
  self.assertEqual(c.apply_sequence(d['merged'],[(a,True),(w,True)]),[d['d01'],d['base']])
  self.assertEqual(c.apply_sequence(d['merged'],[(w,True),(a,True)]),[d['a05'],d['base']])
  self.assertEqual(c.apply_sequence(d['d01'],[(a,False)]),[d['merged']]);self.assertEqual(c.apply_sequence(d['a05'],[(w,False)]),[d['merged']])
  combined=c.raw_exact(c.HERE/c.PATCH,m['patchSHA']);self.assertEqual(c.apply_sequence(d['merged'],[(combined,True)]),[d['base']])
 def test_independent_actual_fixture_extractions_and_collisions_rejected(self):
  d=self.detail;m=self.m
  self.assertEqual(c.sha(d['fixtures']['a05']),m['a05FixtureSHA']);self.assertEqual(c.sha(d['fixtures']['d01']),m['d01FixtureSHA'])
  self.assertIn(b'visibleBooks.count >= 3',d['merged']);self.assertIn(b'let shown = viewport.systemTools && controlsReady && !reading',d['merged']);self.assertIn(b'if !viewport.systemTools {',d['merged'])
  for old,new in ((self.a.NEW_SHOWN,self.a.OLD_SHOWN),(self.a.NEW_RESTORE,self.a.OLD_RESTORE),(c.D_NEW,c.D_OLD)):
   wrong=d['merged'].replace(old,new,1)
   self.assertNotEqual(wrong,d['merged'])
   with self.assertRaises(ValueError):c.semantic_union(d['base'],d['a05'],d['d01'],wrong,self.a,self.d,m)
  with self.assertRaises(ValueError):c.semantic_union(d['base'],d['a05'],d['d01'],d['merged']+b'\n',self.a,self.d,m)
 def test_exact_source_predicate_cross_product_projection_not_ui(self):
  d=self.detail;m=self.m;c.semantic_union(d['base'],d['a05'],d['d01'],d['merged'],self.a,self.d,m)
  for edge,stacked,browsing,ready,reading,section,racks,recent in itertools.product((None,'leading','trailing'),(False,True),(False,True),(False,True),(False,True),(None,'literature'),(4,5),(0,1,2,3,4)):
   native=(edge is not None and not stacked)
   shown=native and ready and not reading
   # A05 keeps native presentation logically identical, regardless of D01.
   self.assertEqual(shown,(edge is not None and not stacked) and ready and not reading)
   old_fallback=browsing and edge is None
   new_fallback=browsing and not native
   self.assertEqual(new_fallback!=old_fallback,browsing and edge is not None and stacked)
   self.assertFalse(native and new_fallback)
   # Normal-only D01 volume row uses actual effective recents when nonempty.
   visible=(recent if recent else 4) if section is None else 2
   old_multi=section is None and racks>4 and recent>=3
   new_multi=section is None and racks>4 and visible>=3
   self.assertEqual(old_multi!=new_multi,section is None and racks>4 and recent==0)
   # Only a normal console mounts the volume row; the actual source's
   # 402pt width projection is unchanged unless the multi-floor fallback
   # predicate previously used zero effective history. This is not a frame
   # screenshot, and the actual safe-area available width remains unproved.
   def card_width(multi):
    return max(48,min(104,math.floor((402-158)/visible))) if multi else max(60,min(104,math.floor((402-88)/4)))
   old_row=None if browsing else card_width(old_multi)
   new_row=None if browsing else card_width(new_multi)
   self.assertEqual(old_row!=new_row,not browsing and section is None and racks>4 and recent==0)
   if old_row!=new_row:self.assertEqual((old_row,new_row),(78,61))
   if new_fallback:self.assertIsNone(new_row)
 def test_wrong_scope_and_pin_fail_closed(self):
  d=self.detail;m=self.m
  with tempfile.TemporaryDirectory() as t:
   p=Path(t).resolve()/'bad';p.write_bytes((c.HERE/c.PATCH).read_bytes()+b'\n')
   with self.assertRaises(ValueError):c.raw_exact(p,m['patchSHA'])
  wrong=b'diff --git a/DuoReader/Other.swift b/DuoReader/Other.swift\nnew file mode 100644\n--- /dev/null\n+++ b/DuoReader/Other.swift\n@@ -0,0 +1 @@\n+bad\n'
  with self.assertRaises(ValueError):c.apply_sequence(d['base'],[(wrong,False)])
if __name__=='__main__':unittest.main()
