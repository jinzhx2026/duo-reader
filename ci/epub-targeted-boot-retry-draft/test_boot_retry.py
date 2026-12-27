"""Exact target source transformation and isolated synthetic owned-process boot regressions."""
import importlib.util,json,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,Mock
ROOT=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("epub_boot_retry",HERE/"boot_retry.py");b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
UID="12345678-1234-1234-1234-123456789ABC"
class Tests(unittest.TestCase):
    def test_exact_derived_target_runner_only_boot_changed(self):
        t=b.module(ROOT,b.TARGET);old=t.run_source(ROOT);new=b.run_source(ROOT)
        self.assertEqual(b.sha(old),b.OLD_RUNNER);self.assertEqual(b.sha(new),b.NEW_RUNNER)
        oldtext=old.decode();newtext=new.decode();a="python3 -I -B - <<'BOOT_D09'\n";z="\nBOOT_D09\n"
        start=oldtext.index(a);finish=oldtext.index(z,start)+len(z)
        expected='python3 -I -B '+b.DIR+'/boot_retry.py boot --udid "$PHONE_UDID"\n'
        self.assertEqual(newtext,oldtext[:start]+expected+oldtext[finish:])
        sp.run(["bash","-n"],input=new,check=True)
        for marker in ('ab.cleanup_device','target.py compile','target.py record','target.py collect','target.py decode','target.py verify'):
            self.assertEqual(oldtext.count(marker),newtext.count(marker));self.assertGreaterEqual(newtext.count(marker),1)
    def test_owned_timeout_direct_process_reaped(self):
        # Isolated ordinary local sleep, never simctl or native UI.
        report={}
        with patch.object(b,"FIRST",0.05):
            with self.assertRaises(sp.TimeoutExpired):
                b.owned_status([sys.executable,"-c","import time; time.sleep(30)"],report,"status",.05)
        self.assertEqual(report["bootSteps"][0]["status"],"timeout")
        self.assertIs(report["bootSteps"][0]["ownedGroupReaped"],True)
    def test_owned_nonzero_and_unreaped_never_retry(self):
        report={}
        with patch.object(b,"FIRST",1):
            with self.assertRaises(sp.CalledProcessError):
                b.owned_status([sys.executable,"-c","raise SystemExit(7)"],report,"status",1)
        self.assertEqual(report["bootSteps"][0]["code"],7);self.assertEqual(report["bootSteps"][0]["status"],"nonzero")
        r={"bootSteps":[dict(step="command",status="ok",code=0,seconds=9)]}
        def bad(args,r,label,timeout):
            r["bootSteps"].append(dict(step=label,status="unreaped",seconds=240));raise RuntimeError("cannot establish group absence")
        with patch.object(b,"owned_status",side_effect=bad) as own:
            with self.assertRaises(RuntimeError):b.status_with_retry(UID,r,["xcrun","simctl"])
            self.assertEqual(own.call_count,1)
        # A real direct local process is killed but a failed absence check must
        # still refuse to classify the timeout as eligible for retry.
        report={}
        with patch.object(b,"FIRST",0.05),patch.object(b,"group_absent",return_value=False):
            with self.assertRaisesRegex(RuntimeError,"group still present"):
                b.owned_status([sys.executable,"-c","import time; time.sleep(30)"],report,"status",.05)
        self.assertEqual(report["bootSteps"][0]["status"],"unreaped")
        self.assertNotIn("ownedGroupReaped",report["bootSteps"][0])
    def test_retry_only_timeout_on_same_uuid_and_preserves_readiness(self):
        ab=b.derived_boot(ROOT)
        for statuses,bootcode,expected,success in ((["ok"],0,1,True),(["timeout","ok"],0,2,True),(["timeout","timeout"],0,2,False),(["nonzero"],0,1,False),(["timeout"],2,1,False)):
            with self.subTest(statuses=statuses,bootcode=bootcode),tempfile.TemporaryDirectory() as tmp:
                data=Path(tmp)/"Devices"/UID/"data";data.mkdir(parents=True)
                ph=Mock();ph.confirm.return_value={"dataPath":str(data)};result={};calls=[]
                def owned(args,r,label,timeout):
                    s=statuses[len(calls)];calls.append((args,label,timeout));r["bootSteps"].append(dict(step=label,status=s,ownedGroupReaped=True,seconds=240 if s=="timeout" else 1,**({"code":0 if s=="ok" else 1} if s!="timeout" else {})))
                    if s=="timeout":raise sp.TimeoutExpired(args,timeout)
                    if s=="nonzero":raise sp.CalledProcessError(1,args)
                outputs=[sp.CompletedProcess([],bootcode,"",""),*[sp.CompletedProcess([],0,x,"") for x in ('{"devices":{}}',"iPhone18,3","27.3","{}")]]
                with patch.object(b,"owned_status",side_effect=owned),patch.object(ab.sp,"run",side_effect=outputs) as proc:
                    if success:self.assertEqual(ab.boot_device(UID,result,ph,retry_list=True),data)
                    else:
                        with self.assertRaises((RuntimeError,sp.TimeoutExpired,sp.CalledProcessError)):ab.boot_device(UID,result,ph,retry_list=True)
                    self.assertEqual(proc.call_count,5 if success else 1)
                self.assertEqual(len(calls),expected)
                self.assertTrue(all(x[0]==["xcrun","simctl","bootstatus",UID,"-b"] for x in calls))
                self.assertEqual([x[2] for x in calls],[240,180] if expected==2 else [240])
                if success:ph.confirm.assert_called_once_with({},UID,"com.apple.CoreSimulator.SimDeviceType.iPhone-17","iPhone18,3","27.3")
                else:ph.confirm.assert_not_called()
    def test_postretry_list_retry_identity_and_existing_app_still_rejected(self):
        ab=b.derived_boot(ROOT)
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/"Devices"/UID/"data";data.mkdir(parents=True);ph=Mock();ph.confirm.return_value={"dataPath":str(data)}
            def owned(args,r,label,timeout):
                r["bootSteps"].append(dict(step=label,status="timeout" if label=="status" else "ok",ownedGroupReaped=True,seconds=240 if label=="status" else 1,**({} if label=="status" else {"code":0})))
                if label=="status":raise sp.TimeoutExpired(args,timeout)
            ok=lambda v:sp.CompletedProcess([],0,v,"")
            outputs=[ok(""),sp.TimeoutExpired("list",60),ok('{"devices":{}}'),ok("iPhone18,3"),ok("27.3"),ok(ab.BUNDLE)]
            report={}
            with patch.object(b,"owned_status",side_effect=owned),patch.object(ab.sp,"run",side_effect=outputs) as proc:
                with self.assertRaises(ValueError):ab.boot_device(UID,report,ph,retry_list=True)
            self.assertEqual([x["step"] for x in report["bootSteps"]],["command","status","status-retry","list","list-retry","model","runtime","freshness"])
            self.assertEqual(proc.call_args_list[2].kwargs["timeout"],120)
            ph.confirm.assert_called_once()
    def test_receiver_boot_marker_positive_negative(self):
        def step(n,status="ok",owned=False):
            return dict(step=n,status=status,seconds=240 if status=="timeout" else 1,**({"code":0} if status=="ok" else {}),**({"ownedGroupReaped":True} if owned else {}))
        def log(rows,uid=UID,ready=True,epoch=101):
            report=dict(uid=uid,policy=b.POLICY,stage="boot-freshness",bootSteps=rows,ready=ready,readyEpoch=epoch)
            return ("D09 DECODER_PREFLIGHT_OK {}\nD09_BOOT "+json.dumps(report)+"\nD09 enter 102.0\n").encode()
        direct=[step("command"),step("status",owned=True),*[step(n) for n in ("list","model","runtime","freshness")]]
        retry=[step("command"),step("status","timeout",True),step("status-retry",owned=True),step("list","timeout"),*[step(n) for n in ("list-retry","model","runtime","freshness")]]
        self.assertFalse(b.verify_boot(log(direct),UID)["retryUsed"]);self.assertTrue(b.verify_boot(log(retry),UID)["retryUsed"])
        bad=[dict(x) for x in retry];bad[1]["ownedGroupReaped"]=False
        short=[dict(x) for x in retry];short[1]["seconds"]=1
        for raw in (log(bad),log(short),log(retry,uid="AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA"),log(retry,ready=False),log(retry,epoch=103),log(retry)+log(retry),log(retry[:-1]),log(direct).replace(b.POLICY.encode(),b'old-policy')):
            with self.assertRaises((RuntimeError,ValueError)):b.verify_boot(raw,UID)
if __name__=="__main__":unittest.main()
