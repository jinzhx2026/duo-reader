"""Offline-reviewed exact readiness adapter; requires explicit future hosted invocation."""
import hashlib,importlib.util,math,os,re,signal,subprocess as sp,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
PIN={'cleanup.py':'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f','provision.py':'34d37f0a5eec4165a33c1fc120ddf8de46bb9b964b0028f3a1a68e990db2ea4e','readiness.py':'fecdaac185488f6f48977443529e842ed917baf099ee813933e166dd610bcb01','reconnaissance.py':'c26b2ed73017d2ed7375072eda29cd65a48d947d3bb46dba574f955fa1fa3141'}
def need(x):
 if not x:raise ValueError('exact guard')
for file,digest in PIN.items():
 p=HERE/file
 need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and hashlib.sha256(p.read_bytes()).hexdigest()==digest)
def load(file):
 spec=importlib.util.spec_from_file_location('duo_exact_'+file, HERE/(file+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
c=load('cleanup');p=load('provision');r=p.o.r
SIM=('/usr/bin/xcrun','simctl')
class Clock:
 def __init__(self,now):self.now=now;self.start=self.last=now();need(math.isfinite(self.start))
 def stamp(self):
  t=self.now();need(math.isfinite(t) and t>=self.last);self.last=t;return t
 def run(self,duration,call,phase="active"):
  begin=self.stamp();end=self.start+{"active":1320,"ownership":1380,"cleanup":1680}[phase]
  if begin+duration>end:raise sp.TimeoutExpired('bounded-stage',duration)
  out=call()
  if self.stamp()>begin+duration:raise sp.TimeoutExpired('bounded-stage',duration)
  return out
def inventory(raw):
 d=r.obj(raw);need(type(d) is dict and type(d.get('devices')) is dict and r.RT in d['devices'])
 rows={}
 for rt,v in d['devices'].items():
  need(type(rt) is str and type(v) is list)
  for q in v:
   need(type(q) is dict);uid=c.identity(q.get('udid'));need(uid not in rows and q.get('state') in c.STATES)
   need(type(q.get('name')) is str and type(q.get('deviceTypeIdentifier')) is str and type(q.get('isAvailable')) is bool)
   rows[uid]=(rt,q['deviceTypeIdentifier'],q['name'],q['state'],q['isAvailable'])
 return rows
def replay_cleanup(fresh,trace,receipt):
 """Independently recognize authored V2 route, and recheck final full inventory."""
 need(c.identity(fresh)==fresh and type(receipt) is dict)
 need(all(type(receipt.get(k)) is bool for k in ("shutdownConfirmed","deleteConfirmed","cleanupAbsenceConfirmed","cleanupConfirmed")))
 read=("list","devices","-j"); sh=("shutdown",fresh); de=("delete",fresh)
 def at(n,command,max_s):
  need(n<len(trace))
  args,limit,outcome,raw=trace[n]
  need(tuple(args)==command and type(limit) in (int,float) and 0<limit<=max_s)
  need(outcome in ("ok","TimeoutExpired","failed") and (outcome!="ok" or type(raw) is bytes))
  return outcome,raw
 initial,_=at(0,sh,60)
 j=1
 if initial=="TimeoutExpired":
  at(j,read,40);j+=1
 deleted,_=at(j,de,60);j+=1
 first,raw=at(j,read,60);j+=1
 final=first
 if first=="TimeoutExpired":
  final,raw=at(j,read,60);j+=1
 need(j==len(trace)) # no extra cleanup, repeat deletion, or fallback target
 absent=False
 if final=="ok":
  # Independently verify the same complete unfiltered inventory, not receipt flags.
  absent=fresh not in inventory(raw) and c.inventory_state(raw,fresh) is None
 need(receipt["shutdownConfirmed"]==(initial=="ok") and receipt["deleteConfirmed"]==(deleted=="ok"))
 need(receipt["cleanupAbsenceConfirmed"]==absent)
 strict=initial==deleted==first=="ok" and absent
 # V2 can legitimately reject late/cutoff; never promote a merely compatible trace.
 need(not receipt["cleanupConfirmed"] or strict)
 return "strict-confirmed" if receipt["cleanupConfirmed"] and strict else "absence-only" if absent else "unknown"
def local_native(args,duration):
 # Exact fixed caller constructs only known argv below; no shell, ambient tools,
 # or arbitrary user args. Original exact bounded output / owned-client helper.
 return c.bounded_run([*SIM,*args],timeout=duration,check=True,capture_output=True,text=False)
def run(read,install,native,eligible,now=time.monotonic,token=None):
 status={'initial':'not-run','provision':'not-run','post':'not-run','compatibility':'not-run','boot':'not-run','cleanup':'not-created'}
 if not eligible:return status
 clock=Clock(now);fresh=None
 name='DuoReady-'+(token or os.urandom(8).hex())
 need(re.fullmatch(r'DuoReady-[a-f0-9]{16}',name) is not None)
 read_ops=set(p.o.ARGV)
 def accepted_read(op):
  need(op in read_ops)
  return clock.run(27,lambda:read(op))
 def accepted_install():
  return clock.run(542,install)
 def command(args,duration,phase="active"):
  proc=clock.run(duration+2,lambda:native(args,duration),phase)
  need(proc.returncode==0)
  c.decode(proc.stdout);c.decode(proc.stderr)
  return proc
 def list_all():
  return inventory(command(('list','devices','-j'),45).stdout)
 def matches(rows,u,state):
  return rows.get(u)==(r.RT,r.DT,name,state,True)
 cancelled=False
 try:
  info=p.decide(accepted_read,accepted_install,True)
  for k in ('initial','provision','post','compatibility'):status[k]=info[k]
  if not (info['post']=='installed' and info['type']=='listed' and info['compatibility']=='duo-listed'):
   status['boot']='blocked-environment';return status
  status['boot']='blocked-lease'
  before=list_all();need(not any(v[2]==name for v in before.values()))
  status['cleanup']='unknown'
  answer=command(('create',name,r.DT,r.RT),45).stdout
  u=c.identity(c.decode(answer).strip());need(u not in before)
  after=list_all();need(set(after)==set(before)|{u} and matches(after,u,'Shutdown'))
  fresh=u
  status['boot']='blocked-boot'
  command(('boot',fresh),90)
  command(('bootstatus',fresh,'-b'),180)
  booted=list_all();need(matches(booted,fresh,'Booted'))
  status['boot']='blocked-identity'
  need(c.decode(command(('getenv',fresh,'SIMULATOR_MODEL_IDENTIFIER'),45).stdout).strip()=='iPhone19,4')
  need(c.decode(command(('getenv',fresh,'SIMULATOR_RUNTIME_VERSION'),45).stdout).strip()=='27.3')
  status['boot']='owned-identity-verified'
 except KeyboardInterrupt:
  cancelled=True;status['boot']='cancelled'
 except (sp.TimeoutExpired,r.TimedOut):
  status['boot']='timeout'
 except (OSError,ValueError,TypeError,KeyError,UnicodeError,sp.SubprocessError,c.OutputLimit):
  if status['boot']=='not-run':status['boot']='blocked-environment'
 finally:
  if fresh is not None:
   allowed={('list','devices','-j'),('shutdown',fresh),('delete',fresh)}
   proof=()
   trace=[]
   def exact_cleanup(args,*,timeout,check,capture_output,text):
    typed=tuple(args)
    need(proof and typed[:2]==('xcrun','simctl') and typed[2:] in allowed and check and capture_output and text)
    fixed=typed[2:]
    try:
     out=command(fixed,timeout,phase="cleanup")
    except sp.TimeoutExpired:
     trace.append((fixed,timeout,"TimeoutExpired",None));raise
    except (OSError,ValueError,sp.SubprocessError,c.OutputLimit):
     trace.append((fixed,timeout,"failed",None));raise
    trace.append((fixed,timeout,"ok",out.stdout));return out
   try:
    # Fresh complete inventory immediately before destructive authority is used.
    current=inventory(command(('list','devices','-j'),45,phase="ownership").stdout)
    identity=current.get(fresh)
    need(identity is not None and identity[:3]==(r.RT,r.DT,name)
         and identity[3] in c.STATES and identity[3]!='Deleting' and identity[4] is True)
    proof=identity
    receipt=c.cleanup(fresh,run=exact_cleanup,now=clock.stamp)
    status['cleanup']=replay_cleanup(fresh,trace,receipt)
   except (Exception,KeyboardInterrupt):pass
 if cancelled:status['boot']='cancelled'
 if status['boot']=='owned-identity-verified' and status['cleanup']!='strict-confirmed':
  status['boot']='identity-only-cleanup-blocked'
 return status
if __name__=='__main__':
 if sys.argv[1:]!=['--same-host-owned-readiness']:sys.exit(64)
 eligible=p.o.eligible() and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted'
 def stop(*_):raise KeyboardInterrupt()
 signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
 if eligible:
  # Use the exact selected Apple path and a minimal environment for all helpers.
  home=str(Path.home());os.environ.clear();os.environ.update(PATH='/usr/bin:/bin',HOME=home,LANG='en_US.UTF-8',DEVELOPER_DIR=p.o.DEV)
 try:out=run(p.o.fixed_read,p.official,local_native,eligible)
 except Exception:print('DUO_OWNED_BOOT setup=blocked');sys.exit(4)
 print('DUO_OWNED_BOOT '+' '.join(k+'='+v for k,v in out.items()))
 sys.exit(0 if out['boot']=='owned-identity-verified' and out['cleanup']=='strict-confirmed' else 4)
