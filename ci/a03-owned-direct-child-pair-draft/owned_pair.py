"""Dormant A03 direct-child lifecycle only. No entrypoint or native authority."""
import math, re, signal, subprocess as sp, time
from dataclasses import dataclass

RECORDER_STOP=40
TEST_NORMAL=100
TEST_GRACE=75
TEST_TERM=15
REAP=2
RESERVE={"recorder":RECORDER_STOP+REAP,"xctest":TEST_GRACE+TEST_TERM+REAP}
CASE="DuoReaderUITests/ShelfAtlasTests/testShelfNaturalOpen"

class Denied(ValueError):pass
def need(ok):
    if not ok:raise Denied("owned direct child gate")

@dataclass(frozen=True)
class Result:
    settled:bool
    normal:bool
    reason:str
    code:object=None

def checked_commands(uid,recorder,test):
    need(type(uid) is str and re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}",uid))
    need(type(recorder) is tuple and len(recorder)==8 and all(type(x) is str for x in recorder))
    need(recorder[:5]==("/usr/bin/xcrun","simctl","io",uid,"recordVideo")
         and re.fullmatch(r"--display=[0-9]+",recorder[5]) and recorder[6]=="--codec=h264"
         and recorder[7].startswith("/") and recorder[7].endswith("/02-book.mp4"))
    need(type(test) is tuple and len(test)==11 and all(type(x) is str for x in test))
    need(test[:3]==("/usr/bin/xcodebuild","test-without-building","-xctestrun")
         and test[3].startswith("/") and test[3].endswith(".xctestrun")
         and test[4:9]==("-destination","platform=iOS Simulator,id="+uid,
                         "-parallel-testing-enabled","NO","-only-testing:"+CASE)
         and test[9]=="-resultBundlePath" and test[10].startswith("/") and test[10].endswith(".xcresult"))
    # Exact full argv and executable role must already be approved by the caller,
    # including physical Apple tool attestation, fresh plan/output and case flags.
    return {"recorder":recorder,"xctest":test}

class OwnedPair:
    def __init__(self,uid,recorder,test,deadline,*,now=time.monotonic,factory=sp.Popen):
        self.expected=checked_commands(uid,recorder,test)
        self.now=now; self.last=now(); self.deadline=deadline
        need(type(deadline) in (float,int) and type(self.last) in (int,float) and math.isfinite(self.last)
             and math.isfinite(deadline) and 0<deadline-self.last<=1320)
        self.factory=factory; self.handles={}; self.results={}; self.test_normal_attempt=False
    def stamp(self):
        t=self.now();need(type(t) in (int,float) and math.isfinite(t) and t>=self.last);self.last=t;return t
    def remaining(self,except_role=None):
        return sum(RESERVE[r] for r in self.handles if r not in self.results and r!=except_role)
    def admit(self,seconds,*,except_role=None,extra=0):
        need(type(seconds) in (int,float) and seconds>=0 and math.isfinite(seconds))
        need(self.stamp()+seconds+self.remaining(except_role)+extra<=self.deadline)
    def start(self,role,argv,*,cwd,env,stdout,stderr):
        need(role in self.expected and role not in self.handles and argv==self.expected[role])
        need(role!="recorder" or self.alive("xctest"))
        need(type(cwd) is str and cwd.startswith("/") and type(env) is dict)
        need(stdout is not None and stderr is not None and stdout!=sp.PIPE and stderr!=sp.PIPE)
        self.admit(0,extra=RESERVE[role])
        # No shell, no inherited stdin, no killpg/name lookup. The caller must
        # attest actual fixed env/cwd/private bounded log sinks, before start.
        p=self.factory(argv,cwd=cwd,env=env,stdin=sp.DEVNULL,stdout=stdout,stderr=stderr,close_fds=True)
        self.handles[role]=p
        self.admit(0) # a late Popen still leaves its exact owned handle for cleanup
    def alive(self,role):
        return role in self.handles and role not in self.results and self.handles[role].poll() is None
    def _finish(self,role,normal,reason):
        p=self.handles[role]
        code=p.poll()
        try: settled=code is not None and self.stamp()<=self.deadline
        except Denied: settled=False
        result=Result(settled,settled and normal and code==0,reason,code if settled else None)
        # Never silently convert an unreaped handle into settled status.
        self.results[role]=result
        return result
    def _wait(self,role,cap,*,extra=0):
        self.admit(cap,except_role=role,extra=extra)
        p=self.handles[role];begin=self.stamp()
        try: p.wait(timeout=cap)
        except sp.TimeoutExpired:return False
        if self.stamp()>begin+cap:return False
        return p.poll() is not None
    def _kill_reap(self,role):
        p=self.handles[role]
        if p.poll() is not None:return self._finish(role,False,"already-exited")
        try:
            self.admit(REAP,except_role=role)
            p.kill()
            if self._wait(role,REAP):return self._finish(role,False,"killed-reaped")
        except (Denied,OSError,sp.SubprocessError,KeyboardInterrupt):pass
        return self._finish(role,False,"reap-unconfirmed")
    def stop_recorder(self,*,action_complete=False):
        role="recorder";need(role in self.handles and role not in self.results and type(action_complete) is bool)
        action_complete=action_complete and self.alive("xctest")
        p=self.handles[role]
        if p.poll() is not None:return self._finish(role,False,"early-exit")
        try:
            self.admit(RECORDER_STOP,except_role=role,extra=REAP)
            p.send_signal(signal.SIGINT)
            if self._wait(role,RECORDER_STOP,extra=REAP):
                return self._finish(role,action_complete and self.alive("xctest"),"sigint-finished")
        except (Denied,OSError,sp.SubprocessError,KeyboardInterrupt):pass
        # Timeout/abnormal teardown can never certify an uninterrupted original.
        return self._kill_reap(role)
    def wait_test_normal(self):
        role="xctest";need(role in self.handles and role not in self.results and not self.test_normal_attempt
                           and self.results.get("recorder",Result(False,False,"missing")).normal is True)
        self.test_normal_attempt=True
        if self._wait(role,TEST_NORMAL,extra=RESERVE[role]):
            return self._finish(role,True,"test-finished")
        return Result(False,False,"test-timeout")
    def stop_test(self):
        role="xctest";need(role in self.handles and role not in self.results)
        p=self.handles[role]
        if p.poll() is not None:return self._finish(role,False,"already-exited")
        try:
            if self._wait(role,TEST_GRACE,extra=TEST_TERM+REAP):
                return self._finish(role,False,"grace-exit")
            self.admit(TEST_TERM,except_role=role,extra=REAP)
            p.terminate()
            if self._wait(role,TEST_TERM,extra=REAP):
                return self._finish(role,False,"terminated-reaped")
        except (Denied,OSError,sp.SubprocessError,KeyboardInterrupt):pass
        return self._kill_reap(role)
    def close(self):
        # Independently attempt each still-owned handle once. No retry or
        # replacement after a terminal outcome, even when reap is unconfirmed.
        outcomes={}
        for role,stop in (("recorder",self.stop_recorder),("xctest",self.stop_test)):
            if role not in self.handles:continue
            if role in self.results:outcomes[role]=self.results[role];continue
            try:outcomes[role]=stop()
            except (Denied,OSError,sp.SubprocessError,KeyboardInterrupt):
                outcomes[role]=Result(False,False,"cleanup-unconfirmed")
                self.results[role]=outcomes[role]
        return outcomes
    def both_direct_settled(self):
        return set(self.handles)==set(self.results)=={"recorder","xctest"} and all(x.settled for x in self.results.values())
