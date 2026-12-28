import sys,unicodedata,unittest
from pathlib import Path
import check as c
ROOT=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 def test_exact_source(self):
  rows,host,fixture,m=c.load(ROOT);self.assertEqual(len(rows),131);self.assertEqual({n:c.sha(rows[n]) for n in c.POST},c.POST);self.assertEqual({n:c.sha(b) for n,b in host.items()},c.HOST);self.assertEqual(c.sha(fixture),c.FIXTURE_SHA)
 def test_projection(self):
  old='藏书é';new='藏书e\u0301'
  self.assertEqual(unicodedata.normalize('NFC',old),unicodedata.normalize('NFC',new));self.assertNotEqual(old.encode(),new.encode())
  self.assertFalse(all(a.encode()==b.encode() for a,b in zip([new,'B'],[old,'B'])))
  self.assertTrue(all(a.encode()==b.encode() for a,b in zip([new,'B'],[new,'B'])))
if __name__=='__main__':unittest.main()
