"""Fixed Darwin-only direct-child fixture; no group/PID signals or lookups."""
import os
from pathlib import Path
import platform
import subprocess as sp
import sys
import tempfile
import time

def wait_for(f, end):
    while time.monotonic() < end:
        item = f()
        if item:
            return item
        time.sleep(.01)
    raise TimeoutError

def command(role, path):
    return (sys.executable, "-I", "-B", str(Path(__file__).resolve()), role, str(path))

def spawn(role, path):
    return sp.Popen(command(role, path), stdin=sp.DEVNULL, stdout=sp.DEVNULL,
                    stderr=sp.DEVNULL, close_fds=True, start_new_session=(role=="leader"))

def mark(path):
    with path.open("x", encoding="ascii") as f:
        f.write("1")

def work(role, directory):
    p = Path(directory)
    if role == "descendant":
        mark(p/"started")
        time.sleep(.5)
        mark(p/"finished")
    else:
        spawn("descendant", p)
        wait_for(lambda:(p/"started").is_file(), time.monotonic()+2)
    return 0

def run():
    from replay import RED, replay
    if not all(hasattr(os,n) for n in ("waitid","P_PID","WEXITED","WNOWAIT","WNOHANG","CLD_EXITED")):
        return 4
    end = time.monotonic()+8
    with tempfile.TemporaryDirectory(prefix="pdf-fixed-reap-") as d:
        p=Path(d)
        child=spawn("leader",p)
        info=wait_for(lambda:os.waitid(os.P_PID,child.pid,os.WEXITED|os.WNOWAIT|os.WNOHANG),end)
        if (info.si_pid,info.si_code,info.si_status,child.returncode)!=(child.pid,os.CLD_EXITED,0,None):
            return 4
        remain=end-time.monotonic()
        if remain<=0 or child.wait(timeout=remain)!=0:
            return 4
        wait_for(lambda:(p/"finished").is_file(),end)
        if not all(replay(c,RED,True,"owned-bounded-reap")[:3]==("red","reaped","unknown") for c in ("cancellation","leader-exit")):
            return 4
    return 0

def main():
    if sys.platform!="darwin" or platform.machine()!="arm64" or os.geteuid()==0:
        print("PDF_DIRECT_REAP host=unsupported native=not-run")
        return 4
    if len(sys.argv)==3 and sys.argv[1] in ("leader","descendant"):
        return work(*sys.argv[1:])
    if sys.argv[1:]!=["--fixed-darwin-fixture"]:
        return 64
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    try:
        rc=run()
    except (OSError,TimeoutError,sp.TimeoutExpired,ValueError):
        rc=4
    print("PDF_DIRECT_REAP direct="+("reaped" if rc==0 else "unproved")+" group=unknown modeled-overall=red native=not-run")
    return rc
if __name__=="__main__":
    sys.exit(main())
