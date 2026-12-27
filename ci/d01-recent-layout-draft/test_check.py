"""Exact actual 36-path reconstruction + deterministic width policy arithmetic."""
import math,sys,subprocess as sp,tempfile,unittest
from pathlib import Path
import check as c
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.m,cls.initial,cls.final,cls.source=c.load(REPO,REF)
    def test_actual_ordered_36_source_and_pure_swift_extraction(self):
        m=self.m;n=m['product']
        self.assertEqual(len(self.final),36);self.assertEqual({p:c.sha(b) for p,b in self.final.items()},m['newMap'])
        self.assertEqual({p for p in m['newMap'] if m['newMap'][p]!=m['previousMap'][p]},{n})
        self.assertEqual(c.sha(self.final['DuoReader/CollectionStore.swift']),m['storeSHA'])
        self.assertIn(b'collection.racks.count > 4 && visibleBooks.count >= 3',self.source)
        self.assertNotIn(b'collection.racks.count > 4 && recentBooks.count >= 3',self.source)
        self.assertIn(b'let books = recent.isEmpty ? Array(sampleBooks.prefix(4)) : recent',self.source)
        self.assertIn(b'if result.count == 4 { break }',self.source)
        self.assertIn(b'for key in history where seen.insert(key).inserted',self.source)
        self.assertIn(b'158 + 4 * first.width <= w',self.source)
        self.assertIn(b'D01_VISIBLE_FALLBACK_WIDTH_OK',self.source)
    def test_policy_arithmetic_fallback_only(self):
        # This models the exact three extracted expressions and fixed layout
        # budget, not actual SwiftUI intrinsic measurement. Every actual
        # nonempty history count is unchanged in both branch variants.
        def plan(rack,visible,recent,selected,width,after):
            multi=not selected and rack>4 and (visible if after else recent)>=3
            compact=multi or (not selected and rack<=4 and visible>=3)
            card=max(48,min(104,math.floor((width-158)/visible))) if multi else max(60,min(104,math.floor((width-88)/4)))
            return multi,compact,card
        for width in range(350,961):
            old=plan(5,4,0,False,width,False);new=plan(5,4,0,False,width,True)
            self.assertFalse(old[0]);self.assertTrue(new[0]);self.assertTrue(new[1])
            self.assertLessEqual(158+4*new[2],width)
            for n in range(1,5):
                for racks in (4,5,8,20):
                    for selected in (True,False):
                        self.assertEqual(plan(racks,n,n,selected,width,False),plan(racks,n,n,selected,width,True))
            self.assertEqual(plan(4,4,0,False,width,False),plan(4,4,0,False,width,True))
            self.assertEqual(plan(5,4,0,True,width,False),plan(5,4,0,True,width,True))
        self.assertEqual(plan(5,4,0,False,402,True),(True,True,61))
        self.assertEqual(plan(5,4,0,False,466,True),(True,True,77))
        # Narrower viewports remain horizontally scrollable; the old policy's
        # minimum width is deliberately not reduced for this narrow fix.
        self.assertEqual(plan(5,4,0,False,340,True)[2],48)
    def test_exact_postimages_and_input_negatives(self):
        library=self.final[self.m['product']].decode();store=self.final['DuoReader/CollectionStore.swift'].decode()
        for bad in (library.replace('visibleBooks.count >= 3','recentBooks.count >= 3',1),library.replace('floor((width - 158)','floor((width - 180)',1),library.replace('if let section {','if let section { /* changed */',1)):
            # The last occurrence may be before the extraction area; choose exact source helper boundary.
            if '/* changed */' in bad and '/* changed */' not in bad[bad.index('    private var visibleBooks:'):bad.index('    private func zoneButton(')]:
                bad=library.replace('let recent = recentBooks','let recent = Array(recentBooks.prefix(2))',1)
            with self.assertRaises(RuntimeError):c.extract(bad,store,self.m)
        with self.assertRaises(RuntimeError):c.extract(library,store.replace('if result.count == 4','if result.count == 5',1),self.m)
        with self.assertRaises(RuntimeError):c.load(REPO,REF[:8])
    def test_fixture_cli_actual_source_output(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'fixture.swift'
            run=sp.run([sys.executable,'-I','-B',str(REPO/c.DIR/'check.py'),'--repo',str(REPO),'--ref',REF,'--out',str(path)],check=True,text=True,capture_output=True,timeout=180)
            self.assertIn('D01_VISIBLE_FALLBACK_SOURCE_ONLY_OK',run.stdout)
            self.assertEqual(path.read_bytes(),self.source)
if __name__=='__main__':unittest.main()
