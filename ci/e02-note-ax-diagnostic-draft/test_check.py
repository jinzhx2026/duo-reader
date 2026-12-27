import importlib.util,sys,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('note_ax_check',HERE/'check.py');c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
class Test(unittest.TestCase):
 def test_exact_actual_generated_preserved(self):
  raw=c.existing(REPO);self.assertEqual(c.sha(raw),c.PRE)
  out=c.transform(raw);self.assertEqual(c.sha(out),c.POST)
  text=out.decode();self.assertEqual(text.replace(c.CHANGE,c.ANCHOR,1).encode(),raw)
  self.assertEqual(c.CHANGE.count(c.ANCHOR.strip()),1)
  self.assertIn('throw error',c.CHANGE)
  self.assertIn('min(scrollCount, 8)',c.CHANGE)
  order=('E02_NOTE_AX_REJECT_BEGIN','observe("quote"','observe("heading"','observe("editor"','observe("scroll-','E02_NOTE_AX_REJECT_END','throw error')
  indices=[c.CHANGE.index(x) for x in order];self.assertEqual(indices,sorted(indices))
  for bad in ('.tap(','.doubleTap(','.swipe','.scrollBy','debugDescription','sleep(','waitForExistence(','.coordinate('):
   self.assertNotIn(bad,c.CHANGE)
  for bad in (raw+b'\n',raw.replace(b'actual exact paragraph',b'wrong')):
   with self.assertRaises(ValueError):c.transform(bad)
if __name__=='__main__':unittest.main()
