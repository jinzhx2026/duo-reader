import sys,unittest
from pathlib import Path
import check as c
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 def test_exact_reconstructed_route_and_both_launches(self):
  old,gen=c.source(REPO)
  for raw,generated in ((old,False),(gen,True)):
   new=c.transform(raw,generated)
   self.assertEqual(new.replace(c.PHONE,c.FLAGS),raw)
   self.assertEqual(new.count(b'app.launchArguments = flags + ["-resetFlow", "-showcontrols"]'),1)
   self.assertEqual(new.count(b'app.launchArguments = flags\n'),1)
   self.assertNotIn(b'-folioLab',new)
   for token in (b'abs(Double(canvasFrame.width)-w) <= 1',b'abs(Double(canvasFrame.height)-h) <= 1',b'guard canvas.frame == canvasFrame, app.frame == appFrame,',b'canvas.coordinate(withNormalizedOffset: CGVector(dx: CGFloat(x/w), dy: CGFloat(y/h))).doubleTap()',b'E02_CANVAS_GEOMETRY_REJECT'):
    self.assertEqual(raw.count(token),1);self.assertEqual(new.count(token),1)
   with self.assertRaises(ValueError):c.transform(raw+b'\n',generated)
  for signal in (b'01-note',b'02-reopen'):
   self.assertEqual(gen.count(signal),c.transform(gen,True).count(signal))
 def test_real_report_numeric_discrimination_no_tolerance_change(self):
  scale=402/951
  self.assertAlmostEqual(427*scale,180.4984227129,places=9)
  self.assertAlmostEqual(565*scale,238.8328075709779,places=9)
  self.assertAlmostEqual(238.9737118822-565*scale,.1409043112221,places=9)
  def original_gate(w,h,aw,ah):return abs(aw-w)<=1 and abs(ah-h)<=1
  self.assertFalse(original_gate(427,565,180.4984227129,238.9737118822))
  self.assertTrue(original_gate(427,565,427,565)) # synthetic gate only, not UI evidence
  self.assertFalse(original_gate(427,565,428.000001,565))
if __name__=='__main__':unittest.main()
