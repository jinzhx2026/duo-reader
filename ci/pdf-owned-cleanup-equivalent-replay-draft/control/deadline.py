"""Dormant in-process deadline and process-group supervisor; no native wiring."""
from dataclasses import dataclass
from enum import Enum
import math
import os
import signal
import subprocess
import time
import uuid


class BudgetError(RuntimeError):
    pass


@dataclass(frozen=True)
class Plan:
    job: int
    setup_margin: int
    upload: int
    stop: int          # reserved separately for active, cleanup and seal
    cleanup: int
    seal: int

    def timeline(self, t0=None):
        vals=(self.job,self.setup_margin,self.upload,self.stop,self.cleanup,self.seal)
        if any(type(n) is not int or n<=0 for n in vals):
            raise BudgetError("positive explicit second budgets required")
        active=self.job-self.setup_margin-self.upload-self.cleanup-self.seal-3*self.stop
        if active<=0:
            raise BudgetError("no active allowance")
        start=time.monotonic() if t0 is None else t0
        if type(start) not in (int,float) or not math.isfinite(start):
            raise BudgetError("finite monotonic clock required")
        a=start+active
        c=a+self.stop+self.cleanup
        s=c+self.stop+self.seal
        return Timeline(a,c,s,s+self.stop+self.upload,self.stop)


@dataclass(frozen=True)
class Timeline:
    active_end: float
    cleanup_end: float
    seal_end: float
    upload_end: float
    stop: int

    def phase(self,name):
        if name=="active": return self.active_end
        if name=="cleanup": return self.cleanup_end
        if name=="seal": return self.seal_end
        raise BudgetError("unknown supervised phase")

    def admit(self,name,now,allowance):
        if type(allowance) not in (int,float) or not math.isfinite(allowance) or allowance<=0:
            raise BudgetError("reviewed full phase allowance required")
        end=now+allowance
        if end>self.phase(name):
            raise BudgetError("insufficient remaining budget for full phase")
        return end, end+self.stop


class CancelFlag:
    def __init__(self):
        self.requested=False

    def request(self, signum=None, frame=None):
        self.requested=True


@dataclass(frozen=True)
class Result:
    state: str       # completed, failed, deadline, cancelled, unknown
    returncode: int|None
    signals: tuple
    reaped: bool


def supported():
    return all(hasattr(os,x) for x in ("waitid","P_PID","WEXITED","WNOHANG","WNOWAIT","killpg","getpgid"))


def observe_unreaped(proc):
    """Only own direct child, never poll()/wait() before timeout signals."""
    return os.waitid(os.P_PID,proc.pid,os.WEXITED|os.WNOHANG|os.WNOWAIT) is not None


def signal_owned(proc, sig):
    # A final unreaped observation proves this PID is still our child;
    # never signal a PID/PGID received from an external caller or stale log.
    observe_unreaped(proc)
    require_group=os.getpgid(proc.pid)
    if require_group!=proc.pid:
        raise RuntimeError("fresh child did not retain supervised PGID")
    try:
        os.killpg(proc.pid,sig)
    except ProcessLookupError:
        # There is no group now; ownership was checked, and no reaping yet.
        pass


def stop_owned(proc, stop_end, term_grace, reap_reserve, state):
    sent=[]
    try:
        signal_owned(proc,signal.SIGTERM)
        sent.append("TERM")
        grace_end=min(time.monotonic()+term_grace,stop_end-reap_reserve)
        while time.monotonic()<grace_end:
            time.sleep(min(.05,max(0,grace_end-time.monotonic())))
        # Always attempt KILL for possible same-group descendants, even when
        # leader already exited after TERM. PID stays unreaped until here.
        signal_owned(proc,signal.SIGKILL)
        sent.append("KILL")
    except (ChildProcessError,ProcessLookupError,RuntimeError,PermissionError):
        # Ownership lost/uncertain: do not signal a potentially recycled PID.
        return Result("unknown",None,tuple(sent),False)
    remaining=stop_end-time.monotonic()
    if remaining<=0:
        return Result("unknown",None,tuple(sent),False)
    try:
        code=proc.wait(timeout=remaining)
    except subprocess.TimeoutExpired:
        return Result("unknown",None,tuple(sent),False)
    return Result(state,code,tuple(sent),True)


def run_group(argv, timeline, phase, allowance, *, cancel=None,
              term_grace=5, reap_reserve=5, no_detached_children=False, cwd=None, env=None,
              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL):
    """Run an explicitly reviewed command, with no detached child sessions.

    This supervises only an owned POSIX process group. Callers MUST audit
    commands for daemonization/nested start_new_session/setpgid; unsupported
    nested groups must NOT be used with this primitive. No raw logs printed.
    """
    if not supported():
        raise BudgetError("unreaped-child observation unsupported on this host")
    if no_detached_children is not True:
        raise BudgetError("reviewed no-detached-child contract required")
    if not argv or not all(type(v) is str and v for v in argv):
        raise BudgetError("explicit argv required")
    if not (0<term_grace and 0<reap_reserve and term_grace+reap_reserve<=timeline.stop):
        raise BudgetError("termination/reap reserve too small")
    if cancel is not None and cancel.requested and phase=="active":
        return Result("cancelled",None,(),True)
    deadline,stop_end=timeline.admit(phase,time.monotonic(),allowance)
    proc=subprocess.Popen(argv,cwd=cwd,env=env,stdout=stdout,stderr=stderr,
                          start_new_session=True)
    while True:
        now=time.monotonic()
        # Cancellation stops active work, not the reserved failure cleanup
        # and seal. A platform hard kill can still interrupt everything.
        if cancel is not None and cancel.requested and phase=="active":
            return stop_owned(proc,min(stop_end,now+timeline.stop),term_grace,reap_reserve,"cancelled")
        if now>=deadline:
            return stop_owned(proc,stop_end,term_grace,reap_reserve,"deadline")
        try:
            finished=observe_unreaped(proc)
        except (ChildProcessError,OSError):
            return Result("unknown",None,(),False)
        if finished:
            # The contract requires the command to join its own descendants
            # before exit. Natural leader completion is NOT a descendant audit.
            code=proc.wait()
            if cancel is not None and cancel.requested and phase=="active":
                return Result("cancelled",code,(),True)
            return Result("completed" if code==0 else "failed",code,(),True)
        time.sleep(min(.05,max(0,deadline-now)))


class Cleanup(Enum):
    NOT_STARTED="not_started"
    ABSENCE_CONFIRMED="absence_confirmed"
    UNKNOWN="unknown"


def cleanup_state(creation, fresh_uuid=None, inventory=None, expected_runtime=None):
    """Input must be supervisor-owned creation state, independent inventory.

    Unknown creation/registration cannot be converted into not_started.
    A real native adapter must bind UUID at creation and obtain fresh listing.
    Neither this pure predicate nor a successful shutdown command is proof.
    """
    if creation=="not_attempted" and fresh_uuid is None and inventory is None:
        return Cleanup.NOT_STARTED
    if creation!="created_registered":
        return Cleanup.UNKNOWN
    try:
        expected=str(uuid.UUID(fresh_uuid)).lower()
        rows=inventory["devices"]
        if not isinstance(rows,dict) or not expected_runtime or expected_runtime not in rows:
            return Cleanup.UNKNOWN
        for devices in rows.values():
            if not isinstance(devices,list):
                return Cleanup.UNKNOWN
            for item in devices:
                if str(uuid.UUID(item["udid"])).lower()==expected:
                    return Cleanup.UNKNOWN
    except (TypeError,KeyError,ValueError,AttributeError):
        return Cleanup.UNKNOWN
    return Cleanup.ABSENCE_CONFIRMED


def seal_result(native,strict_original,cleanup,cancelled):
    # No receipt/pass guarantee: this selects only the candidate label for
    # an existing bounded ciphertext sealer. Transfer/authentication separate.
    return ("pass" if native.state=="completed" and native.returncode==0 and
            native.reaped is True and strict_original is True and
            cleanup is Cleanup.ABSENCE_CONFIRMED and cancelled is False else "fail")
