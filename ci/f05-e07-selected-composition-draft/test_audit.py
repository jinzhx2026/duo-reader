import json,os,sys,unittest,hashlib
from pathlib import Path
import audit
REPO=Path(sys.argv.pop(1));HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 def test_exact_composition(self):
  original_umask=os.umask(0o077)
  try:m=audit.audit(REPO)
  finally:restored=os.umask(original_umask)
  self.assertEqual(restored,0o077)
  self.assertEqual(m,json.loads((HERE/'manifest.json').read_bytes()))
  self.assertEqual(set(m['paths']),{audit.STAR,audit.KNOW,audit.HELPER})
  self.assertEqual(len(m['focusMap']),38);self.assertEqual(len(m['fullMap']),132)
  self.assertIsNone(m['paths'][audit.HELPER]['before'])
  self.assertEqual(len(m['actualF05Host']),6)
  for n,h in {**m['actualF05Host'],**m['actualF03E07Host']}.items():self.assertEqual(m['fullMap'][n],h)
  self.assertEqual(m['fullMap'][audit.B12],m['b12']['before'])
  self.assertEqual(hashlib.sha256(json.dumps({**m['fullMap'],audit.B12:m['b12']['after']},sort_keys=True,separators=(',',':')).encode()).hexdigest(),m['optionalB12FullSHA'])
if __name__=='__main__':unittest.main()
