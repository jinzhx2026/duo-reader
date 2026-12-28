"""Source-only isolated renderer. Never launches programs or edits repository."""
import hashlib
from pathlib import Path

FORMAL_SHA="ded8146963e797b9451ecda2f5788804b93fbb00e46bb23148dc82dc280e850c"
HELPER_SHA="5572a01659325ae547de4e7dab66ab144e344efe6f829e9c479a4d35f28149fe"
POST_SHA="746fceb68556382c3748a2e925503292010f98f43b23022b314c30d911c60857"
HERE=Path(__file__).resolve().parent
def sha(raw):return hashlib.sha256(raw).hexdigest()
def once(raw,old,new):
    if raw.count(old)!=1:raise ValueError("exact historical source drift")
    return raw.replace(old,new,1)
def transforms():
    helper=(HERE/"owned_child.py.in").read_bytes()
    if sha(helper)!=HELPER_SHA:raise ValueError("exact helper drift")
    marker=b"def clip(name, io, screen, test, start):\n"
    old=b"""            alive = proc.poll() is None
            if alive:
                try:
                    proc.send_signal(signal.SIGINT)
                except ProcessLookupError:
                    alive = False
            try:
                proc.wait(timeout=40)
            except sp.TimeoutExpired:
                proc.kill()
                proc.wait()
            event(name, "stop", alive=alive, exit=proc.returncode,
                  size=movie.stat().st_size if movie.exists() else 0)
"""
    new=b"""            if cover_only:
                alive, forced, settled = _cover_stop_recorder(proc)
                event(name, "stop", alive=alive, exit=proc.returncode,
                      size=movie.stat().st_size if movie.exists() else 0)
                require(settled, "Cover recorder direct child reap unconfirmed")
                require(not forced, "Cover recorder forced after stop timeout")
            else:
""" + b"".join(b"    "+line for line in old.splitlines(keepends=True))
    oldtest=b"""        if test.poll() is None:
            # Give the test time to fail its own handshake and finish the xcresult.
            try:
                test.wait(timeout=75)
            except sp.TimeoutExpired:
                test.terminate()
                test.wait(timeout=15)
"""
    newtest=b"""        if names == ("02-book",):
            _cover_finish_test(test)
        else:
""" + b"".join(b"    "+line for line in oldtest.splitlines(keepends=True))
    return [
        (marker,helper+b"def clip(name, io, screen, test, start, *, cover_only=False):\n"),
        (old,new),
        (b"            clip(name, io, screen, test, start)\n",
         b'            clip(name, io, screen, test, start, cover_only=names == ("02-book",))\n'),
        (oldtest,newtest),
    ]
def render(raw):
    if sha(raw)!=FORMAL_SHA:raise ValueError("exact historical recorder mismatch")
    result=raw
    for a,b in transforms():result=once(result,a,b)
    inverse=result
    for a,b in reversed(transforms()):inverse=once(inverse,b,a)
    if inverse!=raw or sha(result)!=POST_SHA:raise ValueError("non-reversible or changed recorder scope")
    compile(result,"record_shelf76.py","exec")
    return result
