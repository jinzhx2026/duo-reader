"""Source-only regression, actual old generated source; no Swift or native execution."""
import importlib.util,sys,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('quote_layout_exact',HERE/'check.py');c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
class Tests(unittest.TestCase):
    def test_exact_scope_and_original_action_gates(self):
        raw=c.existing(REPO);self.assertEqual(c.sha(raw),c.PRE)
        changed=c.transform(raw);self.assertEqual(c.sha(changed),c.POST)
        text=changed.decode();self.assertEqual(text.replace(c.CHANGE,c.ANCHOR,1).encode(),raw)
        self.assertEqual(text.count('try ready(app.textViews["note-text"], "actual editor")'),1)
        for gate in ('try tap(editor, "type note"); editor.typeText(message)','try tap(app.buttons["note-save"], "actual save")','E02_ACTUAL_NOTE_SAVED','E02_ACTUAL_NOTE_REFLOW','E02_ACTUAL_COLD_READER','E02_ACTUAL_NOTE_REOPENED','try doubleTapActual(app)'):
            self.assertGreater(text.count(gate),0);self.assertEqual(text.count(gate),raw.decode().count(gate))
        self.assertEqual(text.count('E02_NOTE_QUOTE_LAYOUT_OK preliminaryAXOnly=true exact=1 contained=1'),1)
        self.assertLess(text.index('E02_NOTE_QUOTE_LAYOUT_OK'),text.index('try ready(app.textViews["note-text"]'))
    def test_layout_contract_and_negative_input(self):
        for token in ('originalQuote.waitForExistence(timeout: 40)','quotes.count == 1','originalQuote.exists','originalQuote.label == quote','scrolls.count == 1','scrolls.firstMatch.exists','f.minX, f.minY, f.maxX, f.maxY, f.width, f.height','allSatisfy { $0.isFinite }','!f.isNull && !f.isInfinite','f.width > 0 && f.height > 0','finitePositive(q) && finitePositive(viewport) && finitePositive(bounds)','bounds.contains(q) && viewport.contains(q)','Date().addingTimeInterval(12)','addingTimeInterval(0.15)','guard layoutReady else { throw failure'):
            self.assertIn(token,c.CHANGE)
        for bad in ('.tap(','.doubleTap(','.swipe','.scrollBy','.coordinate(','.isHittable','debugDescription','sleep('):
            self.assertNotIn(bad,c.CHANGE)
        old=c.existing(REPO)
        for invalid in (old+b'\n',c.transform(old),old.replace(b'actual exact paragraph',b'wrong')):
            with self.assertRaises(ValueError):c.transform(invalid)
if __name__=='__main__':unittest.main()
