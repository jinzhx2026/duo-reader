"""Synthetic-only benchmark wrapper and authenticated-parser guard tests."""
import copy,sys,tempfile,types,unittest,zipfile
from pathlib import Path
import invoke as i,receipt as q
REPO=Path(sys.argv.pop(1)).resolve();COMMIT=i.git(REPO,'rev-parse','HEAD').decode().strip();RUN='123'
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.driver=i.load(REPO);old=REPO/i.DIR/'test_driver.py';raw=old.read_bytes();assert i.sha(raw)==i.PINS['test_driver.py']
  text=raw.decode().replace('import driver as d','').replace('REPO=Path(sys.argv.pop(1)).resolve()','')
  m=types.ModuleType('f03_prior_synthetic_metadata');m.__dict__.update(d=cls.driver,REPO=REPO);exec(compile(text,str(old),'exec'),m.__dict__);cls.report=staticmethod(m.report)
 def complete(self):
  d=self.driver;ps=[];pid=1
  for k in range(d.PAIRS):
   seed=self.report('baseline','seed',pid);pid+=1;reports={}
   for v in d.VARIANTS:
    reports[v]={}
    for phase in d.PHASES:reports[v][phase]=self.report(v,phase,pid);pid+=1
   ps.append(dict(pair=k,order=list(d.paired_order(k)),closedCopiesIdentical=True,seedFingerprintSHA256='a'*64,copyFingerprintSHA256={v:'a'*64 for v in d.VARIANTS},executionOrder=[dict(phase=p,variants=list(d.paired_order(k))) for p in d.PHASES],seed=seed,reports=reports))
  result=dict(version='F03-COLD-COUNT-BENCHMARK-1',scope='Apple-host-synthetic-process-cold-not-OS-cache-or-device',source=dict(baseline=d.PRE,candidate=d.POST,parserSHA256=d.PARSER_SHA,benchmarkSHA256=d.BENCH_SHA,actualMap=d.MAP),binarySHA256=dict(baseline='b'*64,candidate='c'*64),pairs=ps,medians=d.medians(ps),elapsedSeconds=120.0,actualAppleSwift=True)
  ledger=[dict(phase=n,start=2*k,end=2*k+1,status='ok') for k,n in enumerate(i.phases())]
  return dict(schema=i.SCHEMA,run=RUN,commit=COMMIT,status='complete',phaseLedger=ledger,result=result)
 def test_exact_source_instrumentation(self):
  raw=(REPO/i.DIR/'driver.py').read_bytes();s=i.derive(raw)
  for n in ('reports[v][k]=phase(v,k,dirs[v]);fingerprints(dirs[v],want)','metrics=medians(pairs)','with out.open(\'xb\')','command(compile_args(folder,binary),300)','source_info=json.loads(command'):
   self.assertIn(n,s);self.assertIn(n,raw.decode())
  self.assertNotIn('simctl',s);self.assertEqual(len(i.phases()),55)
 def test_complete_receipt_and_negatives(self):
  r=self.complete();x=q.parse(i.canon(r),RUN,COMMIT,REPO,'complete');self.assertTrue(x['complete']);self.assertEqual(len(x['pairs']),5)
  for change in ('missing-pair','bad-median','same-binary','missing-phase','wrong-status','wrong-source','timeout'):
   bad=copy.deepcopy(r)
   if change=='missing-pair':bad['result']['pairs'].pop()
   elif change=='bad-median':bad['result']['medians']['legacy']['reconcile']['pairedMedianRatio']=2
   elif change=='same-binary':bad['result']['binarySHA256']['candidate']=bad['result']['binarySHA256']['baseline']
   elif change=='missing-phase':bad['phaseLedger'].pop()
   elif change=='wrong-status':bad['status']='blocked'
   elif change=='wrong-source':bad['result']['source']['actualMap']='a'*64
   elif change=='timeout':bad['result']['elapsedSeconds']=1801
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
