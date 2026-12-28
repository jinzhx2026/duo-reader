import json,os,sys,unittest,hashlib
from pathlib import Path
import audit
REPO=Path(sys.argv.pop(1));HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 def test_exact_source_and_host_overlap(self):
  prior=os.umask(0o077)
  try:m=audit.audit(REPO)
  finally:restored=os.umask(prior)
  self.assertEqual(restored,0o077)
  self.assertEqual(m,json.loads((HERE/'manifest.json').read_bytes()))
  self.assertEqual(len(m['focusMap']),40);self.assertEqual(len(m['fullMap']),133)
  self.assertEqual(set(m['paths']),{audit.SHELF,audit.RECORD,audit.EDITOR,audit.SCREEN,audit.CHAPTER})
  self.assertIsNone(m['paths'][audit.CHAPTER]['before'])
  self.assertEqual(set(m['F05HostChanged']),{audit.RECORD})
  self.assertEqual(set(m['E06HostChanged']),{'ReadingRecord.swift'})
  self.assertEqual(m['F05HostChanged'][audit.RECORD],m['E06HostChanged']['ReadingRecord.swift'])
  self.assertEqual(m['E01Host']['ReadingRecord.swift'],m['fullMap'][audit.RECORD])
  self.assertEqual(len(m['E01Host']),7)
  base=m['fullMap'][audit.B12];self.assertEqual(base,'1cf6c74e75ccb4e5b29f9e1067d21356445f10f75c4655c52f866216dba4334c')
  opt={**m['fullMap'],audit.B12:'75d35cbf5f4631825acbdc8355cab184825335a4a67f0803f8b953b25c9d11cc'}
  self.assertEqual(hashlib.sha256(json.dumps(opt,sort_keys=True,separators=(',',':')).encode()).hexdigest(),m['optionalB12FullSHA'])
if __name__=='__main__':unittest.main()
