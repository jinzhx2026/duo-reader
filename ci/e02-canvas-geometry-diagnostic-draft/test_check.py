"""Exact source-only patch controls; no Swift or native claim."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import check as c
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
    def test_exact_and_same_actions(self):
        raw=c.regular(REPO/c.TEST);after=c.verify(REPO);self.assertEqual(c.sha(after),c.POST)
        a,b=(s.decode() for s in (raw,after));start='        guard Set(fields.keys)';tail='        let heading ='
        # All real UI actions and assertions after the single tap remain byte identical.
        self.assertEqual(a.split(tail,1)[1],b.split(tail,1)[1])
        self.assertEqual(a.split(start,1)[0],b.split('        // Snapshot actual',1)[0])
        tap='canvas.coordinate(withNormalizedOffset: CGVector(dx: CGFloat(x/w), dy: CGFloat(y/h))).doubleTap()'
        self.assertEqual(a.count(tap),1);self.assertEqual(b.count(tap),1)
        self.assertIn('abs(Double(canvasFrame.width)-w) <= 1',b)
        self.assertIn('abs(Double(canvasFrame.height)-h) <= 1',b)
        self.assertIn('guard x > 2, y > 2, x < w-2, y < h-2',b)
        self.assertIn('guard appFrame.contains(CGPoint(x: canvasFrame.minX+CGFloat(x), y: canvasFrame.minY+CGFloat(y)))',b)
        self.assertIn('guard canvas.frame == canvasFrame, app.frame == appFrame,',b)
        region=b.split('        // Snapshot actual',1)[1].split(tap,1)[0]
        self.assertNotIn('.tap()',region);self.assertNotIn('sleep',region)
        for reason in ('probe-schema-or-offset','painted-point-not-interior','nonfinite-or-empty-ax-frame','point-outside-app','ax-snapshot-changed'):
            self.assertIn('throw geometryFailure("'+reason+'")',region)
        self.assertIn('throw geometryFailure(widthMatches ? "height" : (heightMatches ? "width" : "width-and-height"))',region)
        self.assertIn('value.isFinite ? String(Double(value)) : "nonfinite"',region)
        self.assertEqual(region.count('E02_CANVAS_GEOMETRY_REJECT'),1)
    def test_drift_reject(self):
        raw=c.regular(REPO/c.TEST);patch=c.regular(c.HERE/'geometry-diagnostic.patch')
        for a,b in ((raw+b'\n',patch),(raw,patch+b'\n')):
            with self.assertRaises(RuntimeError):c.transform(a,b)
if __name__=='__main__':unittest.main()
