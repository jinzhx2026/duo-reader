"""Source-only diagnostic phase, bounded-log, exact inherited receiver regressions."""
import copy,sys,tempfile,time,types,unittest
from pathlib import Path
import invoke as i,diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.b,cls.life=i.load(REPO);cls.receiver=d.load(REPO)
 def test_exact_source_derivation(self):
  raw=(REPO/i.NATIVE/'lifecycle.py').read_bytes();new=i.derive(raw)
  for text in ('b.need(case.get(\'complete\') is True and case.get(\'testGroupCleaned\') is True and b.canon(case.get(\'cleanup\'))==b.canon(b.STRICT)','exact_tests(b.obj(tree),b.obj(summary),case,u,lease.name,start,finish)','seed.seed_fresh(native,lease,kind)',"b.replay(f,kind,rows,start,finish,native.root,executable,report['seedProcess'],container.name)",'b.need(test.wait(timeout=120)==0','return 2'):
   self.assertIn(text,new);self.assertIn(text,raw.decode())
  self.assertIn("phase(report,'build');sp.run",new);self.assertIn("phase(report,'nonce');host=b.Host",new);self.assertIn('failureLogTails',new)
 def test_phase_failure_and_log_tail(self):
  r={};i.phase(r,'source');i.phase(r,'build')
  i.done(r,'error',ValueError('synthetic failure'));self.assertEqual(r['phaseLedger'][-1]['error']['type'],'ValueError')
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();p=root/'build.log';p.write_bytes(b'x'*(128<<10)+b'actual-private-synthetic-tail')
   tail=i.tail(p);d.verify_tail(tail);self.assertTrue(tail['truncated']);self.assertEqual(tail['tailBytes'],128<<10)
   p.unlink();p.symlink_to(root/'absent');self.assertEqual(i.tail(p),{'status':'unavailable'})
 def rows(self,names):
  return [dict(phase=n,start=10+i*2,end=11+i*2,status='ok') for i,n in enumerate(names)]
 def test_v2_phase_ledger_positive_and_negative(self):
  r=dict(diagnosticCompleted=True,setupLedger=self.rows(i.SETUP),phaseLedger=self.rows(i.GLOBAL),cases=[dict(phaseLedger=self.rows(i.CASE)),dict(phaseLedger=self.rows(i.CASE))])
  self.assertTrue(d.verify_ledger(r))
  for key in ('global','setup','case','wrong-order','error','tail'):
   bad=copy.deepcopy(r)
   if key=='global':bad['phaseLedger'].pop()
   elif key=='setup':bad['setupLedger'].pop()
   elif key=='case':bad['cases'][0]['phaseLedger'].pop()
   elif key=='wrong-order':bad['phaseLedger'][2],bad['phaseLedger'][3]=bad['phaseLedger'][3],bad['phaseLedger'][2]
   elif key=='error':bad['phaseLedger'][3]['status']='error'
   elif key=='tail':bad['failureLogTails']={'build.log':{'status':'absent'}}
   with self.assertRaises(ValueError):d.verify_ledger(bad)
  short=dict(diagnosticCompleted=False,setupLedger=[],phaseLedger=[],cases=[],outerError={'type':'Synthetic','detail':'no native'})
  self.assertTrue(d.verify_ledger(short))
  report=dict(kind=i.KIND,scope=self.life.SCOPE,syntheticSeed=True,productEvidence=False,recordingAttempted=False,visual='not-evaluated',crashConsistency='not-evaluated',**short)
  actual=self.receiver.replay(REPO,{'checks.json':i.canon(report)})
  self.assertEqual(actual['classification'],'blocked-or-incomplete-no-synthetic-native-proof')
 def test_v2_complete_inherited_synthetic_replay(self):
  old=REPO/i.NATIVE/'test_native.py';raw=old.read_bytes();self.assertEqual(i.sha(raw),'15539ca992f36f1b9f339270b42b1001043adae7b556e43b1178496296aded3a')
  text=raw.decode().replace('import bridge as b,lifecycle as life,receipt','').replace('REPO=Path(sys.argv.pop(1)).resolve()','')
  m=types.ModuleType('d04_old_synthetic_fixture');m.__dict__.update(b=self.b,life=self.life,receipt=self.receiver,REPO=REPO);exec(compile(text,str(old),'exec'),m.__dict__)
  m.Tests.setUpClass();fixture=m.Tests();r=fixture.report();r.update(kind=i.KIND,phaseLedger=self.rows(i.GLOBAL),setupLedger=self.rows(i.SETUP))
  for c in r['cases']:c['phaseLedger']=self.rows(i.CASE)
  self.assertEqual(self.receiver.replay(REPO,fixture.content(r))['classification'],'synthetic-native-purge-normal-stop-relaunch-observed-cleanup-confirmed')
  r['cases'][0]['phaseLedger'].pop()
  with self.assertRaises(ValueError):self.receiver.replay(REPO,fixture.content(r))
if __name__=='__main__':unittest.main()
