import sys,unittest
from pathlib import Path
import guard as g
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1) if len(sys.argv)>1 and not sys.argv[1].startswith('-') else g.OWNER
class Tests(unittest.TestCase):
 def test_exact(self):
  self.assertEqual(g.verify(REPO,REF),{'name':'HarborAnchorSentence.docx','bytes':837195,'sha256':g.SHA,'rows':29,'targets':36})
 def test_mutation(self):
  src,raw=g.inputs(REPO,REF)
  self.assertEqual(src.count(b'(1980,1,1,0,0,0)'),1)
  altered=g.module(src.replace(b'(1980,1,1,0,0,0)',b'(1981,1,1,0,0,0)'))
  built=altered.build(raw);self.assertEqual(len(built),g.SIZE)
  self.assertEqual(g.sha(built),'58d86584cf76d1b6261419df9a6064742f2316813bd1b7cfb95ef5bda1ce756b')
  altered.self_test(raw) # Former gate accepts this deterministic metadata drift, even under -O.
  with self.assertRaisesRegex(ValueError,'exact output bytes'):g.output(built)
  with self.assertRaisesRegex(ValueError,'exact output bytes'):g.output(g.module(src).build(raw)+b'\0')
 def test_oracle_negative_mutation(self):
  src,_=g.inputs(REPO,REF);m=g.module(src)
  m.first_is_same=lambda *args:True
  with self.assertRaisesRegex(ValueError,'negative synthetic sentence'):g.oracle(m)
 def test_wrong_ref(self):
  with self.assertRaises(Exception):g.inputs(REPO,'0'*40)
if __name__=='__main__':unittest.main()
