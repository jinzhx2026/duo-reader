"""Private passive exact owned command-origin observer; no new command."""
import json,math,subprocess as sp,time
VERSION='A03-SENDER-COMMAND-ORIGIN-1';FILE='sender-command-origin.json';CAP=2048;LIMIT=4<<20
PHASES=('record-start','fixed-before','fixed-after','flow-before','flow-after','fixed-returned','record-end')
SITES=('runner','snapshot-first','snapshot-second')
BUNDLE='com.jin.duoreader';RUNNER=BUNDLE+'.uitests.xctrunner'
OPS=tuple(f'{r}-{k}-{o}' for r in ('runner','snapshot') for k in ('app','data') for o in ('inventory','container'))
def need(ok,msg):
 if not ok:raise ValueError(msg)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
class Origin:
 def __init__(self,trace):self.trace=trace;self.active=None;self.rows={};self.overflow=False;self.invalid=False
 def app(self,bundle,kind,invoke):
  site=self.trace.active['site'] if self.trace.active else None
  if site not in SITES:return invoke(bundle,kind)
  route='runner' if site=='runner' else 'snapshot'
  if bundle!=(RUNNER if route=='runner' else BUNDLE) or kind not in ('app','data') or self.active is not None:
   self.invalid=True;return invoke(bundle,kind)
  self.active=(route,bundle,kind)
  try:return invoke(bundle,kind)
  finally:self.active=None
 def invoke(self,args,invoke):
  if self.active is None:return invoke(*args)
  route,bundle,kind=self.active;phase=self.trace.active;site=phase['site'];a=phase['inspectAttempts' if route=='runner' else 'captureAttempts']
  if args==('list','devices','-j'):op='inventory'
  elif args==('get_app_container',self.trace.device,bundle,kind):op='container'
  else:self.invalid=True;return invoke(*args)
  expected=['xcrun','simctl',*args];rows=self.rows.setdefault(phase['phase'],[])
  if len(rows)>=CAP:self.overflow=True;return invoke(*args)
  start=time.monotonic();row=dict(seq=len(rows),site=site,attempt=a,operation=f'{route}-{kind}-{op}',timeout=20,status=None,elapsed=None,exceptionArgvMatches=None,exceptionTimeoutMatches=None)
  try:
   result=invoke(*args);row['status']='ok';return result
  except BaseException as exc:
   row['status']='timeout' if isinstance(exc,sp.TimeoutExpired) else 'error'
   if isinstance(exc,(sp.TimeoutExpired,sp.CalledProcessError)):row['exceptionArgvMatches']=isinstance(exc.cmd,(tuple,list)) and list(exc.cmd)==expected
   if isinstance(exc,sp.TimeoutExpired):row['exceptionTimeoutMatches']=type(exc.timeout) in (int,float) and exc.timeout==20
   raise
  finally:row['elapsed']=time.monotonic()-start;rows.append(row)
 def save(self):
  t=self.trace
  try:t.store(t.out,t.out/FILE,canon(dict(version=VERSION,commit=t.commit,device=t.device,phases=self.rows,overflow=self.overflow,invalid=self.invalid)),LIMIT)
  except (OSError,ValueError,RuntimeError):pass
def decorate(base):
 class Trace(base):
  def __init__(self,*a,**kw):super().__init__(*a,**kw);self.origin=Origin(self)
  def save(self):super().save();self.origin.save()
 return Trace
def derive(s):
 def once(a,b):
  nonlocal s
  need(s.count(a)==1,'exact native sender origin anchor');s=s.replace(a,b,1)
 once(' class Native(g.Native):\n',""" class Native(g.Native):
  def command(self,*args):
   origin=getattr(self,'_origin',None);invoke=super().command
   return invoke(*args) if origin is None else origin.invoke(args,invoke)
  def app(self,bundle,kind):
   origin=getattr(self,'_origin',None);invoke=super().app
   return invoke(bundle,kind) if origin is None else origin.app(bundle,kind,invoke)
""")
 once('  self.trace=SenderTrace(TRACE_COMMIT,native.udid,out,h.store)','  self.trace=SenderTrace(TRACE_COMMIT,native.udid,out,h.store);self.native._origin=self.trace.origin')
 return s
def verify(raw,stage_raw,commit,life,positive=False):
 need(type(raw) is bytes and 0<len(raw)<=LIMIT,'bounded origin')
 v=json.loads(raw);need(canon(v)==raw and set(v)=={'version','commit','device','phases','overflow','invalid'} and v['version']==VERSION and v['commit']==commit and v['overflow'] is False and v['invalid'] is False,'exact complete origin envelope')
 stages=json.loads(stage_raw);need(v['device']==stages['device'] and stages['commit']==commit and life['commit']==commit,'origin identity')
 phase_rows=stages['rows'];by={r['phase']:r for r in phase_rows};need(type(v['phases']) is dict and set(v['phases'])<=set(by),'exact origin phase subset')
 total=0
 for phase in PHASES:
  if phase not in v['phases']:continue
  rows=v['phases'][phase];need(type(rows) is list and 1<=len(rows)<=CAP,'bounded phase origin');prev=None
  for i,r in enumerate(rows):
   need(set(r)=={'seq','site','attempt','operation','timeout','status','elapsed','exceptionArgvMatches','exceptionTimeoutMatches'} and type(r['seq']) is int and r['seq']==i and r['site'] in SITES and r['operation'] in OPS and type(r['timeout']) is int and r['timeout']==20,'exact command origin row')
   runner=r['site']=='runner';route='runner' if runner else 'snapshot';need(r['operation'].startswith(route+'-') and type(r['attempt']) is int and 1<=r['attempt']<=by[phase]['inspectAttempts' if runner else 'captureAttempts'],'exact invocation scope')
   need(type(r['elapsed']) in (int,float) and math.isfinite(r['elapsed']) and r['elapsed']>=0 and r['status'] in ('ok','timeout','error'),'exact command result')
   if r['status']=='timeout':need(r['exceptionArgvMatches'] is True and r['exceptionTimeoutMatches'] is True,'exact timed out command argv and timeout')
   else:need(r['exceptionTimeoutMatches'] is None and (r['exceptionArgvMatches'] is None if r['status']=='ok' else r['exceptionArgvMatches'] is None or r['exceptionArgvMatches'] is True),'exact result argv')
   if r['operation'].endswith('-container'):
    need(prev is not None and prev['operation']==r['operation'].removesuffix('-container')+'-inventory' and prev['site']==r['site'] and prev['attempt']==r['attempt'] and prev['status']=='ok','exact original nested route order')
   if r['operation'].endswith('-data-inventory'):
    need(prev is not None and prev['operation']==route+'-app-container' and prev['site']==r['site'] and prev['attempt']==r['attempt'] and prev['status']=='ok','exact app before data route')
   prev=r
  total+=len(rows)
 last=phase_rows[-1];terminal=v['phases'].get(last['phase'],[]);origin=None
 if last['status']=='failed' and last['site'] in SITES and last['exception']=='TimeoutExpired':
  need(terminal and terminal[-1]['status']=='timeout' and terminal[-1]['site']==last['site'],'terminal timeout requires actual origin');origin=terminal[-1]
 if positive:need(all(p in v['phases'] for p in PHASES) and origin is None,'complete positive command observation')
 return dict(totalCommands=total,terminalTimeout=origin,cause='not-established')
