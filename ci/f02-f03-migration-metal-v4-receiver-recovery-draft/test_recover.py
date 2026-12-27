"""Run against already authenticated private exact V4 raw; only summaries printed."""
import argparse,copy,json,unittest
from pathlib import Path
import recover as r
class Tests(unittest.TestCase):
 def test_real_canonical_report_and_negative_mutations(self):
  raw=ARGS.authenticated_report.read_bytes()
  result=r.replay(ARGS.repo,raw,ARGS.expected_sha)
  self.assertEqual(result['classification'],'blocked-or-incomplete-no-migration-state-proof')
  self.assertTrue(result['actualExactBuildReplay']);self.assertTrue(result['buildRuntimeExactByFullDigestAndTail']);self.assertTrue(result['strictCleanup'])
  self.assertEqual((result['actualAppBuilds'],result['actualDonorBuilds']),(2,2));self.assertFalse(result['actualNativeMigration'])
  report=json.loads(raw)
  with self.assertRaises(ValueError):r.replay(ARGS.repo,raw,'0'*64)
  for name in ('wrong-run','wrong-commit','wrong-marker','complete','wrong-runtime-digest','wrong-runtime-tail-digest','wrong-runtime-length','wrong-arch','missing-build','wrong-cleanup','wrong-timeout'):
   x=copy.deepcopy(report)
   if name=='wrong-run':x['run']='123'
   elif name=='wrong-commit':x['commit']='0'*40
   elif name=='wrong-marker':x.pop('metalAdmissionVersion')
   elif name=='complete':x['diagnosticCompleted']=True
   elif name=='wrong-runtime-digest':x['buildLog'][5]['stdout']['sha256']='0'*64
   elif name=='wrong-runtime-tail-digest':x['buildLog'][5]['stdout']['tail']['sha256']='0'*64
   elif name=='wrong-runtime-length':x['buildLog'][5]['stdout']['bytes']+=1
   elif name=='wrong-arch':next(y for y in x['buildLog'] if y['label']=='arch-legacy-app')['rc']=1
   elif name=='missing-build':x['buildLog'].pop()
   elif name=='wrong-cleanup':x['cleanup']['cleanupConfirmed']=False
   elif name=='wrong-timeout':x['setupLedger'][4]['error']['detail']='other'
   fake=json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
   with self.subTest(name=name),self.assertRaises((ValueError,KeyError,RuntimeError)):r.replay(ARGS.repo,fake,r.sha(fake))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--authenticated-report',type=Path,required=True);p.add_argument('--expected-sha',required=True);ARGS=p.parse_args();unittest.main(argv=['test_recover.py'],verbosity=1)
