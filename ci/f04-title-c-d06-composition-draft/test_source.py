import json,sys,unittest
from pathlib import Path
import check as c
ROOT=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 def test_exact_independent_scope(self):
  raw=c.git(ROOT,'show','HEAD:'+c.DIR+'/manifest.json')
  self.assertEqual(c.sha(raw),'18b51f421b50fd14a398440acd386b9c82ea7e7bf93dffdcd75ae6066dc9ac1e')
  self.assertEqual((ROOT/c.DIR/'manifest.json').read_bytes(),raw)
  result=c.load(ROOT);self.assertEqual(result,json.loads(raw))
  self.assertEqual(result['scope'],'independent F04 only')
  self.assertEqual(len(result['focusMap']),38);self.assertEqual(len(result['fullMap']),131)
  self.assertEqual(result['newFocus'],'2fce5d91fd13e394dc671bfd97fe31814e6bcd166eb75fa520e1d82e0ed864e1')
  self.assertEqual(result['newFull'],'95435380eb0a99be65e6f6a56a764b850581c679310518490f5e685a5c97e750')
  self.assertEqual(set(result['paths']),set(c.PRE))
if __name__=='__main__':unittest.main()
