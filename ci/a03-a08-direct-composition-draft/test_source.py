"""Exact five-path ordered and inverse source verification only."""
import sys,unittest
from pathlib import Path
import check as c
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
class Tests(unittest.TestCase):
 def test_actual_ordered_and_full_inverse(self):
  m=c.check(REPO,REF)
  self.assertEqual({n for n in m['post'] if m['post'][n]!=m['a03Post'][n]},{c.READER})
  self.assertEqual(m['post'][c.READER],'a6b44740c6dfed9d20e5fcda232d9297fee72d5f47d12fbd8a985a5604f9568a')
  self.assertFalse(m['actualCombinedCompile']);self.assertFalse(m['actualCombinedUI'])
 def test_single_action_inverse_rejects_wrong_context(self):
  helper='    // fixture\n'
  good=c.ANCHOR+c.OLD
  self.assertEqual(c.rebase(good,helper),helper+c.ANCHOR+c.NEW)
  for bad in (good+good,c.ANCHOR+c.NEW,helper+good,c.OLD):
   with self.assertRaises(RuntimeError):c.rebase(bad,helper)
if __name__=='__main__':unittest.main()
