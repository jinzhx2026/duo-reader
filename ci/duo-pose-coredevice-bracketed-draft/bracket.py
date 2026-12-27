"""Narrow same-owned-device read-only display bracket inside original pose budget."""
import hashlib,json,math,re,time
from pathlib import Path
PHASES=('closed-before','opened','closed-after')
LEAVES=('details','displays','details-after')
CORE_DEV=['xcrun','devicectl','device','info']
NAME='DuoNativePoseBracketedDisplay'
CAP=40;FRESH=55;GLOBAL=300;LEAF_CAP=30
MAX_EVENT=768<<10;MAX_RAW=256<<10;MAX_LOG=16<<20
SESSION=re.compile(r'duo-pose-[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}')
UUID_RE=re.compile(r'[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def finite(*v):return all(type(x) in (int,float) and math.isfinite(x) for x in v)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def pairs(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate actual marker key');d[k]=v
 return d
def obj(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def blob(raw):
 need(type(raw) is bytes and 0<len(raw)<=8192,'bounded genuine marker')
 return dict(raw=raw.decode('utf8','strict'),sha256=sha(raw))
def unpack(x):
 need(type(x) is dict and set(x)=={'raw','sha256'} and type(x['raw']) is str,'exact raw marker')
 raw=x['raw'].encode();need(0<len(raw)<=8192 and sha(raw)==x['sha256'],'actual marker digest');return obj(raw)
def budget(request,q0,m0,deadline,wall,mono):
 need(finite(request,q0,m0,deadline,wall,mono) and request<=q0<=wall and 0<=m0<=mono,'exact bracket clocks')
 remaining=min(LEAF_CAP,request+FRESH-wall,q0+CAP-wall,m0+CAP-mono,deadline-mono)
 seconds=math.floor(remaining);need(1<=seconds<=LEAF_CAP,'original bracket/query/ACK deadline exhausted')
 return seconds
def start_record(phase,uid,session,request,request_raw,q0,m0,deadline):
 need(phase in PHASES and type(uid) is str and UUID_RE.fullmatch(uid) and type(session) is str and SESSION.fullmatch(session),'exact fresh bracket identity')
 return dict(phase=phase,udid=uid,session=session,request=request,requestRaw=blob(request_raw),queryStart=q0,queryStartMonotonic=m0,caseDeadlineMonotonic=deadline)
def check_start(native,s,phase,uid,session,not_before,deadline):
 need(type(s) is dict and set(s)=={'phase','udid','session','request','requestRaw','queryStart','queryStartMonotonic','caseDeadlineMonotonic'} and s['phase']==phase and s['udid']==uid and s['session']==session and UUID_RE.fullmatch(uid) and SESSION.fullmatch(session),'exact actual pose bracket start identity')
 need(unpack(s['requestRaw'])==s['request'],'exact actual pose request raw')
 times=native.request(s['request'],phase,not_before)
 q0,m0=s['queryStart'],s['queryStartMonotonic']
 need(finite(q0,m0,deadline) and s['caseDeadlineMonotonic']==deadline and times[-1]<=q0 and 0<=m0<=deadline,'exact actual settled-before-bracket chronology')
 return times
def window(s,wall,mono):
 req=s['request']['requestEpoch'];return finite(wall,mono) and s['queryStart']<=wall<=s['queryStart']+CAP and s['queryStartMonotonic']<=mono<=s['queryStartMonotonic']+CAP and wall<=req+FRESH and mono<=s['caseDeadlineMonotonic']
def validate_queries(core,s,events,paths,name=NAME):
 """Replay actual raw query prefix. A failed/partial prefix is never a bracket."""
 need(type(events) is list and len(events)<=3,'bounded one display/2 details attempts')
 status='not-started';before=after=obs=None;schema='not-observed';prior_wall=s['queryStart'];prior_m=s['queryStartMonotonic']
 for i,event in enumerate(events):
  need(status in ('not-started','awaiting-displays','awaiting-details-after'),'query issued after failed prefix')
  need(type(event) is dict and set(event)=={'phase','budgetEpoch','budgetMonotonic','row'} and event['phase']==s['phase'],'exact query phase envelope')
  row=event['row'];core.valid_row(row,True);leaf=LEAVES[i];actual='details' if leaf=='details-after' else leaf
  args=row['argv'];need(len(args)==9 and args[:-1]==CORE_DEV+[actual,'--device',s['udid'],'--json-output'] and row['label']=='coredevice-'+leaf,'exact read-only same-owned-device leaf')
  p=Path(args[-1]);need(p.is_absolute() and str(p)==args[-1] and '..' not in p.parts and '\n' not in args[-1] and '\r' not in args[-1] and p.name=='output.json' and re.fullmatch('duo-coredevice-'+leaf+'-[A-Za-z0-9_]+',p.parent.name) and p not in paths,'distinct private genuine JSON output destination')
  paths.add(p);need(len(canon(event))<=MAX_EVENT and max(len(row['stdout'].encode()),len(row['stderr'].encode()))<=MAX_RAW and (row['json'] is None or row['json']['bytes']<=MAX_RAW),'bounded pose query raw ledger')
  t=row['timing'];bw,bm=event['budgetEpoch'],event['budgetMonotonic']
  need(finite(bw,bm) and prior_wall<=bw<=t['hostStartEpoch']<=t['hostEndEpoch'] and prior_m<=bm<=t['hostStartMonotonic']<=t['hostEndMonotonic'],'ordered actual query budget/timing')
  need(row['timeoutSeconds']==budget(s['request']['requestEpoch'],s['queryStart'],s['queryStartMonotonic'],s['caseDeadlineMonotonic'],bw,bm),'exact original remaining query budget')
  prior_wall=t['hostEndEpoch'];prior_m=t['hostEndMonotonic']
  if not window(s,prior_wall,prior_m):status='query-window-exceeded';continue
  if row['status']!='returned' or row['code']!=0:status=leaf+'-command-failed';continue
  if row['jsonState']!='observed':status=leaf+'-json-unavailable';continue
  if leaf=='displays':
   schema,obs=core.display_evidence(row)
   if obs is None:status='display-schema-review-required';continue
   need(obs['deviceSelfIdentifying'] is False,'display response cannot be self-identified by echo')
   status='awaiting-details-after'
  else:
   state,identity=core.details_evidence(row,s['udid'],name)
   if state!='same-returned-simulated-uuid':status=leaf+'-identity-or-schema-rejected';continue
   if leaf=='details':before=identity;status='awaiting-displays'
   else:
    after=identity
    if after!=before or obs is None:status='details-bracket-mismatch';continue
    status='complete-bracketed-observation'
 return dict(status=status,queryAttempts=len(events),detailsBefore=before,displaySchema=schema,displayObservation=obs,detailsAfter=after,displayAttribution='bracketed-same-simulated-uuid-not-self-identifying' if status=='complete-bracketed-observation' else 'not-established')
def collect(core,s,out,test,emit,logpath):
 # Only the three exact V4 proven read-only leaf queries. No retries, no
 # simctl io, no display/hinge manipulation, no extra readiness command.
 support=core.SUPPORT
 events=[]
 for leaf in LEAVES:
  need(test.poll() is None,'native test exited before bracket leaf')
  bw=time.time();bm=time.monotonic();limit=budget(s['request']['requestEpoch'],s['queryStart'],s['queryStartMonotonic'],s['caseDeadlineMonotonic'],bw,bm)
  def saved(row):
   event=dict(phase=s['phase'],budgetEpoch=bw,budgetMonotonic=bm,row=row)
   need(len(canon(event))<=MAX_EVENT and max(len(row['stdout'].encode()),len(row['stderr'].encode()))<=MAX_RAW and (row['json'] is None or row['json']['bytes']<=MAX_RAW),'bounded pose query raw ledger')
   need(logpath.stat().st_size+len(canon(event))+2048<MAX_LOG,'bounded native bracket private ledger')
   emit({'coredeviceBracketQuery':event});events.append(event)
  driver=core.Actual(support,out,saved)
  row=driver.query(leaf,s['udid'],limit)
  need(len(events)>=1 and events[-1]['row']==row,'actual returned query row not retained')
  result=validate_queries(core,s,events,set())
  need(test.poll() is None,'native test exited during bracket query')
  need(result['status'] in ('awaiting-displays','awaiting-details-after','complete-bracketed-observation'),'actual CoreDevice bracket '+result['status'])
 q1=time.time();m1=time.monotonic()
 need(result['status']=='complete-bracketed-observation' and window(s,q1,m1),'actual complete bracket exceeds original query window')
 return result,q1,m1
def register(core,repo,ref):
 # Used only to bind exact reviewed V4 modules; not device selection.
 core.ROOT_DIR=Path(repo).resolve();core.SOURCE_REF=ref;core.SUPPORT=core.modules(repo,ref)
 return core
def complete_pose(native,core,item,s,events,paths,phase,uid,session,not_before,deadline):
 times=check_start(native,s,phase,uid,session,not_before,deadline)
 need(type(item) is dict and set(item)=={'phase','session','request','requestRaw','queryStart','queryStartMonotonic','queryEnd','queryEndMonotonic','bracket','ackEpoch','ackMonotonic','ackPublishedEpoch','ackPublishedMonotonic','end','endRaw'} and item['phase']==phase and item['session']==session,'exact actual bracketed pose result')
 for k in ('request','requestRaw','queryStart','queryStartMonotonic'):need(item[k]==s[k],'actual bracket/pose start drift')
 observed=validate_queries(core,s,events,paths);need(observed['status']=='complete-bracketed-observation' and canon(item['bracket'])==canon(observed),'actual complete raw bracket differs from report')
 q1,m1,ack,am,ap,apm=(item[k] for k in ('queryEnd','queryEndMonotonic','ackEpoch','ackMonotonic','ackPublishedEpoch','ackPublishedMonotonic'))
 need(finite(q1,m1,ack,am,ap,apm) and window(s,q1,m1) and events[-1]['row']['timing']['hostEndEpoch']<=q1<=ack<=ap<=s['request']['requestEpoch']+FRESH and events[-1]['row']['timing']['hostEndMonotonic']<=m1<=am<=apm<=deadline,'actual bracket/ACK freshness')
 native.pose_window(s['request']['requestEpoch'],times[-1],s['queryStart'],q1,ack)
 need(unpack(item['endRaw'])==item['end'],'exact raw actual post marker')
 end=native.ended(item['end'],phase,ack)
 return end[-1],observed
