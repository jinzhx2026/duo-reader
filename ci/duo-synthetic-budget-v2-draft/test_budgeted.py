from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Timer
import os
import signal
import sys
import unittest
import budgeted
from budgeted import Budget, TOTAL, HELD, FAILED, capture, same_regular
from unittest.mock import patch

class Bounds(unittest.TestCase):
    def run_py(self,budget,body,seconds=1):
        with TemporaryDirectory() as p:
            return capture(budget,(sys.executable,"-I","-B","-c",body),env={},cwd=p,seconds=seconds)
    def test_both_below_cap_but_combined_held(self):
        b=Budget(6,1)
        self.assertEqual(self.run_py(b,f"import os;os.write(1,b'x'*{TOTAL//2});os.write(2,b'y'*{TOTAL//2+1})"),HELD)
        self.assertTrue(b.terminal)
        self.assertEqual(self.run_py(b,"raise SystemExit(9)"),HELD)
    def test_combined_below_cap_and_no_overread(self):
        b=Budget(6,1)
        status,n,a,c=self.run_py(b,f"import os;os.write(1,b'a'*{TOTAL//2});os.write(2,b'b'*{TOTAL//2-1})")
        self.assertEqual((status,n,len(a)+len(c)),("complete",0,TOTAL-1))
    def test_two_success_shaped_calls_share_stream_budget(self):
        b=Budget(6,1)
        good="import os;os.write(1,b'x'*392000);os.write(2,b'y'*392000)"
        self.assertEqual(self.run_py(b,good)[0],"complete")
        self.assertEqual(b.stream_used,784000)
        self.assertEqual(self.run_py(b,good),HELD)
        self.assertEqual(b.stream_used,TOTAL)
        self.assertEqual(self.run_py(b,"raise SystemExit(8)"),HELD)
    def test_rc7_held_discards_and_next_child_not_started(self):
        b=Budget(6,1)
        self.assertEqual(self.run_py(b,"import os;os.write(1,b'x');raise SystemExit(7)"),FAILED)
        self.assertTrue(b.terminal)
        with patch.object(budgeted.subprocess,"Popen",side_effect=AssertionError("must not spawn")):
            self.assertEqual(self.run_py(b,"raise SystemExit(8)"),HELD)
    def test_shared_identity_budget_before_read(self):
        with TemporaryDirectory() as t:
            f=Path(t)/"f";f.write_bytes(b"exact");f.chmod(0o600)
            d=os.open(t,os.O_RDONLY|os.O_DIRECTORY)
            b=Budget(6,1)
            try:
                with patch.object(budgeted,"IDENTITY_TOTAL",8):
                    self.assertEqual(same_regular(b,d,"f",uid=os.getuid(),cap=5,seconds=1)[0][2],5)
                    with patch.object(budgeted.os,"read",side_effect=AssertionError("must not read")):
                        with self.assertRaises(ValueError):same_regular(b,d,"f",uid=os.getuid(),cap=5,seconds=1)
                    self.assertEqual(b.identity_reserved,5)
                    self.assertTrue(b.terminal)
            finally:os.close(d)
    def test_one_shared_epoch_cannot_reset(self):
        b=Budget(1,.7)
        self.assertEqual(self.run_py(b,"import time;time.sleep(.4)"),HELD)
        self.assertEqual(self.run_py(b,"raise SystemExit(8)"),HELD)
    def test_sigint_reap_and_no_more(self):
        b=Budget(5,1)
        old=signal.getsignal(signal.SIGINT);b.install()
        t=Timer(.15,lambda:os.kill(os.getpid(),signal.SIGINT));t.start()
        try:
            self.assertEqual(self.run_py(b,"import os,time;os.write(1,b'secret');time.sleep(3)"),HELD)
            self.assertTrue(b.interrupted and b.terminal)
            self.assertEqual(self.run_py(b,"raise SystemExit(3)"),HELD)
        finally:
            t.cancel();t.join()
            signal.signal(signal.SIGINT,old)
            signal.signal(signal.SIGTERM,signal.SIG_DFL)
    def test_owned_identity_and_failure_terminal(self):
        with TemporaryDirectory() as t:
            p=Path(t)/"input";p.write_bytes(b"here");p.chmod(0o600)
            d=os.open(t,os.O_RDONLY|os.O_DIRECTORY)
            b=Budget(6,1)
            try:
                self.assertEqual(same_regular(b,d,"input",uid=os.getuid(),cap=4,seconds=1)[0][2],4)
                (Path(t)/"alias").symlink_to("input")
                with self.assertRaises(OSError):same_regular(b,d,"alias",uid=os.getuid(),cap=4,seconds=1)
                with self.assertRaises(TimeoutError):same_regular(b,d,"input",uid=os.getuid(),cap=4,seconds=1)
            finally:os.close(d)
