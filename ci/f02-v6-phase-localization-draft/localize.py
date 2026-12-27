"""Fail-only phase origin and exact existing runner query observations."""
import ast,hashlib,math,re,time,uuid
from pathlib import Path
from collections import deque
VERSION='F02-F03-RUNNER-FAILURE-ORIGIN-1'
V5='e52cb53623f590d30a293a92e81c382d2f47449c'
V5_TREE='57bd6069e876b212741a5a4f27e0a72b4273cee9'
ACT='9d40d07e8722abccd880f818fce5938413d93cad'
ACT_TREE='6bcf63e310cff6c0fd3319ad0656f091d0f27c6d'
RUNNER='com.jin.duoreader.uitests.xctrunner'
FRAME={'bridge.py':{'cmd','command','app','runner','inspect','run','monitor','capture','need','uid','process','process_ids','refresh','state','guard'},'lifecycle.py':{'run_phase','invocation','launch_markers','exact_tests','xcresult'},'host.py':{'confined','safe','need'},'build.py':{'need','test_command'}}
def need(ok):
 if not ok:raise ValueError('exact runner failure observation')
def origin(e,files):
 rows=[];tb=e.__traceback__
 while tb is not None:
  c=tb.tb_frame.f_code;name=files.get(c.co_filename)
  if name in FRAME and c.co_name in FRAME[name]:rows.append([name,c.co_name,tb.tb_lineno])
  tb=tb.tb_next
 return rows[-16:]
def stream(raw):
 if type(raw) is not bytes or len(raw)>1<<20:return None
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def own_path(raw,root,kind):
 try:
  p=Path(raw.decode('utf8','strict').strip())
  if not p.is_absolute() or p!=Path(str(p)) or '..' in p.parts:return None
  if kind=='app':
   parent=p.parent
   if parent.parent!=root/'Containers/Bundle/Application' or p.suffix!='.app':return None
  else:
   parent=p
   if p.parent!=root/'Containers/Data/Application':return None
  if str(uuid.UUID(parent.name)).upper()!=parent.name:return None
  return str(p)
 except (ValueError,UnicodeError,AttributeError):return None
def error_code(raw):
 if type(raw) is not bytes or len(raw)>4096:return None
 m=re.match(rb'^An error was encountered processing the command \(domain=([A-Za-z0-9_.-]{1,80}), code=(-?[0-9]{1,10})\):(?:\r?\n|$)',raw)
 return [m[1].decode(),int(m[2])] if m else None
class Observer:
 def __init__(self,udid,root,files):
  self.udid=udid;self.root=Path(root);self.files=files;self.rows=deque(maxlen=2);self.count=0
 def wrap(self,original):
  def call(args,*a,**kw):
   if args not in (['xcrun','simctl','get_app_container',self.udid,RUNNER,'app'],['xcrun','simctl','get_app_container',self.udid,RUNNER,'data']):return original(args,*a,**kw)
   row=dict(argv=args.copy(),start=time.time(),timeout=kw.get('timeout'));self.count+=1;self.rows.append(row)
   try:
    p=original(args,*a,**kw)
    row.update(rc=p.returncode,stdout=stream(p.stdout),stderr=stream(p.stderr),ownedPath=own_path(p.stdout,self.root,args[-1]) if p.returncode==0 else None,errorCode=error_code(p.stderr),end=time.time())
    return p
   except Exception as e:
    row.update(error=type(e).__name__,end=time.time());raise
  return call
 def failure(self,e,proc):
  return dict(version=VERSION,popenReturned=proc is not None,exception=type(e).__name__,frames=origin(e,self.files),queryCount=self.count,lastQueries=list(self.rows))
def install(repo,s,b,h,life):
 # Exact original run_phase, keeping line numbers and original scope. No new command.
 for ref,tree in ((V5,V5_TREE),(ACT,ACT_TREE)):
  need(s.git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree)
  s.git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 raw=s.exact(repo,s.PRIOR+'/lifecycle.py',s.PINS['lifecycle.py'],s.FREEZE).decode()
 node=next(x for x in ast.parse(raw).body if isinstance(x,ast.FunctionDef) and x.name=='run_phase')
 line=next(x for x in ast.walk(node) if isinstance(x,ast.ExceptHandler) and isinstance(x.type,ast.Name) and x.type.id=='Exception' and x.name=='e')
 line.body.insert(1,ast.copy_location(ast.parse("result['failureOrigin']=_phase_observer.failure(e,proc)").body[0],line.body[0]))
 mod=ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[]))
 # Only exact original function in the existing module namespace.
 life.__dict__['_phase_observer']=None
 exec(compile(mod,life.__file__,'exec'),life.__dict__)
 original=life.run_phase
 def run_phase(repo,mods,phase,folder,caseout,lease,native,container,exe,processes,baseline,prior_events):
  collector=mods[7];old=collector.bounded_run
  files={str(Path(m.__file__)):name for m,name in ((b,'build.py'),(h,'bridge.py'),(life,'lifecycle.py'),(mods[8],'host.py'))}
  obs=Observer(lease.udid,native.root,files);life.__dict__['_phase_observer']=obs;collector.bounded_run=obs.wrap(old)
  try:return original(repo,mods,phase,folder,caseout,lease,native,container,exe,processes,baseline,prior_events)
  finally:collector.bounded_run=old;life.__dict__['_phase_observer']=None
 life.run_phase=run_phase
def validate(phase,udid,root):
 if phase.get('complete') is True:
  need('failureOrigin' not in phase);return None
 x=phase.get('failureOrigin');need(type(x) is dict and set(x)=={'version','popenReturned','exception','frames','queryCount','lastQueries'} and x['version']==VERSION and type(x['popenReturned']) is bool and x['exception']==phase.get('blocker'))
 need(type(x['frames']) is list and len(x['frames'])<=16)
 for f in x['frames']:need(type(f) is list and len(f)==3 and f[0] in FRAME and f[1] in FRAME[f[0]] and type(f[2]) is int and 0<f[2]<1000)
 n=x['queryCount'];rows=x['lastQueries'];need(type(n) is int and 0<=n<=10000 and type(rows) is list and len(rows)==min(n,2) and (x['popenReturned'] or n==0))
 last=phase.get('start',0)
 for r in rows:
  need(type(r) is dict and r.get('argv') in (['xcrun','simctl','get_app_container',udid,RUNNER,'app'],['xcrun','simctl','get_app_container',udid,RUNNER,'data']) and r.get('timeout')==45)
  need(all(type(r.get(k)) in (int,float) and math.isfinite(r[k]) for k in ('start','end')) and last<=r['start']<=r['end']);last=r['end']
  common={'argv','start','timeout','end'}
  if 'error' in r:need(set(r)==common|{'error'} and type(r['error']) is str);continue
  need(set(r)==common|{'rc','stdout','stderr','ownedPath','errorCode'} and type(r['rc']) is int)
  for k in ('stdout','stderr'):
   v=r[k];need(v is None or type(v) is dict and set(v)=={'bytes','sha256'} and type(v['bytes']) is int and 0<=v['bytes']<=1<<20 and re.fullmatch('[a-f0-9]{64}',v['sha256']))
  p=r['ownedPath'];need(p is None or r['rc']==0 and type(p) is str and own_path(p.encode(),Path(root),r['argv'][-1])==p)
  code=r['errorCode'];need(code is None or type(code) is list and len(code)==2 and re.fullmatch('[A-Za-z0-9_.-]{1,80}',code[0]) and type(code[1]) is int and abs(code[1])<10**10)
 return x
