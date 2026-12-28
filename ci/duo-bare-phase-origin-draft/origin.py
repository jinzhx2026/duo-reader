"""Exact passive phase attribution for bare Duo owned readiness; no new native operation."""
import argparse,hashlib,sys,types
from pathlib import Path
PIN='c07fbff55bf90ccee4d3eea8375a954c938636370c8c28375596d98dcd48a8c2'
def need(ok):
 if not ok:raise ValueError('exact frozen source')
def derive(raw):
 need(hashlib.sha256(raw).hexdigest()==PIN)
 s=raw.decode()
 def once(a,b):
  nonlocal s
  need(s.count(a)==1);s=s.replace(a,b,1)
 once("'boot':'not-run','cleanup':'not-created'}","'boot':'not-run','cleanup':'not-created','origin':'not-run','originOutcome':'not-run','cleanupOrigin':'not-run','cleanupOutcome':'not-run','cleanupTrace':'not-run'}")
 once(" def command(args,duration,phase=\"active\"):\n  proc=clock.run(duration+2,lambda:native(args,duration),phase)\n  need(proc.returncode==0)\n  c.decode(proc.stdout);c.decode(proc.stderr)\n  return proc\n def list_all():\n  return inventory(command(('list','devices','-j'),45).stdout)", """ def command(args,duration,label,phase="active"):
  prefix='origin' if phase=="active" else 'cleanupOrigin'
  outcome='originOutcome' if phase=="active" else 'cleanupOutcome'
  status[prefix]=label;status[outcome]='entered'
  entered=False;returned=False;native_timeout=None
  def original():
   nonlocal entered,returned,native_timeout
   entered=True
   try:
    result=native(args,duration);returned=True;return result
   except sp.TimeoutExpired as exc:
    native_timeout='native-timeout' if isinstance(exc.cmd,(list,tuple)) and list(exc.cmd)==[*SIM,*args] and type(exc.timeout) in (int,float) and 0<exc.timeout<=duration else 'native-timeout-unbound';raise
  try:
   proc=clock.run(duration+2,original,phase)
   need(proc.returncode==0)
   c.decode(proc.stdout);c.decode(proc.stderr)
  except sp.TimeoutExpired:
   status[outcome]=native_timeout if native_timeout else 'budget-before-call' if not entered else 'budget-after-call' if returned else 'timeout-unknown'
   raise
  except KeyboardInterrupt:
   status[outcome]='cancelled';raise
  except (OSError,ValueError,TypeError,KeyError,UnicodeError,sp.SubprocessError,c.OutputLimit):
   status[outcome]='command-or-output-rejected';raise
  status[outcome]='command-ok'
  return proc
 def list_all(label):
  return inventory(command(('list','devices','-j'),45,label).stdout)""")
 once("  before=list_all();","  before=list_all('pre-create-inventory');")
 once("answer=command(('create',name,r.DT,r.RT),45).stdout","answer=command(('create',name,r.DT,r.RT),45,'create').stdout")
 once("  after=list_all();","  after=list_all('post-create-inventory');")
 once("  command(('boot',fresh),90)","  command(('boot',fresh),90,'boot')")
 once("  command(('bootstatus',fresh,'-b'),180)","  command(('bootstatus',fresh,'-b'),180,'bootstatus')")
 once("  booted=list_all();","  booted=list_all('post-boot-inventory');")
 once("command(('getenv',fresh,'SIMULATOR_MODEL_IDENTIFIER'),45)","command(('getenv',fresh,'SIMULATOR_MODEL_IDENTIFIER'),45,'model')")
 once("command(('getenv',fresh,'SIMULATOR_RUNTIME_VERSION'),45)","command(('getenv',fresh,'SIMULATOR_RUNTIME_VERSION'),45,'runtime')")
 once("  status['boot']='owned-identity-verified'","  status['boot']='owned-identity-verified';status['originOutcome']='identity-verified'")
 once("  cancelled=True;status['boot']='cancelled'","  cancelled=True;status['boot']='cancelled'\n  if status['originOutcome'] in ('entered','command-ok'):status['originOutcome']='cancelled'")
 once("  if status['boot']=='not-run':status['boot']='blocked-environment'","  if status['boot']=='not-run':status['boot']='blocked-environment'\n  if status['originOutcome']=='command-ok':status['originOutcome']='validation-rejected'")
 once("   trace=[]","   trace=[];fixed_trace=[]")
 once("     out=command(fixed,timeout,phase=\"cleanup\")","""     # Label only the actual already-authorized V2 operation, never a new query.
     if fixed[0]=='shutdown':label='shutdown'
     elif fixed[0]=='delete':label='delete'
     elif not any(t[0][0]=='delete' for t in trace):label='shutdown-inventory'
     elif any(t[0][0]=='list' for t in trace[next(i for i,t in enumerate(trace) if t[0][0]=='delete')+1:]):label='final-inventory-retry'
     else:label='final-inventory'
     try:out=command(fixed,timeout,label,phase="cleanup")
     finally:fixed_trace.append(label+':'+status['cleanupOutcome'])""")
 once("    current=inventory(command(('list','devices','-j'),45,phase=\"ownership\").stdout)","    current=inventory(command(('list','devices','-j'),45,'ownership-inventory',phase=\"ownership\").stdout)")
 once("   except (Exception,KeyboardInterrupt):pass","""   except (Exception,KeyboardInterrupt):
    if status['cleanupOutcome']=='command-ok':status['cleanupOutcome']='validation-rejected'
   # Only fixed operation and outcome categories, no raw stdout, UUID or paths.
   if fixed_trace:status['cleanupTrace']=','.join(fixed_trace)
   if status['cleanup']=='strict-confirmed':status['cleanupOutcome']='strict-confirmed'
   elif status['cleanupOutcome']=='command-ok':status['cleanupOutcome']='strict-not-confirmed'""")
 return s
def load(folder,main=False):
 folder=Path(folder).resolve();p=folder/'owned_boot.py'
 need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1)
 m=types.ModuleType('__main__' if main else 'duo_bare_origin');m.__file__=str(p)
 exec(compile(derive(p.read_bytes()),str(p),'exec'),m.__dict__)
 return m
if __name__=='__main__':
 # Explicit future hosted execution only; the original entry retains its
 # exact eligibility and minimal environment, and all old native caps.
 if sys.argv[1:]!=['--same-host-owned-readiness']:sys.exit(64)
 source=Path(__file__).resolve().parent.parent/'duo-current-image-same-host-boot-draft'
 load(source,main=True)
