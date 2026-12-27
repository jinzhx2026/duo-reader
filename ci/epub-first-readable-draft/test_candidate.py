"""Exact source guard + geometry counterexamples; never a SwiftUI claim."""
import sys,unittest
from pathlib import Path
import candidate as c
ROOT=Path(sys.argv.pop(1))
# Test-only model of current Swift VisibleReading & ordered VolumeText rows.
VIEW=(20,90,340,450)
def reads(rect,view=VIEW,em=20):
 x,y,w,h=rect;vx,vy,vw,vh=view
 return min(x+w,vx+vw)>max(x,vx) and (visible:=min(y+h,vy+vh)-max(y,vy))>0 and visible>=min(em,h)
def finish(rows,target,is_epub=True,view=VIEW,em=20):
 good=[k for k,v in rows.items() if reads(v,view,em)]
 return target in good, target in good and (not is_epub or min(good,default=None)==target)
class Tests(unittest.TestCase):
 def test_exact_source_and_inverse_scope(self):
  parent=c.historical(ROOT);actual=c.derive(parent)
  self.assertEqual(actual.replace(c.NEW,c.OLD,1),parent)
  marker=b'        if let preferred {\n            guard let frame = rows[preferred], visible(frame) else { return nil }\n            return preferred\n        }'
  self.assertIn(marker,parent)
  self.assertIn(b'return rows.compactMap { visible($0.value) ? $0.key : nil }.min()',parent)
  with self.assertRaises(ValueError):c.derive(parent.replace(b'.milliseconds(200)',b'.milliseconds(250)',1))
 def test_earlier_original_readable_even_when_first_document_row_is_absent(self):
  rows={14:(25,95,300,35),15:(25,140,300,160)}
  self.assertEqual(finish(rows,15),(True,False))
  self.assertEqual(finish(rows,15,False),(True,True))
 def test_clipped_sliver_or_chrome_do_not_disqualify_real_target(self):
  for y in (50,70):
   self.assertEqual(finish({14:(25,y,300,35),15:(25,115,300,55)},15),(True,True))
  self.assertEqual(finish({14:(800,110,300,35),15:(25,115,300,55)},15),(True,True))
 def test_offscreen_requested_or_empty_or_exact_em(self):
  self.assertEqual(finish({},15),(False,False))
  self.assertEqual(finish({15:(25,531,300,35)},15),(False,False))
  self.assertEqual(finish({14:(25,75,300,35),15:(25,115,300,55)},15),(True,False))
  self.assertEqual(finish({14:(25,75,300,35),15:(25,115,300,55)},15,em=24),(True,True))
 def test_independent_order_and_short_rows(self):
  self.assertEqual(finish({15:(25,115,300,55),14:(25,91,300,8)},15),(True,False))
  self.assertEqual(finish({14:(25,91,300,8),15:(25,115,300,55)},15),(True,False))
if __name__=='__main__':unittest.main()
