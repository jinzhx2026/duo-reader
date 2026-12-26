import json, subprocess, unittest
from unittest.mock import Mock,patch
import cleanup as c
U='12345678-1234-1234-1234-123456789abc'
V='22345678-1234-1234-1234-123456789abc'
def inv(*rows):return json.dumps({'devices':{c.RUNTIME:list(rows)}})
def ok(value=''):return subprocess.CompletedProcess([],0,value,'')
def timeout():return subprocess.TimeoutExpired('simctl',60)
class Tests(unittest.TestCase):
    def run_case(self,outputs):
        run=Mock(side_effect=outputs); r=c.cleanup(U,run,now=lambda:0)
        for call in run.call_args_list:
            command=call.args[0]
            self.assertIn(command,[c.SIM+['shutdown',U],c.SIM+['delete',U],c.SIM+['list','devices','-j']])
            self.assertLessEqual(call.kwargs['timeout'],60)
        return r,run
    def test_normal(self):
        r,_=self.run_case([ok(),ok(),ok(inv({'udid':V,'state':'Booted'}))]);self.assertTrue(r['cleanupConfirmed']);self.assertEqual(r['observations']['cleanupVerify'],'absent')
    def test_shutdown_distinct_observation_does_not_relabel(self):
        r,_=self.run_case([timeout(),ok(inv({'udid':U,'state':'Shutdown'})),ok(),ok(inv())]);self.assertFalse(r['cleanupConfirmed']);self.assertTrue(r['shutdownStateObserved']);self.assertEqual(r['observations']['shutdownVerify'],'Shutdown');self.assertTrue(r['cleanupAbsenceConfirmed']);self.assertEqual(r['steps']['shutdown'],'TimeoutExpired')
        for state in ('Booted','Shutting Down',None):
            r,_=self.run_case([timeout(),ok(inv(*([] if state is None else [{'udid':U,'state':state}]))),ok(),ok(inv())]);self.assertFalse(r['cleanupConfirmed']);self.assertTrue(r['cleanupAbsenceConfirmed'])
    def test_delete_failure_not_erased(self):
        r,_=self.run_case([ok(),timeout(),ok(inv())]);self.assertFalse(r['cleanupConfirmed']);self.assertTrue(r['cleanupAbsenceConfirmed'])
    def test_final_verify_retries_only_timeout(self):
        r,run=self.run_case([ok(),ok(),timeout(),ok(inv())]);self.assertFalse(r['cleanupConfirmed']);self.assertTrue(r['cleanupAbsenceConfirmed']);self.assertEqual(run.call_count,4)
        r,_=self.run_case([ok(),ok(),timeout(),timeout()]);self.assertFalse(r['cleanupConfirmed']);self.assertFalse(r['cleanupAbsenceConfirmed']);self.assertEqual(r['observations']['cleanupVerifyRetry'],'unknown')
    def test_malformed_inventory_no_false_absence(self):
        for raw in ('{}','{"devices":{}}','{"devices":{"'+c.RUNTIME+'":[],"'+c.RUNTIME+'":[]}}',inv({'udid':'bad'}),inv({'udid':U,'state':'Shutdown'}),inv({'udid':V},{'udid':V.upper()}),json.dumps({'devices':{c.RUNTIME:[], 'other':[{'udid':U,'state':'Shutdown'}]}})):
            r,_=self.run_case([ok(),ok(),ok(raw)]);self.assertFalse(r['cleanupConfirmed'],raw)
    def test_invalid_uuid_no_commands(self):
        run=Mock()
        with self.assertRaises(ValueError):c.cleanup('all',run)
        run.assert_not_called()
    def test_late_and_regressing_clock(self):
        for times in ([0,0,1,1,2,2,281],[0,0,1,1,2,2,1]):
            clock=Mock(side_effect=times+[times[-1]]);run=Mock(side_effect=[ok(),ok(),ok(inv())]);r=c.cleanup(U,run,now=clock)
            self.assertFalse(r['cleanupConfirmed']);self.assertFalse(r['cleanupAbsenceConfirmed'])
    def test_post_inventory_validation_deadline_and_final_cutoff(self):
        for after in (281,float('nan'),-1):
            clock=[0];base=c.inventory_state
            def parsed(raw,fresh):
                value=base(raw,fresh);clock[0]=after;return value
            with patch.object(c,'inventory_state',side_effect=parsed):
                r=c.cleanup(U,Mock(side_effect=[ok(),ok(),ok(inv())]),now=lambda:clock[0])
            self.assertFalse(r['cleanupConfirmed']);self.assertFalse(r['cleanupAbsenceConfirmed']);self.assertEqual(r['observations']['cleanupVerify'],'unknown')
        # Earlier valid observation can survive final accounting as a neutral fact only.
        clock=Mock(side_effect=[0,0,1,1,2,2,3,3,281])
        r=c.cleanup(U,Mock(side_effect=[ok(),ok(),ok(inv())]),now=clock)
        self.assertFalse(r['cleanupConfirmed']);self.assertTrue(r['cleanupAbsenceConfirmed']);self.assertEqual(r['steps']['finalCutoff'],'late')
    def test_unrelated_missing_unknown_state(self):
        for row in ({'udid':V},{'udid':V,'state':'Mystery'}):
            r,_=self.run_case([ok(),ok(),ok(inv(row))]);self.assertFalse(r['cleanupConfirmed'])
    def test_size_and_invalid_utf8_fail_closed_continue(self):
        for bad in (ok(b'\xff'),ok('x'*(c.OUTPUT_LIMIT+1)),subprocess.CompletedProcess([],0,'','x'*(c.OUTPUT_LIMIT+1)),UnicodeDecodeError('utf-8',b'\xff',0,1,'bad')):
            r,run=self.run_case([bad,ok(),ok(inv())]);self.assertFalse(r['cleanupConfirmed']);self.assertTrue(r['cleanupAbsenceConfirmed']);self.assertEqual(run.call_count,3)
    def test_actual_bounded_stream_helper(self):
        import sys
        for fd in ('stdout','stderr'):
            with self.assertRaises(c.OutputLimit):c.bounded_run([sys.executable,'-c',f'import sys;sys.{fd}.write("x"*({c.OUTPUT_LIMIT}+1))'],timeout=5,check=True,capture_output=True,text=True)
        x=c.bounded_run([sys.executable,'-c','print("ok")'],timeout=5,check=True,capture_output=True,text=True);self.assertEqual(x.stdout,b'ok\n')
if __name__=='__main__':unittest.main()
