"""Source-only exact transformed control flow on fake devices; no Apple/native."""
import sys,json
from pathlib import Path
if len(sys.argv)!=4: raise SystemExit("pass recipe, exact stock owned_boot.py, exact cleanup.py")
recipe=json.loads(Path(sys.argv[1]).read_text())
assert recipe["version"]=="A03_OWNED_LEASE_SEAM_REVIEW_1"
stock=Path(sys.argv[2]).read_text()
cleanup_src=Path(sys.argv[3]).read_text()
pairs=recipe["pairs"]
import ast, hashlib, json, math, os, re, signal, subprocess as sp, sys, time, types
def blob(s):return hashlib.sha1(("blob "+str(len(s.encode()))+"\0").encode()+s.encode()).hexdigest()
assert blob(stock)=="8770e4bc48f5b53525551039e2dd6fdcb61ed779"
assert blob(cleanup_src)=="543a3ce0a3db542e584cb182384df108a67d2183"
source=stock
for a,b in pairs:
 assert source.count(a)==1
 source=source.replace(a,b)
assert blob(source)=="56dad000cd694fb27601e909bf67cc1c2a64be21"
inverse=source
for a,b in reversed(pairs):
 assert inverse.count(b)==1
 inverse=inverse.replace(b,a)
assert inverse==stock
c=types.ModuleType("actual_cleanup")
exec(compile(cleanup_src,"actual_cleanup.py","exec"),c.__dict__)
RT=c.RUNTIME
DT="com.apple.CoreSimulator.SimDeviceType.iPhone-19-4"
U="11111111-1111-1111-1111-111111111111"
F="22222222-2222-2222-2222-222222222222"
NAME="DuoReady-0123456789abcdef"
r=types.SimpleNamespace(RT=RT,DT=DT,obj=lambda raw:json.loads(raw),TimedOut=type("TimedOut",(Exception,),{}))
def fake_decide(*args):return dict(initial="installed",provision="not-run",post="installed",type="listed",compatibility="duo-listed")
p=types.SimpleNamespace(o=types.SimpleNamespace(ARGV=[]),decide=fake_decide)
def bind(src):
 # Only exact stock runtime declarations. No import-time Apple/environment helpers.
 tree=ast.parse(src)
 target={"need","Clock","inventory","replay_cleanup","run"}
 nodes=[x for x in tree.body if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name in target]
 assert {x.name for x in nodes}==target
 env=globals().copy()
 exec(compile(ast.Module(body=nodes,type_ignores=[]),"owned_boot_exact.py","exec"),env)
 return env["run"]
old,new=bind(stock),bind(source)
class Fake:
 def __init__(self,mode):
  self.mode=mode;self.t=0;self.commands=[];self.exists=False;self.state="Shutdown";self.reads=0;self.invoked=0
 def now(self):return self.t
 def rows(self):
  self.reads+=1
  f=dict(udid=F,name="foreign",deviceTypeIdentifier=DT,state="Booted",isAvailable=True)
  rows=[f]
  if self.exists:
   name="changed-owner" if self.mode=="changed-identity" and self.reads>=4 else NAME
   rows.append(dict(udid=U,name=name,deviceTypeIdentifier=DT,state=self.state,isAvailable=True))
  return json.dumps({"devices":{RT:rows}}).encode()
 def call(self,args,duration):
  self.commands.append(tuple(args));self.t+=1
  if args==("list","devices","-j"):out=self.rows()
  elif args==("create",NAME,DT,RT):self.exists=True;out=U.encode()
  elif args==("boot",U):self.state="Booted";out=b""
  elif args==("bootstatus",U,"-b"):out=b""
  elif args==("getenv",U,"SIMULATOR_MODEL_IDENTIFIER"):out=b"iPhone19,4"
  elif args==("getenv",U,"SIMULATOR_RUNTIME_VERSION"):out=b"27.3"
  elif args==("shutdown",U):
   if self.mode=="cleanup-fail":raise sp.CalledProcessError(1,args)
   self.state="Shutdown";out=b""
  elif args==("delete",U):self.exists=False;out=b""
  else:raise AssertionError("unexpected native argv")
  return sp.CompletedProcess(args,0,out,b"")
 def callback(self,uid,deadline,stamp):
  self.invoked+=1
  assert uid==U and self.exists and self.state=="Booted" and deadline>stamp()
  assert not any(x[0] in ("shutdown","delete") for x in self.commands)
  if self.mode=="wrong-return":return (F,"case-complete",True)
  if self.mode=="unreaped":return (U,"case-complete",False)
  if self.mode=="timeout":self.t=deadline+1
  if self.mode=="exact-deadline":self.t=deadline
  if self.mode=="cancel":raise KeyboardInterrupt
  if self.mode=="exception":raise RuntimeError("synthetic owned child blocked")
  if self.mode=="blocked":return (U,"case-blocked",True)
  return (U,"case-complete",True)
 def run(self,fn,**kw):
  return fn(lambda _op:None,lambda:None,self.call,kw.pop("eligible",True),now=self.now,token="0123456789abcdef",**kw)
def check(mode,state,cleanup,invoked=1,cap=20):
 f=Fake(mode)
 result=f.run(new,during_owned_lease=f.callback,lease_seconds=cap)
 assert result["continuation"]==state,(mode,result)
 assert result["cleanup"]==cleanup,(mode,result)
 assert f.invoked==invoked
 assert all(len(x)<2 or x[1]!=F for x in f.commands)
 return f,result
before=Fake("default");after=Fake("default")
assert before.run(old)==after.run(new) and before.commands==after.commands and not after.invoked
n=1
for mode,state,cleanup,invoked,cap in [
 ("pass","callback-complete-pending-proof","strict-confirmed",1,20),
 ("exact-deadline","callback-complete-pending-proof","strict-confirmed",1,20),
 ("wrong-return","blocked-callback","strict-confirmed",1,20),
 ("unreaped","blocked-callback","strict-confirmed",1,20),
 ("timeout","timeout","strict-confirmed",1,20),
 ("cancel","cancelled","strict-confirmed",1,20),
 ("exception","blocked-callback","strict-confirmed",1,20),
 ("blocked","callback-blocked","strict-confirmed",1,20),
 ("cleanup-fail","callback-complete-cleanup-blocked","absence-only",1,20),
 ("budget","blocked-budget","strict-confirmed",0,1320),
 ("changed-identity","blocked-identity","unknown",0,20),
 ]:
 f,result=check(mode,state,cleanup,invoked,cap)
 if mode=="changed-identity":assert not any(x[0] in ("shutdown","delete") for x in f.commands)
 n+=1
f=Fake("ineligible");result=f.run(new,eligible=False,during_owned_lease=f.callback,lease_seconds=20)
assert result["continuation"]=="not-run" and not f.commands and not f.invoked;n+=1
for cap in [0,-1,True,None,1321]:
 f=Fake("bad-cap")
 try:f.run(new,during_owned_lease=f.callback,lease_seconds=cap)
 except ValueError:pass
 else:raise AssertionError("accepted invalid cap")
 assert not f.commands and not f.invoked;n+=1
print("A03_OWNED_LEASE_SOURCE_ONLY_OK controls=%d native=NOT_RUN callback_authority=NOT_TESTED"%n)
