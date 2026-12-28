import sys,unittest
from pathlib import Path
import check as c
REPO=Path(sys.argv.pop(1)).resolve();REF=c.git(REPO,'rev-parse','HEAD').decode().strip()
class Tests(unittest.TestCase):
 def test_exact_source(self):
  final,host,fixture=c.load(REPO,REF);self.assertEqual(c.sha(final[c.HELPER]),c.POST);self.assertEqual(len(final),38)
  self.assertEqual(c.sha(fixture),c.FIXTURE_SHA);self.assertEqual(host[c.HELPER],final[c.HELPER]);self.assertEqual(len(host),6)
 def test_projection(self):
  # Strict synthetic projection of same-key/title/selected-address checks.
  a=('A',7,'藏书é');s=('A',2,'藏书é');b=('B',7,'藏书é')
  def resolve(rows,new):
   if len({(k,p) for k,p,_ in rows})!=len(rows):return None
   for i,row in enumerate(rows):
    if row[:2]==a[:2] and row[2].encode()==a[2].encode():
     if new and any(k==a[0] and t.encode()!=a[2].encode() for k,_,t in rows):return None
     return i
  for conflict in ('冲突名','藏书e\u0301'):
   rows=[a,('A',2,conflict),b];self.assertEqual(resolve(rows,False),0);self.assertIsNone(resolve(rows,True))
  for rows,expected in (([b,s,a],2),([s,a],1),([a,b],0),([a,s,('B',7,'改名')],0),([s,b],None),([a,s,a],None)):
   self.assertEqual(resolve(rows,True),expected)
if __name__=='__main__':unittest.main()
