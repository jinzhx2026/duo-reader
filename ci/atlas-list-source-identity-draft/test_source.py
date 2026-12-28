"""Actual exact source and synthetic action identity, not SwiftUI execution."""
import itertools,sys,unittest
from pathlib import Path
import verify as v
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
    def test_exact_source_and_unchanged_routes(self):
        old=v.base(REPO);new=v.transform(old)
        self.assertEqual(v.sha(new.encode()),v.POST)
        a='private func pairedSources';b='private func pairedActionLabel'
        self.assertEqual(old[old.index(a):old.index(b)],new[new.index(a):new.index(b)])
        a='private func pairedActionID';b='private func actions'
        self.assertTrue(new[new.index(a):].startswith(old[old.index(a):old.index(b)]))
        self.assertEqual(new.count('ReadingDestination(address: hit.address, quote: quote)'),1)
        self.assertIn('editing = Draft(hit: hit, sentence: hit.note.isEmpty ? quote : hit.original,',new)
        self.assertIn('citation-\\($0.entries[hit.address.page].location.offset)',new)
        self.assertIn('scoped ? pairedActionID(hit.address, verb: "open") : "source-\\(hit.address.page + 1)"',new)
        self.assertIn('personal(hit, compact: false)\n                        Divider()\n                        checkedTopic(quote, [hit]) {',new)
        self.assertIn('listActionScopes(graph.notes.map(\\.address))',new)
        self.assertIn('listActionScopes(graph.takeaways.map(\\.source.address))',new)
        self.assertIn('if evidence != nil {\n            actions(hit, quote)',new)
        self.assertIn('else if scope == .ambiguous || scope == nil',new)
    def test_same_page_distinct_actual_edition_fixture(self):
        app=v.git(REPO,"show",v.BASE+":DuoReader/DuoReaderApp.swift").decode()
        import re
        keys=[re.search(r'Book\(storageKey: "([^"]+)", title: "([^"]+)".*text: \.'+n+r'\)',app).group(1) for n in ("harbor","night")]
        self.assertNotEqual(*keys)
        rows=[(k,0) for k in keys]+[(keys[0],2)]
        expected={rows[0]:"scoped",rows[1]:"scoped",rows[2]:"legacy"}
        for order in itertools.permutations(rows):self.assertEqual(v.model(order),expected)
        self.assertEqual(len({v.selector(k,0,r) for k in keys for r in ("open","write")}),4)
        self.assertEqual(v.model([rows[0]]),{rows[0]:"legacy"})
    def test_exact_duplicate_address_unsupported_no_order(self):
        rows=[("owned.a",0),("owned.a",0),("owned.b",0)]
        for order in itertools.permutations(rows):
            self.assertEqual(v.model(order),{("owned.a",0):"ambiguous",("owned.b",0):"scoped"})
        self.assertEqual(v.model([("é",1),("e\u0301",1)]),{("é",1):"ambiguous"})
    def test_framed_adversarial_keys_roles_pages(self):
        keys=["a","a:1","a\0","a#0","a:0:open","1:a","owned.书","owned.书:0","é","e\u0301"]
        import unicodedata
        semantic={(unicodedata.normalize("NFC",k),p,r) for k in keys for p in (0,1,17) for r in ("open","write")}
        ids={v.selector(k,p,r) for k,p,r in semantic}
        self.assertEqual(len(ids),len(semantic))
        self.assertEqual(v.selector("é",0,"open"),v.selector("e\u0301",0,"open"))
        self.assertNotEqual(v.selector("a:1",0,"open"),v.selector("a",10,"open"))
        self.assertTrue(all(x.startswith("atlas-list-") for x in ids))
if __name__=="__main__":unittest.main()
