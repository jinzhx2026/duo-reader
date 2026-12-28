"""Only new selected40 overlap and exact map projection tests."""
import sys,types,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1));sys.argv[0]=__file__
m=types.ModuleType('atlas_rebase');exec(compile(Path(__file__).with_name('verify.py').read_bytes(),'verify.py','exec'),m.__dict__)
class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pre,cls.out,cls.d,cls.maps=m.derive(REPO)
    def test_exact_reverse_and_selected_maps(self):
        self.assertEqual(m.sha(self.pre.encode()),m.PRE)
        self.assertEqual(m.sha(self.out.encode()),m.POST)
        self.assertEqual(m.apply(self.out,self.d,True),self.pre)
        for k,v in self.maps.items():
            self.assertEqual(m.mapsha(v),m.NEW_MAP[k]);self.assertEqual(v[m.STAR],m.POST)
    def test_overlap_preserves_observation_and_chooser(self):
        # Exact old changed sections are present byte-for-byte after independent hunk application.
        for p in (m.LOCAL,m.ROUTE):
            for old,new in m.star_patch(m.exact(REPO,m.AUDIT,p)):
                self.assertTrue(new in self.pre and new in self.out, p)
        for token in ('AtlasObservedComparison(', 'AtlasCard.identity(', 'request.resolve(address, in:', 'topicSourceRecheck', 'graph.scopeCaption('):
            self.assertGreater(self.pre.count(token),0);self.assertEqual(self.pre.count(token),self.out.count(token))
    def test_source_and_note_guard_stay_exact(self):
        for token in ('ReadingDestination(address: hit.address, quote: quote)',
                      'editing = Draft(hit: hit, sentence: hit.note.isEmpty ? quote : hit.original,',
                      'citation-\\($0.entries[hit.address.page].location.offset)',
                      'checkedTopic(quote, [hit]) {',
                      'listActions(hit, quote, scope: scopes[hit.address])',
                      'listActions(item.source, item.quote, scope: scopes[item.source.address])'):
            self.assertIn(token,self.out)
        self.assertIn('personal(hit, compact: false)\n                        Divider()\n                        checkedTopic(quote, [hit])',self.out)
        self.assertIn('paired: true',self.out)
        self.assertIn('let scoped = paired && evidence == nil',self.out)
    def test_mutated_or_ambiguous_hunks_reject(self):
        a,b=self.d[0]
        with self.assertRaisesRegex(ValueError,'unique exact'):m.apply(self.pre.replace(a,'') ,self.d)
        with self.assertRaisesRegex(ValueError,'unique exact'):m.apply(self.pre+a,self.d)
        with self.assertRaisesRegex(ValueError,'unique exact'):m.apply(self.out.replace(b,''),self.d,True)
if __name__=='__main__':unittest.main()
