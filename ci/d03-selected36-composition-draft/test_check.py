"""Exact actual-map and independent same-path source tests, not Swift/UI."""
import sys,unittest
from pathlib import Path
import check as c
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.m,cls.p=c.inputs(REPO);cls.old=cls.m.source_rows(REPO);cls.new,cls.report=c.source(REPO)
 def test_scope_and_pending37(self):
  self.assertEqual([n for n in self.old if self.old[n]!=self.new[n]],[c.LIB]);self.assertEqual(c.digest(self.new),c.NEW_FULL);self.assertFalse(self.report['actualCompile']);self.assertEqual(c.audit37(REPO,self.old),'6cee49270fef2c90bdc1e8f815a74064987a0cf00d7ad4e9c85f066ddf38dca9')
 def test_exact_order_reverse_and_policy(self):
  old=self.old[c.LIB];new=c.compose(self.m,old,self.p);self.assertEqual(new,self.new[c.LIB])
  for a,z in ((b'private func visit(_ target: LibrarySection)',b'private func stopRotation()'),(b'private func stopRotation()',b'private func liveTransit('),(b'private var visibleBooks:',b'private func zoneButton('),(b'private func zoneButton(',b'private func shelfLabel('),(b'enum CategoryStrip {',b'\n}')):
   self.assertEqual(old.split(a,1)[1].split(z,1)[0],new.split(a,1)[1].split(z,1)[0])
  fn=lambda x:x.split(b'enum CategoryTurnMotion {',1)[1].split(b'enum CategoryStrip {',1)[0]
  formal=self.m.apply(self.m.apply(old,self.p[2],c.LIB,True),self.p[1],c.LIB,True)
  self.assertEqual(fn(new),fn(self.m.apply(formal,self.p[0],c.LIB)))
  for needle in (b'collection.showFloor(',b'visit(',b'@AppStorage(',b'viewport.barEdge'):
   self.assertEqual(old.count(needle),new.count(needle))
 def test_tamper(self):
  old=self.old[c.LIB]
  with self.assertRaises(ValueError):c.compose(self.m,old+b'\n',self.p)
  for i in range(4):
   p=self.p.copy();p[i]+=b'\n'
   with self.subTest(i=i),self.assertRaises(ValueError):c.compose(self.m,old,p)
if __name__=='__main__':unittest.main()
