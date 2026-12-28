"""D04-only bounded direct-child collector. No CLI, no simulator call on import."""
import math
import os
import selectors
import subprocess as sp
import time

STDOUT_CAP=1<<20
STDERR_CAP=64<<10
REAP=2
MAX_COMMAND=90
_POPEN=sp.Popen

class AdmissionError(ValueError):pass
class OutputLimit(ValueError):pass
class CommandTimeout(TimeoutError):
    # Set only after the owned direct child is confirmed reaped.
    reaped=True
class UnreapedChild(RuntimeError):
    def __init__(self,child):
        super().__init__("owned direct child reap unconfirmed")
        self.child=child # retained direct handle; no success or retry permitted
        self.reaped=False

def number(v):
    return type(v) in (int,float) and math.isfinite(v)
def admitted(now,deadline,maximum):
    if not (number(now) and number(deadline) and number(maximum) and 0<maximum<=MAX_COMMAND and now>=0
            and deadline-now>=maximum+REAP):
        raise AdmissionError("insufficient complete owned command and reap reserve")
    return now+maximum

def reap(child,deadline):
    """Only the actual child owned by this call; no PID, group or name signal."""
    if type(child) is not _POPEN:raise TypeError("actual owned Popen required")
    if child.poll() is not None:return
    try:child.kill()
    except ProcessLookupError:pass
    except OSError:raise UnreapedChild(child) from None
    remaining=deadline-time.monotonic()
    if not number(remaining) or remaining<=0:
        if child.poll() is None:raise UnreapedChild(child)
        return
    try:child.wait(timeout=min(REAP,remaining))
    except sp.TimeoutExpired:raise UnreapedChild(child) from None
    if child.poll() is None:raise UnreapedChild(child)

def collect(args,deadline,maximum=5):
    """Separate bounded pipes; never make a short remaining timeout look valid.

    The maximum and separate reap reserve must fit BEFORE Popen. No retry.
    Popen/OS and descendants are not bounded by Python's wait, so late returns
    fail closed; this is not a guarantee of measured whole-job latency.
    """
    if type(args) not in (list,tuple) or not args or any(type(a) is not str or not a or "\0" in a for a in args):
        raise ValueError("invalid exact command vector")
    start=time.monotonic();end=admitted(start,deadline,maximum)
    reap_end=min(deadline,end+REAP)
    child=sp.Popen(args,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE)
    try:
        try:
            buffers=(bytearray(),bytearray())
            with selectors.DefaultSelector() as sel:
                for i,p in enumerate((child.stdout,child.stderr)):sel.register(p,selectors.EVENT_READ,i)
                while sel.get_map():
                    now=time.monotonic()
                    if not number(now) or now<start or now>=end:raise TimeoutError("owned command deadline")
                    for key,_ in sel.select(end-now):
                        i=key.data;cap=(STDOUT_CAP,STDERR_CAP)[i]
                        chunk=os.read(key.fd,min(65536,cap-len(buffers[i])+1))
                        if not chunk:sel.unregister(key.fileobj);continue
                        buffers[i].extend(chunk)
                        if len(buffers[i])>cap:raise OutputLimit("owned command stream exceeded")
            now=time.monotonic()
            if not number(now) or now<start or now>=end:raise TimeoutError("owned command deadline")
            child.wait(timeout=end-now)
            now=time.monotonic()
            if not number(now) or now<start or now>end:raise TimeoutError("owned command deadline")
        except (TimeoutError,sp.TimeoutExpired):
            reap(child,reap_end)
            raise CommandTimeout("owned command timed out; direct child reaped") from None
        except BaseException:
            reap(child,reap_end)
            raise
        if child.poll() is None:raise UnreapedChild(child)
        return sp.CompletedProcess(tuple(args),child.returncode,bytes(buffers[0]),bytes(buffers[1]))
    finally:
        child.stdout.close();child.stderr.close()

def command(args,deadline,maximum=5):
    # Old D04 native command semantics: exact success, bounded stdout/stderr,
    # strict UTF-8 stdout and strip; no raw stderr returned or published.
    p=collect(args,deadline,maximum)
    if p.returncode!=0:raise ValueError("actual native command failed/bound")
    return p.stdout.decode("utf-8","strict").strip()
