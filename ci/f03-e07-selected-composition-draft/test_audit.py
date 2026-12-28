import json,sys,unittest,hashlib
from pathlib import Path
import audit
REPO=Path(sys.argv.pop(1));HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 def test_exact_reconstruction(self):
  m=audit.assemble(REPO);frozen=json.loads((HERE/'manifest.json').read_bytes())
  self.assertEqual(m,frozen)
  self.assertEqual(len(m['selectedMap']),36);self.assertEqual(len(m['fullMap']),131)
  for n,d in m['paths'].items():self.assertEqual(m['selectedMap'][n],d['after']);self.assertEqual(m['fullMap'][n],d['after'])
  self.assertEqual(set(m['paths']),{audit.INDEX,audit.CARD,audit.HELPER})
  self.assertNotIn(audit.B12,m['selectedMap']);self.assertEqual(m['fullMap'][audit.B12],m['b12']['before'])
  optional={**m['fullMap'],audit.B12:m['b12']['after']}
  self.assertEqual(hashlib.sha256(json.dumps(optional,sort_keys=True,separators=(',',':')).encode()).hexdigest(),m['fullB12OptionalSHA'])
if __name__=='__main__':unittest.main()
