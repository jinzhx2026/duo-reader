import os
import signal
import subprocess
import sys
import threading
import time
import unittest
from deadline import *


class DeadlineTests(unittest.TestCase):
    def test_exact_absolute_reserves(self):
        p=Plan(7200,300,300,60,240,240).timeline(100)
        self.assertEqual((p.active_end,p.cleanup_end,p.seal_end,p.upload_end),(6040,6340,6640,7000))
        self.assertEqual(p.admit("active",6000,40),(6040,6100))
        with self.assertRaises(BudgetError): p.admit("active",6001,40)
        self.assertEqual(p.admit("cleanup",6300,40),(6340,6400))
        self.assertEqual(p.admit("seal",6600,40),(6640,6700))

    def test_60m_cannot_admit_known_native_allowances(self):
        # Runtime 690 + exact compile 300 + boot 660 + recorder four
        # handshakes 2600 + decode 420, before builds/reserves.
        known=690+300+660+4*650+420
        self.assertEqual(known,4670)
        p=Plan(3600,180,180,60,180,180).timeline(0)
        with self.assertRaisesRegex(BudgetError,"insufficient"):
            p.admit("active",0,known)

    def test_invalid_full_allowance_and_plan(self):
        for n in (0,-1,True,float("nan"),float("inf")):
            with self.assertRaises(BudgetError): Plan(100,1,1,1,1,1).timeline(0).admit("active",0,n)
        with self.assertRaises(BudgetError): Plan(10,2,2,2,2,2).timeline()
        with self.assertRaises(BudgetError): Plan(100,1,1,1,1,1).timeline(float("nan"))

    def timeline(self):
        return Plan(20,1,1,1,1,1).timeline()

    def run(self,*args,**kwargs):
        return super().run(*args,**kwargs)

    def group(self,code,*,allowance=1,cancel=None,stdout=subprocess.DEVNULL,phase="active"):
        return run_group([sys.executable,"-B","-c",code],self.timeline(),phase,allowance,
            term_grace=.1,reap_reserve=.5,no_detached_children=True,cancel=cancel,stdout=stdout)

    @unittest.skipUnless(supported(),"POSIX unreaped-child observation unavailable")
    def test_natural_exit_and_nonzero(self):
        self.assertEqual(self.group("raise SystemExit(0)"),Result("completed",0,(),True))
        self.assertEqual(self.group("raise SystemExit(3)"),Result("failed",3,(),True))

    @unittest.skipUnless(supported(),"POSIX unreaped-child observation unavailable")
    def test_contract_and_admission_fail_before_launch(self):
        with self.assertRaisesRegex(BudgetError,"contract"):
            run_group([sys.executable,"-c","raise SystemExit(0)"],self.timeline(),"active",1,
                      term_grace=.1,reap_reserve=.5)
        with self.assertRaisesRegex(BudgetError,"insufficient"):
            self.group("raise SystemExit(0)",allowance=60)

    @unittest.skipUnless(supported(),"POSIX unreaped-child observation unavailable")
    def test_term_ignoring_group_uses_kill_only_owned_group(self):
        unrelated=subprocess.Popen([sys.executable,"-B","-c","import time;time.sleep(5)"],start_new_session=True)
        try:
            start=time.monotonic()
            r=self.group("import signal,time;signal.signal(signal.SIGTERM,signal.SIG_IGN);time.sleep(5)",allowance=.25)
            self.assertEqual(r,Result("deadline",-signal.SIGKILL,("TERM","KILL"),True))
            self.assertLess(time.monotonic()-start,1.5)
            self.assertIsNone(unrelated.poll())
        finally:
            unrelated.terminate();unrelated.wait(timeout=2)

    @unittest.skipUnless(supported(),"POSIX unreaped-child observation unavailable")
    def test_leader_term_exit_does_not_leave_same_group_descendant(self):
        # Leader defaults to TERM, child ignores TERM but keeps inherited
        # stdout pipe open. EOF demonstrates both writers gone after KILL.
        readfd,writefd=os.pipe()
        code=("import subprocess,sys,time;"
              "subprocess.Popen([sys.executable,'-B','-c','import signal,time;signal.signal(signal.SIGTERM,signal.SIG_IGN);print(\"child ready\",flush=True);time.sleep(5)']);"
              "time.sleep(5)")
        try:
            r=self.group(code,allowance=.35,stdout=writefd)
            self.assertEqual(r.state,"deadline")
            self.assertEqual(r.signals,("TERM","KILL"))
        finally:
            os.close(writefd)
        try:
            import select
            self.assertTrue(select.select([readfd],[],[],1)[0])
            self.assertIn(b"child ready",os.read(readfd,4096))
            self.assertTrue(select.select([readfd],[],[],1)[0])
            self.assertEqual(os.read(readfd,4096),b"")
        finally:
            os.close(readfd)

    @unittest.skipUnless(supported(),"POSIX unreaped-child observation unavailable")
    def test_cancellation_stops_active_but_allows_reserved_failure_cleanup(self):
        flag=CancelFlag()
        timer=threading.Timer(.15,flag.request);timer.start()
        try:
            r=self.group("import time;time.sleep(5)",allowance=3,cancel=flag)
        finally:
            timer.cancel();timer.join()
        self.assertEqual(r.state,"cancelled")
        self.assertEqual(r.signals,("TERM","KILL"))
        self.assertTrue(r.reaped)
        self.assertEqual(self.group("raise SystemExit(0)",cancel=flag).state,"cancelled")
        self.assertEqual(self.group("raise SystemExit(0)",cancel=flag,phase="cleanup").state,"completed")

    def test_cleanup_must_use_registered_uuid_and_complete_listing(self):
        key="11111111-1111-1111-1111-111111111111"
        runtime="com.apple.CoreSimulator.SimRuntime.iOS-27-3"
        found={"devices":{runtime:[{"udid":key}]}}
        absent={"devices":{runtime:[]}}
        self.assertIs(cleanup_state("not_attempted"),Cleanup.NOT_STARTED)
        self.assertIs(cleanup_state("creation_attempted"),Cleanup.UNKNOWN)
        self.assertIs(cleanup_state("created_registered",key,None,runtime),Cleanup.UNKNOWN)
        self.assertIs(cleanup_state("created_registered",key,{"devices":{}},runtime),Cleanup.UNKNOWN)
        self.assertIs(cleanup_state("created_registered",key,found,runtime),Cleanup.UNKNOWN)
        self.assertIs(cleanup_state("created_registered",key,absent,runtime),Cleanup.ABSENCE_CONFIRMED)
        self.assertIs(cleanup_state("created_registered","bad",absent,runtime),Cleanup.UNKNOWN)

    def test_no_pass_for_unknown_cancelled_or_incomplete_native_evidence(self):
        good=Result("completed",0,(),True)
        self.assertEqual(seal_result(good,True,Cleanup.ABSENCE_CONFIRMED,False),"pass")
        for bad in (Result("deadline",0,("TERM","KILL"),True),Result("unknown",None,(),False),
                    Result("cancelled",0,(),True),Result("failed",1,(),True)):
            self.assertEqual(seal_result(bad,True,Cleanup.ABSENCE_CONFIRMED,False),"fail")
        for cleanup in (Cleanup.UNKNOWN,Cleanup.NOT_STARTED):
            self.assertEqual(seal_result(good,True,cleanup,False),"fail")
        self.assertEqual(seal_result(good,False,Cleanup.ABSENCE_CONFIRMED,False),"fail")
        self.assertEqual(seal_result(good,True,Cleanup.ABSENCE_CONFIRMED,True),"fail")


if __name__=="__main__":
    unittest.main()
