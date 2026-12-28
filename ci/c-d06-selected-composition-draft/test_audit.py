import json,sys,unittest
from pathlib import Path
import audit
REPO=Path(sys.argv.pop(1));HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 def test_exact_two_distinct_compositions(self):
  m=audit.audit(REPO);self.assertEqual(m,json.loads((HERE/'manifest.json').read_bytes()))
  self.assertEqual(set(m['paths']),{audit.LAMP,audit.POLICY})
  primary,f04=m['primary'],m['independentF04']
  self.assertEqual(len(primary['focusMap']),40);self.assertEqual(len(primary['fullMap']),133)
  self.assertEqual(len(f04['focusMap']),37);self.assertEqual(len(f04['fullMap']),131)
  self.assertNotEqual(primary['fullMap'][audit.CIT],f04['fullMap'][audit.CIT])
  for target in (primary,f04):
   for k in ('focusMap','fullMap'):
    rows=target[k]
    self.assertEqual({n:rows[n] for n in audit.POST},audit.POST)
    restored={**rows,**audit.PRE}
    self.assertEqual(audit.mapsha(restored),target['previousFocus' if k=='focusMap' else 'previousFull'])
    with self.assertRaises(ValueError):audit.overlay(rows)
if __name__=='__main__':unittest.main()
