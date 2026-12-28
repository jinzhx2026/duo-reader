import sys,unittest,subprocess as sp,types
from pathlib import Path
import origin as o
ROOT=Path(sys.argv.pop(1)).resolve();x=o.load(ROOT)
sys.path.insert(0,str(ROOT));import test_owned_boot as old
# Reuse the exact old fake native route and cleanup assertions; original
# source module stays byte-identical. Replace only its local test module binding.
old.x=x
class Tests(unittest.TestCase):
 def run_case(self,commands):return old.Tests().case([old.rt()],commands)
 def test_each_actual_timeout_origin_and_cleanup(self):
  labels=('pre-create-inventory','create','post-create-inventory','boot','bootstatus','post-boot-inventory','model','runtime')
  for i,label in enumerate(labels):
   with self.subTest(label=label):
    rows=old.boot_rows();args=rows[i][0];rows=rows[:i]+[(args,sp.TimeoutExpired([*x.SIM,*args],180 if label=='bootstatus' else 90 if label=='boot' else 45))]
    if i>=3:rows+=old.clean_rows()
    v,log,_=self.run_case(rows);self.assertEqual((v['boot'],v['origin'],v['originOutcome']),('timeout',label,'native-timeout'))
    self.assertEqual(v['cleanup'],'strict-confirmed' if i>=3 else 'not-created' if i==0 else 'unknown')
 def test_identity_rejection_and_cleanup_timeout_no_promotion(self):
  rows=old.boot_rows();rows[6]=(rows[6][0],b'wrong-model')
  v,_,_=self.run_case(rows[:7]+old.clean_rows());self.assertEqual((v['origin'],v['originOutcome'],v['cleanup']),('model','validation-rejected','strict-confirmed'))
  rows=old.boot_rows()+old.clean_rows()[:-1]+[(('list','devices','-j'),sp.TimeoutExpired([*x.SIM,'list','devices','-j'],60)),(('list','devices','-j'),old.inv())]
  v,_,_=self.run_case(rows);self.assertEqual((v['boot'],v['origin'],v['originOutcome'],v['cleanup']),('identity-only-cleanup-blocked','runtime','identity-verified','absence-only'));self.assertIn('final-inventory:native-timeout,final-inventory-retry:command-ok',v['cleanupTrace'])
 def test_success_and_unknown_ownership(self):
  v,_,_=self.run_case(old.boot_rows()+old.clean_rows());self.assertEqual((v['origin'],v['originOutcome'],v['cleanupOutcome']),('runtime','identity-verified','strict-confirmed'))
  self.assertEqual(v['cleanupTrace'],'shutdown:command-ok,delete:command-ok,final-inventory:command-ok')
  v,log,_=self.run_case(old.boot_rows()+[(('list','devices','-j'),old.inv('Booted','wrong'))]);self.assertEqual((v['cleanupOrigin'],v['cleanupOutcome']),('ownership-inventory','validation-rejected'));self.assertNotIn((('delete',old.u),60),log)
 def test_budget_before_after_and_unbound_timeout(self):
  for mode in ('before','after','unbound'):
   with self.subTest(mode=mode):
    calls=[];tick=[0.];reads=[];after_types=[0]
    def read(op):
     reads.append(op)
     return {'version':b'Xcode 27.3\nBuild version 27C47\n','sdk':b'27.3\n','runtimes':old.rt(),'types':old.listed()}[op]
    def now():
     if mode=='before' and reads and reads[-1]=='types':
      after_types[0]+=1
      if after_types[0]>=2:tick[0]=1310.
     return tick[0]
    def native(args,seconds):
     calls.append(args)
     if mode=='unbound':raise sp.TimeoutExpired('synthetic wrong command',seconds)
     tick[0]+=seconds+3
     return sp.CompletedProcess(args,0,old.inv(),b'')
    v=x.run(read,lambda:None,native,True,now=now,token='0123456789abcdef')
    self.assertEqual(v['origin'],'pre-create-inventory');self.assertEqual(v['originOutcome'],{'before':'budget-before-call','after':'budget-after-call','unbound':'native-timeout-unbound'}[mode]);self.assertEqual(len(calls),0 if mode=='before' else 1)
 def test_inherited_all_eight_semantic_gates(self):
  suite=unittest.defaultTestLoader.loadTestsFromTestCase(old.Tests);result=unittest.TestResult();suite.run(result);self.assertEqual(result.testsRun,8);self.assertTrue(result.wasSuccessful(),(result.failures,result.errors))
if __name__=='__main__':unittest.main()
