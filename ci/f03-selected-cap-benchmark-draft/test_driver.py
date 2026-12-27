"""Source reconstruction and synthetic report controls only, no Swift timing."""
import copy,sys,tempfile,unittest
from pathlib import Path
import driver as d
REPO=Path(sys.argv.pop(1)).resolve()
class T(unittest.TestCase):
 def test_exact_source(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t).resolve()/'src';info=d.source(REPO,p);self.assertEqual(info['actual36'],d.OLD_MAP);self.assertEqual(info['selected36'],d.NEW_MAP)
   for v,m in (('legacy',d.LEGACY),('selected',d.SELECTED)):
    self.assertEqual({n:d.sha((p/v/Path(n).name).read_bytes()) for n in m},m)
    self.assertEqual(d.sha((p/v/'SyntheticImportedBook.swift').read_bytes()),d.PARSER_SHA)
    self.assertEqual(d.sha((p/v/'Benchmark.swift').read_bytes()),d.BENCH_SHA)
 def pairs(self):
  return [dict(order=list(d.VARIANTS if i%2==0 else d.VARIANTS[::-1]),reports={v:dict(version='F03-SELECTED-CAP-HOST-1',variant=v,pid=10+i*2+j,books=169,rows=21632,bytes=2757745,results=d.expected(v),nanos={k:[10+j]*5 for k in d.expected(v)}) for j,v in enumerate(d.VARIANTS)}) for i in range(d.PAIRS)]
 def test_same_result_only_ratios_and_wrong_result(self):
  pairs=self.pairs();m=d.summarize(pairs)
  for n in ('invalid-long','invalid-short','selected-long','selected-short'):
   self.assertEqual(m[n]['comparison'],'wrong-legacy-result-no-speedup-ratio');self.assertNotIn('pairedMedianRatio',m[n])
  for n in ('healthy-long','healthy-short','excluded-only'):self.assertEqual(m[n]['pairedMedianRatio'],1.1)
  for change in ('count','source','scope','samples','pid','order'):
   p=copy.deepcopy(pairs);r=p[0]['reports']['selected']
   if change=='count':r['results']['invalid-long']=[0,1]
   if change=='source':r['books']=3
   if change=='scope':r['results']['selected-short']=[100,1]
   if change=='samples':r['nanos']['healthy-long']=[0]*5
   if change=='pid':r['pid']=p[0]['reports']['legacy']['pid']
   if change=='order':p[0]['order'].reverse()
   with self.subTest(change=change),self.assertRaises(ValueError):d.summarize(p)
  with self.assertRaises(ValueError):d.summarize(pairs[:-1])
if __name__=='__main__':unittest.main()
