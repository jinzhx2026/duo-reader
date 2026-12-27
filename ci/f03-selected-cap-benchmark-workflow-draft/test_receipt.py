"""Synthetic-only benchmark wrapper and authenticated-parser guard tests."""
import copy,sys,tempfile,types,unittest,zipfile
from pathlib import Path
import invoke as i,receipt as q
REPO=Path(sys.argv.pop(1)).resolve();COMMIT=i.git(REPO,'rev-parse','HEAD').decode().strip();RUN='123'
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.driver=i.load(REPO)
 def complete(self):
  d=self.driver;ps=[]
  for k in range(d.PAIRS):
   order=list(d.VARIANTS if k%2==0 else d.VARIANTS[::-1]);reports={v:dict(version='F03-SELECTED-CAP-HOST-1',variant=v,pid=10+k*2+j,books=169,rows=21632,bytes=2757745,results=d.expected(v),nanos={n:[100+j]*5 for n in d.expected(v)}) for j,v in enumerate(order)}
   ps.append(dict(order=order,reports=reports))
  result=dict(version='F03-SELECTED-CAP-BENCHMARK-1',scope='synthetic-Apple-host-hot-query-not-device-or-OS-cold',source=dict(actual36=d.OLD_MAP,selected36=d.NEW_MAP,legacy=d.LEGACY,selected=d.SELECTED,parserSHA256=d.PARSER_SHA,benchmarkSHA256=d.BENCH_SHA),binarySHA256=dict(legacy='b'*64,selected='c'*64),pairs=ps,medians=d.summarize(ps))
  ledger=[dict(phase=n,start=2*k,end=2*k+1,status='ok') for k,n in enumerate(i.phases())]
  return dict(schema=i.SCHEMA,run=RUN,commit=COMMIT,status='complete',phaseLedger=ledger,result=result)
 def test_exact_source_instrumentation(self):
  raw=(REPO/i.DIR/'driver.py').read_bytes();s=i.derive(raw)
  for n in ("info=source(repo,root/'src')","reports[v]=validate","medians=summarize(pairs)","with out.open('xb')"):
   self.assertIn(n,s);self.assertIn(n,raw.decode())
  self.assertNotIn('simctl',s);self.assertEqual(len(i.phases()),11)
 def test_complete_receipt_and_negatives(self):
  r=self.complete();x=q.parse(i.canon(r),RUN,COMMIT,REPO,'complete');self.assertTrue(x['complete']);self.assertEqual(len(x['pairs']),3)
  for change in ('missing-pair','wrong-result','wrong-ratio','same-binary','missing-phase','wrong-status','wrong-source'):
   bad=copy.deepcopy(r)
   if change=='missing-pair':bad['result']['pairs'].pop()
   elif change=='wrong-result':bad['result']['pairs'][0]['reports']['selected']['results']['invalid-long']=[0,1]
   elif change=='wrong-ratio':bad['result']['medians']['invalid-long']['pairedMedianRatio']=2
   elif change=='same-binary':bad['result']['binarySHA256']['selected']=bad['result']['binarySHA256']['legacy']
   elif change=='missing-phase':bad['phaseLedger'].pop()
   elif change=='wrong-status':bad['status']='blocked'
   elif change=='wrong-source':bad['result']['source']['selected36']='a'*64
   with self.subTest(change=change),self.assertRaises((ValueError,RuntimeError)):q.parse(i.canon(bad),RUN,COMMIT,REPO,'complete')
 def test_blocked_excludes_timings(self):
  ledger=i.Ledger();ledger.phase('toolchain');ledger.phase('source');ledger.done('error',RuntimeError('invented failure'))
  r=dict(schema=i.SCHEMA,run=RUN,commit=COMMIT,status='blocked',phaseLedger=ledger.rows,blocker='RuntimeError')
  self.assertFalse(q.parse(i.canon(r),RUN,COMMIT,REPO,'blocked')['complete'])
  r['result']={'raw_nanos':[1]}
  with self.assertRaises(ValueError):q.parse(i.canon(r),RUN,COMMIT,REPO,'blocked')
 def test_zip_cipher_identity_no_actual_age(self):
  m=q.receiver(REPO);cipher=m.AGE_HEADER+b'synthetic-only'
  with tempfile.TemporaryDirectory() as t:
   path=Path(t)/'one.zip'
   with zipfile.ZipFile(path,'w') as z:z.writestr('diagnostics.age',cipher)
   with tempfile.TemporaryFile() as f:m.zip_cipher(path,i.sha(path.read_bytes()),i.sha(cipher),f)
   with tempfile.TemporaryFile() as f,self.assertRaises(ValueError):m.zip_cipher(path,'a'*64,i.sha(cipher),f)
   with zipfile.ZipFile(path,'a') as z:z.writestr('extra',b'not allowed')
   with tempfile.TemporaryFile() as f,self.assertRaises(ValueError):m.zip_cipher(path,i.sha(path.read_bytes()),i.sha(cipher),f)
if __name__=='__main__':unittest.main()
