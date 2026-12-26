import json
from pathlib import Path
import subprocess as sp
import tempfile
import unittest
from unittest.mock import patch, Mock
import ab

class BootTests(unittest.TestCase):
    def test_timeout_keeps_exact_stage_and_reason(self):
        result={}
        with patch.object(ab.sp,'run',side_effect=sp.TimeoutExpired('bootstatus',240)):
            with self.assertRaises(sp.TimeoutExpired):
                ab.boot_step(result,'status',['bootstatus'],240)
        self.assertEqual(result['stage'],'boot-status')
        self.assertEqual(result['bootSteps'][0]['status'],'timeout')
        self.assertGreaterEqual(result['bootSteps'][0]['seconds'],0)

    def test_boot_command_nonzero_does_not_establish_readiness(self):
        result={}
        with patch.object(ab.sp,'run',return_value=sp.CompletedProcess([],1,'','ignored')):
            self.assertEqual(ab.boot_step(result,'command',['boot'],90,True),'')
            with self.assertRaises(sp.CalledProcessError):
                ab.boot_step(result,'status',['bootstatus'],240)
        self.assertEqual([x['status'] for x in result['bootSteps']],['nonzero','nonzero'])

    def test_boot_identity_must_confirm(self):
        result={}
        ph=Mock()
        ph.confirm.side_effect=ValueError('wrong model')
        outputs=[sp.CompletedProcess([],0,x,'') for x in ('','','{"devices":{}}','wrong','27.3')]
        with patch.object(ab.sp,'run',side_effect=outputs):
            with self.assertRaises(ValueError):
                ab.boot_device('udid',result,ph)
        self.assertEqual(result['stage'],'boot-confirm')
        ph.confirm.assert_called_once_with({},'udid','com.apple.CoreSimulator.SimDeviceType.iPhone-17','wrong','27.3')

    def test_device_ready_and_fresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/'Devices'/'u'/'data'
            data.mkdir(parents=True)
            ph=Mock()
            ph.confirm.return_value={'dataPath':str(data)}
            outputs=[sp.CompletedProcess([],0,x,'') for x in ('','','{"devices":{}}','iPhone18,3','27.3','{}')]
            with patch.object(ab.sp,'run',side_effect=outputs):
                self.assertEqual(ab.boot_device('u',{},ph),data)

    def test_list_timeout_can_retry_once_without_skipping_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/"Devices"/"u"/"data"
            data.mkdir(parents=True)
            ph=Mock()
            ph.confirm.return_value={"dataPath":str(data)}
            result={}
            ok=lambda v: sp.CompletedProcess([],0,v,"")
            outputs=[ok(""),ok(""),sp.TimeoutExpired("list",60),
                     ok('{"devices":{}}'),ok("iPhone18,3"),ok("27.3"),ok("{}")]
            with patch.object(ab.sp,"run",side_effect=outputs) as proc:
                self.assertEqual(ab.boot_device("u",result,ph,retry_list=True),data)
            self.assertEqual([r["status"] for r in result["bootSteps"][2:4]],["timeout","ok"])
            self.assertEqual(result["bootSteps"][3]["step"],"list-retry")
            self.assertEqual(proc.call_args_list[3].kwargs["timeout"],120)
            ph.confirm.assert_called_once_with({},"u","com.apple.CoreSimulator.SimDeviceType.iPhone-17","iPhone18,3","27.3")

    def test_list_retry_does_not_mask_two_timeouts(self):
        ph=Mock()
        ok=sp.CompletedProcess([],0,"","")
        for enabled, expected_calls in ((False,3),(True,4)):
            result={}
            outputs=[ok,ok,sp.TimeoutExpired("list",60),sp.TimeoutExpired("list",120)]
            with patch.object(ab.sp,"run",side_effect=outputs) as proc:
                with self.assertRaises(sp.TimeoutExpired):
                    ab.boot_device("u",result,ph,retry_list=enabled)
                self.assertEqual(proc.call_count,expected_calls)
            self.assertEqual(result["bootSteps"][-1]["status"],"timeout")
            ph.confirm.assert_not_called()

    def test_existing_app_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/'Devices'/'u'/'data'
            data.mkdir(parents=True)
            ph=Mock()
            ph.confirm.return_value={'dataPath':str(data)}
            result={}
            outputs=[sp.CompletedProcess([],0,x,'') for x in ('','','{"devices":{}}','iPhone18,3','27.3',ab.BUNDLE)]
            with patch.object(ab.sp,'run',side_effect=outputs):
                with self.assertRaises(ValueError):
                    ab.boot_device('u',result,ph)
            self.assertEqual(result['stage'],'boot-freshness')

    def test_cleanup_requires_confirmed_absence(self):
        r={}
        with patch.object(ab,'text',side_effect=['','','{"devices":{"runtime":[{"udid":"u"}]}}']):
            ab.cleanup_device('u',r)
        self.assertFalse(r['cleanupConfirmed'])
        self.assertIn('cleanupVerify',r['missing'])
        r={}
        with patch.object(ab,'text',side_effect=['','','{"devices":{"runtime":[]}}']):
            ab.cleanup_device('u',r)
        self.assertTrue(r['cleanupConfirmed'])

    def test_cleanup_failure_not_erased_by_absence(self):
        r={}
        with patch.object(ab,'text',side_effect=['',sp.TimeoutExpired('delete',60),'{"devices":{}}']):
            ab.cleanup_device('u',r)
        self.assertFalse(r['cleanupConfirmed'])
        self.assertEqual(r['missing']['delete'],'TimeoutExpired')

    def test_b_requires_confirmed_cleanup(self):
        with tempfile.TemporaryDirectory() as t, patch.object(ab,'PROOF',Path(t)):
            self.assertTrue(ab.prior_arm_clean('A'))
            self.assertFalse(ab.prior_arm_clean('B'))
            a={'arm':'A','product':ab.ARMS['A'],'udid':'synthetic','cleanupBegins':1}
            f=Path(t)/'A.json'
            f.write_text(json.dumps(a))
            self.assertFalse(ab.prior_arm_clean('B'))
            a['cleanupConfirmed']=True
            f.write_text(json.dumps(a))
            self.assertTrue(ab.prior_arm_clean('B'))
            a['missing']={'delete':'TimeoutExpired'}
            f.write_text(json.dumps(a))
            self.assertFalse(ab.prior_arm_clean('B'))
            self.assertFalse(ab.run('B'))
            b=json.loads((Path(t)/'B.json').read_text())
            self.assertEqual(b['stage'],'blocked-by-cleanup')
            self.assertFalse(b['pass'])

if __name__=='__main__':
    unittest.main()
