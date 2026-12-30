"""Synthetic clock and direct-child objects only; no native execution."""
import importlib.util,sys
from pathlib import Path
import hashlib
if len(sys.argv)!=2:raise SystemExit("pass exact owned_pair.py")
path=Path(sys.argv[1])
raw=path.read_bytes()
assert hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()=="ed3bcbd45a96ca9805778bcae89ad9cf4bcb6d2b"
spec=importlib.util.spec_from_loader("owned_pair_exact",loader=None)
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m
exec(compile(raw,"owned_pair.py","exec"),m.__dict__)
U="11111111-1111-1111-1111-111111111111"
F="22222222-2222-2222-2222-222222222222"
REC=("/usr/bin/xcrun","simctl","io",U,"recordVideo","--display=1","--codec=h264","/owned/02-book.mp4")
TEST=("/usr/bin/xcodebuild","test-without-building","-xctestrun","/owned/plan.xctestrun","-destination","platform=iOS Simulator,id="+U,"-parallel-testing-enabled","NO","-only-testing:"+m.CASE,"-resultBundlePath","/owned/opening.xcresult")
class Fake:
 def __init__(self,clock,role,plan):
  self.clock=clock;self.role=role;self.plan=list(plan);self.code=None;self.actions=[];self.signal_error=False
 def poll(self):return self.code
 def wait(self,timeout):
  assert timeout in (40,100,75,15,2),timeout
  self.actions.append(("wait",timeout))
  result=self.plan.pop(0) if self.plan else "timeout"
  if result=="timeout":
   self.clock.t+=timeout;raise m.sp.TimeoutExpired(self.role,timeout)
  self.clock.t+=1;self.code=result;return result
 def send_signal(self,s):
  assert self.code is None and s==m.signal.SIGINT
  self.actions.append(("signal","SIGINT"))
  if self.signal_error:raise ProcessLookupError
 def kill(self):
  assert self.code is None
  self.actions.append(("kill",))
 def terminate(self):
  assert self.code is None
  self.actions.append(("terminate",))
class Clock:
 def __init__(self,record_plan,test_plan,deadline=1000):
  self.t=0;self.record_plan=record_plan;self.test_plan=test_plan;self.children={}
  self.registry=m.OwnedPair(U,REC,TEST,deadline,now=lambda:self.t,factory=self.spawn)
 def spawn(self,argv,**kw):
  assert kw["close_fds"] and kw["stdin"]==m.sp.DEVNULL
  assert argv in (REC,TEST)
  role="recorder" if argv==REC else "xctest"
  assert role not in self.children
  q=Fake(self,role,self.record_plan if role=="recorder" else self.test_plan)
  self.children[role]=q;return q
 def begin(self,role="both"):
  if role in ("both","xctest"):self.registry.start("xctest",TEST,cwd="/owned",env={},stdout=m.sp.DEVNULL,stderr=m.sp.DEVNULL)
  if role in ("both","recorder"):self.registry.start("recorder",REC,cwd="/owned",env={},stdout=m.sp.DEVNULL,stderr=m.sp.DEVNULL)
 def child(self,role):return self.children[role]
def denied(fn):
 try:fn()
 except m.Denied:return
 raise AssertionError("guard admitted")
n=0
def yes(rec,test):
 q=Clock(rec,test);q.begin();return q,q.registry
q,r=yes([0],[0])
assert r.stop_recorder(action_complete=True).normal and r.wait_test_normal().normal and r.both_direct_settled()
assert q.child("recorder").actions==[("signal","SIGINT"),("wait",40)]
assert q.child("xctest").actions==[("wait",100)]
assert r.close()==r.results
n+=1
q,r=yes([0],[0]);o=r.close()
assert o["recorder"].settled and not o["recorder"].normal and not o["xctest"].normal and r.both_direct_settled();n+=1
q,r=yes(["timeout",-9],[0]);res=r.stop_recorder(action_complete=True)
assert res.settled and not res.normal and q.child("recorder").actions==[("signal","SIGINT"),("wait",40),("kill",),("wait",2)]
denied(r.wait_test_normal);assert r.close()["xctest"].settled and r.both_direct_settled();n+=1
q,r=yes(["timeout","timeout"],[0]);res=r.stop_recorder(action_complete=True)
assert not res.settled and not res.normal
first=list(q.child("recorder").actions);o=r.close();assert o["xctest"].settled and not r.both_direct_settled()
assert q.child("recorder").actions==first and r.close()==o;n+=1
q,r=yes([0],["timeout","timeout","timeout",-9])
assert r.stop_recorder(action_complete=True).normal and not r.wait_test_normal().normal
denied(r.wait_test_normal);res=r.close()["xctest"]
assert res.settled and not res.normal and q.child("xctest").actions==[("wait",100),("wait",75),("terminate",),("wait",15),("kill",),("wait",2)]
n+=1
q,r=yes([0],["timeout","timeout","timeout","timeout"])
assert r.stop_recorder(action_complete=True).normal and not r.wait_test_normal().normal
assert not r.close()["xctest"].settled and not r.both_direct_settled();n+=1
q,r=yes([0],[0]);q.child("recorder").code=0
assert not r.stop_recorder(action_complete=True).normal and q.child("recorder").actions==[]
assert r.close()["xctest"].settled;n+=1
q,r=yes([0],[0]);q.child("xctest").code=0
assert not r.stop_recorder(action_complete=True).normal;n+=1
q,r=yes([-9],[0]);q.child("recorder").signal_error=True
assert not r.stop_recorder(action_complete=True).normal and ("kill",) in q.child("recorder").actions;n+=1
q=Clock([0],[0],deadline=100);q.begin("xctest");denied(lambda:q.begin("recorder"))
assert set(q.children)=={"xctest"} and q.registry.close()["xctest"].settled;n+=1
q=Clock([0],[0]);q.begin("xctest");q.child("xctest").code=0;denied(lambda:q.begin("recorder"))
assert set(q.children)=={"xctest"};n+=1
q,r=yes([0],[0]);denied(lambda:r.start("recorder",REC,cwd="/owned",env={},stdout=m.sp.DEVNULL,stderr=m.sp.DEVNULL));n+=1
q=Clock([0],[0]);q.begin("xctest")
denied(lambda:q.registry.start("recorder",REC[:-1]+("/owned/other.mp4",),cwd="/owned",env={},stdout=m.sp.DEVNULL,stderr=m.sp.DEVNULL))
assert set(q.children)=={"xctest"};n+=1
for badrec,badtest in [(REC[:3]+(F,)+REC[4:],TEST),(REC,TEST[:5]+("platform=iOS Simulator,id="+F,)+TEST[6:]),(REC,TEST[:8]+("-only-testing:wrong",)+TEST[9:]),(REC,TEST+("-retry-tests-on-failure",))]:
 denied(lambda:m.OwnedPair(U,badrec,badtest,1000,now=lambda:0))
 n+=1
q=Clock([0],[0]);denied(lambda:q.registry.start("xctest",TEST,cwd="/owned",env={},stdout=None,stderr=None));assert not q.children;n+=1
q=Clock([0],[0]);denied(lambda:q.registry.start("xctest",TEST,cwd="/owned",env={},stdout=m.sp.PIPE,stderr=m.sp.DEVNULL));assert not q.children;n+=1
q=Clock([0],[0]);denied(lambda:q.registry.start("xctest",TEST,cwd="relative",env={},stdout=m.sp.DEVNULL,stderr=m.sp.DEVNULL));assert not q.children;n+=1
q=Clock([0],[0]);q.t=-1;denied(q.begin);assert not q.children;n+=1
q,r=yes([0],[0]);q.t=1001
assert not r.close()["recorder"].settled and not r.both_direct_settled()
assert not q.child("recorder").actions and not q.child("xctest").actions;n+=1
# Actual local direct-child smoke: deliberately replace reviewed Apple argv with
# two harmless Python children in the fixture factory ONLY. No simulator tool
# or user process is launched or touched. Positive actual wait/reap and explicit
# own-child kill/reap, separate from synthetic timeout-clock controls.
import os, signal, subprocess, time, selectors
def direct_smoke(kill_only):
 children={}
 def fixture_factory(argv,**kw):
  assert argv in (REC,TEST) and kw["close_fds"]
  role="recorder" if argv==REC else "xctest"
  assert role not in children
  # The test child sleeps briefly in the normal path, long enough for recorder.
  # Recorder establishes its local SIGINT handler before the fixture proceeds.
  if role=="recorder":
   code="import signal,time,sys; signal.signal(signal.SIGINT, lambda *_:sys.exit(0)); print('READY',flush=True); time.sleep(10)"
  else:
   code="import time; print('READY',flush=True); time.sleep("+("10" if kill_only else "1.5")+")"
  child=subprocess.Popen([sys.executable,"-I","-B","-c",code],cwd="/tmp",env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,close_fds=True)
  children[role]=child
  return child
 r=m.OwnedPair(U,REC,TEST,time.monotonic()+300,factory=fixture_factory)
 try:
  for role,argv in (("xctest",TEST),("recorder",REC)):
   r.start(role,argv,cwd="/tmp",env={},stdout=m.sp.DEVNULL,stderr=m.sp.DEVNULL)
   with selectors.DefaultSelector() as sel:
    sel.register(children[role].stdout,selectors.EVENT_READ)
    assert sel.select(2)
    assert children[role].stdout.readline()==b"READY\n"
  if kill_only:
   for role in ("recorder","xctest"):
    result=r._kill_reap(role)
    assert result.settled and not result.normal
    assert children[role].returncode==-signal.SIGKILL
  else:
   assert r.stop_recorder(action_complete=True).normal and r.wait_test_normal().normal
  assert r.both_direct_settled() and all(x.poll() is not None for x in children.values())
 finally:
  for child in children.values():
   if child.poll() is None:
    child.kill();child.wait(timeout=2)
   child.stdout.close()
direct_smoke(False);n+=1
direct_smoke(True);n+=1
print("A03_OWNED_PAIR_SOURCE_ONLY_OK controls=%d native=NOT_RUN optical=NOT_TESTED descendant=NOT_TESTED actual_direct=2"%n)
