"""Bound an owned native build/decoder command; never signal unrelated PIDs."""
import os,signal,subprocess as sp,sys
timeout=int(sys.argv[1])
if not 1<=timeout<=1200 or len(sys.argv)<3:raise SystemExit("invalid bounded command")
p=sp.Popen(sys.argv[2:],start_new_session=True)
try:raise SystemExit(p.wait(timeout=timeout))
except sp.TimeoutExpired:
    if p.poll() is None:
        try:os.killpg(p.pid,signal.SIGTERM)
        except ProcessLookupError:pass
    try:p.wait(timeout=5)
    except sp.TimeoutExpired:
        if p.poll() is None:
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
        try:p.wait(timeout=5)
        except sp.TimeoutExpired:pass
    print("A06 bounded owned command timed out",file=sys.stderr,flush=True)
    raise SystemExit(124)
