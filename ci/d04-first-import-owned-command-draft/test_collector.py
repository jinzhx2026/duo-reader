import os
from pathlib import Path
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

import collector as c
import source as s

REPO=Path(sys.argv.pop(1)).resolve()
def python(code):return [sys.executable,"-I","-c",code]
class Tests(unittest.TestCase):
    def test_actual_success_separate_pipes_and_strip(self):
        p=c.collect(python("import os;os.write(1,b'  good\\n');os.write(2,b'private')"),time.monotonic()+7,3)
        self.assertEqual((p.returncode,p.stdout,p.stderr),(0,b"  good\n",b"private"))
        self.assertEqual(c.command(python("print('  good  ')"),time.monotonic()+7,3),"good")
    def test_actual_nonzero_and_invalid_utf8_rejected(self):
        with self.assertRaisesRegex(ValueError,"failed/bound"):
            c.command(python("raise SystemExit(7)"),time.monotonic()+7,3)
        with self.assertRaises(UnicodeDecodeError):
            c.command(python("import os;os.write(1,b'\\xff')"),time.monotonic()+7,3)
    def test_admission_cannot_clamp_and_no_spawn(self):
        for deadline,maximum in ((100+6.999,5),(100+2,1),(101,float("nan")),(float("inf"),5),(111,0),(300,91),(300,True)):
            with self.assertRaises(c.AdmissionError):c.admitted(100,deadline,maximum)
        self.assertEqual(c.admitted(100,107,5),105)
        with patch.object(c.sp,"Popen") as pop:
            with self.assertRaises(c.AdmissionError):
                c.collect(python("pass"),time.monotonic()+2.9,1)
            pop.assert_not_called()
    def capture(self,code,maximum,exc):
        children=[]
        def start(*a,**k):
            p=c._POPEN(*a,**k);children.append(p);return p
        with patch.object(c.sp,"Popen",side_effect=start):
            with self.assertRaises(exc) as caught:
                c.collect(python(code),time.monotonic()+maximum+3,maximum)
        self.assertEqual(len(children),1)
        p=children[0]
        try:
            self.assertIsNotNone(p.returncode)
            with self.assertRaises(ChildProcessError):os.waitpid(p.pid,os.WNOHANG)
            return caught.exception
        finally:
            if p.poll() is None:p.kill();p.wait(timeout=2)
    def test_actual_timeout_owned_child_reaped(self):
        e=self.capture("import time;time.sleep(10)",.2,c.CommandTimeout)
        self.assertTrue(e.reaped)
    def test_actual_stdout_stderr_caps_and_reap(self):
        for fd,cap in ((1,c.STDOUT_CAP),(2,c.STDERR_CAP)):
            # Child remains alive until stopped; actual overflow is not a
            # fabricated completion or raw output publication.
            self.capture(f"import os,time; os.write({fd}, b'x'*{cap+1}); time.sleep(10)",3,c.OutputLimit)
    def test_actual_exact_pipe_limits(self):
        p=c.collect(python(f"import os;os.write(1,b'x'*{c.STDOUT_CAP});os.write(2,b'y'*{c.STDERR_CAP})"),time.monotonic()+7,3)
        self.assertEqual((len(p.stdout),len(p.stderr)),(c.STDOUT_CAP,c.STDERR_CAP))
    def test_unreaped_explicit_failure_owned_handle_mock(self):
        p=c._POPEN(python("import time;time.sleep(10)"),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            with patch.object(p,"poll",return_value=None),patch.object(p,"kill") as kill,patch.object(p,"wait",side_effect=subprocess.TimeoutExpired("local",2)):
                with self.assertRaises(c.UnreapedChild) as e:c.reap(p,time.monotonic()+3)
                self.assertIs(e.exception.child,p);self.assertFalse(e.exception.reaped);kill.assert_called_once()
        finally:p.kill();p.wait(timeout=2)
    def test_late_popen_rejected_and_reaped(self):
        children=[]
        def late(*a,**k):
            p=c._POPEN(*a,**k);children.append(p);time.sleep(.25);return p
        with patch.object(c.sp,"Popen",side_effect=late):
            with self.assertRaises(c.CommandTimeout):c.collect(python("import time;time.sleep(10)"),time.monotonic()+3,.1)
        self.assertEqual(len(children),1);self.assertIsNotNone(children[0].returncode)
    def test_exact_versioned_source_only(self):
        out=s.render(REPO)
        self.assertEqual(s.sha(out),s.POST)
        self.assertIn(b"from d04_first_owned_command import command\ndef inventory(deadline):",out)
        self.assertNotIn(b"min(maximum,left)",out)
        self.assertIn(b"def cleanup(self,deadline):",out)
        self.assertIn(b"def observe(self,pid,deadline,bundle=BUNDLE):",out)
        self.assertNotIn(b"killpg",Path(c.__file__).read_bytes())
if __name__=="__main__":unittest.main()
