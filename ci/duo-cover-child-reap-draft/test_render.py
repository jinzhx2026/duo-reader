import pathlib
import select
import signal
import subprocess as sp
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import render

REPO=pathlib.Path(sys.argv.pop(1))
REF="74d81b9aeb6c44affd3c207bdcfada54c980caf1"
RAW=sp.check_output(["git","--no-replace-objects","-C",str(REPO),"show",REF+":ci/record_shelf76.py"],timeout=20)
SOURCE=render.render(RAW)
M=types.ModuleType("isolated_shelf76");exec(compile(SOURCE,"record_shelf76.py","exec"),M.__dict__)

class Fake:
    def __init__(self, waits, code=None, race=False):
        self.waits=list(waits);self.returncode=code;self.race=race;self.calls=[]
    def poll(self):return self.returncode
    def send_signal(self,sig):
        self.calls.append(("signal",sig))
        if self.race:self.returncode=0;raise ProcessLookupError
    def kill(self):self.calls.append(("kill",))
    def terminate(self):self.calls.append(("terminate",))
    def wait(self,*,timeout):
        self.calls.append(("wait",timeout)); expected,result=self.waits.pop(0)
        if expected!=timeout:raise AssertionError("unexpected timeout")
        if result=="timeout":raise sp.TimeoutExpired("fake",timeout)
        self.returncode=result;return result

class Tests(unittest.TestCase):
    def test_source_exact_reversible_and_noncover_branch(self):
        self.assertEqual(render.sha(SOURCE),"746fceb68556382c3748a2e925503292010f98f43b23022b314c30d911c60857")
        self.assertEqual(M.selected_clips(["-only-testing:DuoReaderUITests/ShelfAtlasTests/testShelfNaturalOpen"]),("02-book",))
        self.assertEqual(M.selected_clips(["-only-testing:DuoReaderUITests/ShelfAtlasTests/testShelfTurn76"]),("01-enter","02-book","03-turn76"))
        a=SOURCE
        for old,new in reversed(render.transforms()):a=render.once(a,new,old)
        self.assertEqual(a,RAW)
        with self.assertRaises(ValueError):render.render(RAW+b"\n")
    def test_recorder_normal_and_raced_exit(self):
        for race in (False,True):
            p=Fake([(40,0)],race=race)
            with patch.object(M.sp,"Popen",Fake):
                self.assertEqual(M._cover_stop_recorder(p), (not race,False,True))
            self.assertEqual(p.calls,[("signal",signal.SIGINT),("wait",40)])
    def test_recorder_forced_and_unreaped(self):
        for result,settled in ((-9,True),("timeout",False)):
            p=Fake([(40,"timeout"),(2,result)])
            with patch.object(M.sp,"Popen",Fake):
                self.assertEqual(M._cover_stop_recorder(p),(True,True,settled))
            self.assertEqual(p.calls,[("signal",signal.SIGINT),("wait",40),("kill",),("wait",2)])
    def test_test_wait_and_terminate_preserved(self):
        for waits,calls in (([(75,0)],[("wait",75)]),
                            ([(75,"timeout"),(15,0)],[("wait",75),("terminate",),("wait",15)])):
            p=Fake(waits)
            with patch.object(M.sp,"Popen",Fake):M._cover_finish_test(p)
            self.assertEqual(p.calls,calls)
    def test_test_second_timeout_fails_even_when_reaped(self):
        for result,expected in ((-9,"forced"),("timeout","unconfirmed")):
            p=Fake([(75,"timeout"),(15,"timeout"),(2,result)])
            with patch.object(M.sp,"Popen",Fake),self.assertRaisesRegex(RuntimeError,expected):M._cover_finish_test(p)
            self.assertEqual(p.calls,[("wait",75),("terminate",),("wait",15),("kill",),("wait",2)])
    def test_cover_clip_negative_path_never_acks_end(self):
        # Synthetic marker/file only: exercise actual rendered call site,
        # not a fake native receipt or positive recording.
        for final,expected in ((0,"forced"),("timeout","unconfirmed")):
            class Recorder(Fake):
                def __init__(self,args,*,stdout,**kwargs):
                    super().__init__([(40,"timeout"),(2,final)])
                    pathlib.Path(args[-1]).write_bytes(b"synthetic")
                    stdout.write("Recording started");stdout.flush()
            with tempfile.TemporaryDirectory() as d:
                folder=pathlib.Path(d)
                start=folder/"02-book.start";start.write_text("1")
                end=folder/"02-book.end";end.write_text("2")
                active=Fake([])
                with patch.object(M,"OUT",folder),patch.object(M.sp,"Popen",Recorder),patch.object(M.time,"sleep"),patch.object(M,"wait_for",return_value=end):
                    with self.assertRaisesRegex(RuntimeError,expected):
                        M.clip("02-book",["fake"],"0",active,start,cover_only=True)
                self.assertTrue(start.with_name(start.name+".ack").is_file())
                self.assertFalse(end.with_name(end.name+".ack").exists())
    def test_already_exited_and_nonhandle(self):
        p=Fake([],code=0)
        with patch.object(M.sp,"Popen",Fake):
            self.assertFalse(M._cover_signal(p,"kill"))
            M._cover_finish_test(p)
            with self.assertRaisesRegex(RuntimeError,"owned direct child"):M._cover_signal(42,"kill")
        self.assertEqual(p.calls,[])
    @staticmethod
    def child(ignore=False):
        body=("import signal,time,sys;"
              "signal.signal(signal.SIGINT,signal.SIG_IGN);" if ignore else
              "import signal,time,sys;signal.signal(signal.SIGINT,lambda *_:sys.exit(0));")
        body+="signal.signal(signal.SIGTERM,signal.SIG_IGN);print('ready',flush=True);time.sleep(60)"
        p=sp.Popen([sys.executable,"-u","-c",body],stdout=sp.PIPE,stderr=sp.DEVNULL)
        if p.stdout not in select.select([p.stdout],[],[],3)[0] or p.stdout.readline()!=b"ready\n":
            p.kill();p.wait(timeout=2);p.stdout.close();raise AssertionError("disposable child not ready")
        return p
    @staticmethod
    def dispose(p):
        if p.poll() is None:p.kill();p.wait(timeout=2)
        p.stdout.close()
    def test_actual_disposable_child_normal_interrupt(self):
        p=self.child()
        try:
            self.assertEqual(M._cover_stop_recorder(p),(True,False,True))
            self.assertEqual(p.returncode,0)
        finally:self.dispose(p)
    def test_actual_disposable_child_kill_after_modeled_timeout(self):
        p=self.child(ignore=True);wait=p.wait
        try:
            def bounded(*,timeout):
                if timeout==40:raise sp.TimeoutExpired("simulated expiry",timeout)
                return wait(timeout=timeout)
            with patch.object(p,"wait",side_effect=bounded):
                self.assertEqual(M._cover_stop_recorder(p),(True,True,True))
            self.assertEqual(p.returncode,-signal.SIGKILL)
        finally:self.dispose(p)
    def test_actual_disposable_test_kill_after_modeled_two_timeouts(self):
        p=self.child(ignore=True);wait=p.wait
        try:
            def bounded(*,timeout):
                if timeout in (75,15):raise sp.TimeoutExpired("simulated expiry",timeout)
                return wait(timeout=timeout)
            with patch.object(p,"wait",side_effect=bounded), self.assertRaisesRegex(RuntimeError,"forced"):
                M._cover_finish_test(p)
            self.assertEqual(p.returncode,-signal.SIGKILL)
        finally:self.dispose(p)
if __name__=="__main__":unittest.main()
