"""Actual exact source controls and old substring counterexample, not Swift execution."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));import check as c
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 def test_exact_source_and_old_substring_counterexample(self):
  raw=c.git(REPO,'show',c.BASE+':'+c.PATH).decode();new=c.verify(REPO).decode()
  self.assertIn('state.contains("cursor=\\(cursor ?? text.utf16.count):\\(length)")',raw)
  bad='page=1 status=opened focus=true cursor=3:60 marked=false lang=en'
  self.assertIn('cursor=3:6',bad);self.assertIn('status=open',bad)
  self.assertIn('XCTAssertEqual(actual, NSRange(location: cursor ?? text.utf16.count, length: length), state)',new)
  self.assertIn('XCTAssertEqual(parsed.status, status, state)',new)
  self.assertIn('cursor.length <= text.utf16.count - cursor.location',new)
  self.assertIn('text.indices.contains(range.lowerBound)',new);self.assertIn('text.indices.contains(range.upperBound)',new)
  self.assertIn('focus == .active, marked == false',new)
  self.assertIn('fields.updateValue(String(pair[1]), forKey: String(pair[0])) == nil',new)
 def test_unchanged_actual_actions(self):
  raw=c.git(REPO,'show',c.BASE+':'+c.PATH).decode();new=c.verify(REPO).decode()
  for token in ('field.typeText(','.doubleTap()','app.activate()','app.launch()','try tap(save)','XCUIDevice.shared.press(.home)','hinge.angle = target','h.angle = angle','try tap(app.buttons["取消"])'):
   self.assertEqual(raw.count(token),new.count(token),token)
  self.assertNotIn('selectedRange =',new);self.assertNotIn('setMarkedText',new)
 def test_pin_drift(self):
  raw=c.git(REPO,'show',c.BASE+':'+c.PATH);patch=(c.HERE/'draft-selection.patch').read_bytes();helper=(c.HERE/'DraftSelectionEvidence.swift').read_bytes()
  for a,b,d in ((raw+b'\n',patch,helper),(raw,patch+b'\n',helper),(raw,patch,helper+b'\n')):
   with self.assertRaises(ValueError):c.transform(a,b,d)
if __name__=='__main__':unittest.main()
