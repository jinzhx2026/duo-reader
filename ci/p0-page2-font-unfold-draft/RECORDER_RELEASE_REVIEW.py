# Dormant source test. Usage: python3 ci/p0-page2-font-unfold-draft/RECORDER_RELEASE_REVIEW.py ci/record_shelf76.py
# Exact pinned Git blob only. It never starts a native process or judges closure.

import ast, hashlib, os, signal, subprocess, sys, tempfile
from pathlib import Path
from types import SimpleNamespace

if not __debug__ or len(sys.argv) != 2:
    raise SystemExit('Run this source review without -O and pass the pinned recorder file')
source = Path(sys.argv[1]).read_bytes().decode('utf-8')
def blob(s):
    b=s.encode()
    return hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
assert blob(source) == "20f2c5a6b995672ef16714f24739707740ab85f4"
old_sig = "def clip(name, io, screen, test, start):"
new_sig = "def clip(name, io, screen, test, start, *, before_release=None):"
orig = '            ack(start)\n            event(name, "released")'
added = ('            if before_release is not None:\n'
         '                require(before_release(proc, screen) is True, "Recorder release not admitted")\n'
         '                require(proc.poll() is None and test.poll() is None, "Exited before admitted action")\n')
assert source.count(old_sig) == source.count(orig) == 1
patched = source.replace(old_sig,new_sig).replace(orig,added+orig)
assert patched.replace(new_sig,old_sig).replace(added+orig,orig) == source
clip=next(n for n in ast.parse(patched).body if isinstance(n,ast.FunctionDef) and n.name=="clip")
code=compile(ast.Module(body=[clip],type_ignores=[]),"<pinned clip>","exec")

class Proc:
    returncode=None
    def poll(self): return self.returncode
    def send_signal(self,sig):
        assert sig==signal.SIGINT
        self.returncode=0
    def wait(self,timeout=None):
        self.waited=True
        return self.returncode
    def kill(self): raise AssertionError("unexpected kill")

def require(v,m):
    if not v: raise ValueError(m)

def run(case):
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp); start=path/"start"; end=path/"end"
        start.write_text("1"); end.write_text("2")
        acks,events=[],[]; rec,xt=Proc(),Proc()
        def pop(args,stdout,stderr,env):
            assert "--display=LCD-1" in args and "recordVideo" in args
            stdout.write("Recording started"); stdout.flush()
            Path(args[-1]).write_bytes(b"synthetic placeholder")
            return rec
        def callback(p,screen):
            assert p is rec and screen=="LCD-1" and events==["request","ready"] and not acks
            if case=="timeout": raise TimeoutError("bounded simulated adapter")
            if case=="recorder_gone": rec.returncode=3
            if case=="test_gone": xt.returncode=4
            if case=="bad_type": return 1
            return case!="stale" and case!="denied"
        g=dict(OUT=path,require=require,event=lambda _,what,**k:events.append(what),
            sp=SimpleNamespace(Popen=pop,STDOUT=subprocess.STDOUT,TimeoutExpired=subprocess.TimeoutExpired),
            os=os,signal=signal,time=SimpleNamespace(monotonic=lambda:0,sleep=lambda _:None),
            wait_for=lambda *a:end,ack=acks.append)
        exec(code,g)
        expected = case in {"stock_default","eligible"}
        try:
            g["clip"]("synthetic",["simctl"],"LCD-1",xt,start,**({} if case=="stock_default" else {"before_release":callback}))
        except (ValueError,TimeoutError):
            assert not expected
        else:
            assert expected
        assert getattr(rec,"waited",False) and events[-1]=="stop"
        assert acks==([start,end] if expected else []) and ("released" in events)==expected
        print("PASS",case)

for case in ["stock_default","eligible","timeout","stale","denied","bad_type","recorder_gone","test_gone"]: run(case)
print("SCOPE EXACT_STOCK_FUNCTION_FAKE_CHILDREN_ONLY")
