"""Bounded private A03 sender phase diagnostic; no native commands of its own."""
import hashlib,json,math,re,time
from pathlib import Path
HOST_SHA='102c3c8c453528bd5fb90799d718390406c97d0046fcb1feccd43f992b3962ea'
VERSION='A03-SENDER-STAGES-1';FILE='sender-stages.json';LIMIT=32<<10
PHASES=('record-start','fixed-before','fixed-after','flow-before','flow-after','fixed-returned','record-end')
SITES=('phase','inspect-guard','runner','documents','folder-count','folder-identity','inventory','past-request','request-read','request-schema','request-clock','request-order','request-recheck','phase-request-deadline','capture-guard','snapshot-first','snapshot-second','snapshot-container','snapshot-transition','snapshot-deadline','capture-ack','capture-row','ack-guard','ack-request','ack-path','ack-create','ack-write','ack-verify','ack-record','record-start','record-end','phase-complete')
COUNTERS=('inspectAttempts','captureAttempts','missingSnapshot','unstableSnapshot','transitionRejected')
EXCEPTIONS=('ValueError','MissingRecord','FileNotFoundError','CalledProcessError','TimeoutExpired','RuntimeError','OSError','PermissionError','KeyError','TypeError','AssertionError','other')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def code(exc):
 n=type(exc).__name__;return n if n in EXCEPTIONS else 'other'
class Trace:
 def __init__(self,commit,device,out,store):
  self.commit=commit;self.device=device;self.out=out;self.store=store;self.rows=[];self.active=None;self.persist='not-entered';self.persistException=None
 def begin(self,phase):
  self.active={'phase':phase,'site':'phase','requestPresence':'unknown','everRequestObserved':False,'status':'entered','exception':None,**{k:0 for k in COUNTERS}}
  self.rows.append(self.active)
 def mark(self,site):
  if self.active is not None:self.active['site']=site
 def bump(self,counter):
  if self.active is not None:self.active[counter]=min(10000,self.active[counter]+1)
 def presence(self,present):
  if self.active is not None:
   self.active['requestPresence']='present' if present else 'absent'
   self.active['everRequestObserved'] |= present
 def complete(self):
  self.mark('phase-complete');self.active['status']='complete'
 def failed(self,exc):
  if self.active is not None:
   self.active['status']='failed';self.active['exception']=code(exc)
 def save(self):
  try:self.store(self.out,self.out/FILE,canonical(dict(version=VERSION,commit=self.commit,device=self.device,rows=self.rows,persist=self.persist,persistException=self.persistException)),LIMIT)
  except (OSError,ValueError,RuntimeError):pass # Never mask original native result.
def once(s,a,b):
 need(s.count(a)==1,'exact sender transform anchor');return s.replace(a,b,1)
def derive(raw):
 need(hashlib.sha256(raw).hexdigest()==HOST_SHA,'exact original sender host')
 s=raw.decode()
 for a,b in (
 ("def request(c,raw,phase,mtime,since,now):","def request(c,raw,phase,mtime,since,now,marker=None):"),
 (" t=c.finite(q['epoch']);need(since<=t<=now"," if marker is not None:marker('request-clock')\n t=c.finite(q['epoch']);need(since<=t<=now"),
 ("  self.folder=None;self.requests={};self.rows=[];self.states={};self.last=0.","  self.folder=None;self.requests={};self.rows=[];self.states={};self.last=0.\n  self.trace=SenderTrace(TRACE_COMMIT,native.udid,out,h.store)"),
 ("  self.guard();root=self.native.runner();docs=root/'Documents';self.h.exact_path(docs,root)","  self.trace.bump('inspectAttempts');self.trace.mark('inspect-guard');self.guard();self.trace.mark('runner');root=self.native.runner();self.trace.mark('documents');docs=root/'Documents';self.h.exact_path(docs,root)"),
 ("  fs=list(docs.glob('a03-normal-*'));need(len(fs)<=1,'ambiguous native runner folder')","  self.trace.mark('folder-count');fs=list(docs.glob('a03-normal-*'));need(len(fs)<=1,'ambiguous native runner folder')"),
 ("  if not fs:return None","  if not fs:self.trace.presence(False);return None"),
 ("  folder=fs[0];self.h.exact_path(folder,root);","  self.trace.mark('folder-identity');folder=fs[0];self.h.exact_path(folder,root);"),
 ("  past={n+x for n in self.requests for x in ('.json','.ack')};p=folder/(phase+'.json');names={x.name for x in folder.iterdir()}","  self.trace.mark('inventory');past={n+x for n in self.requests for x in ('.json','.ack')};p=folder/(phase+'.json');names={x.name for x in folder.iterdir()};self.trace.presence(p.name in names)"),
 ("  for n,row in self.requests.items():","  self.trace.mark('past-request')\n  for n,row in self.requests.items():"),
 ("  raw=self.h.read(folder,p,1024);mtime=p.stat().st_mtime;t=request(self.c,raw,phase,mtime,self.native.since,time.time());need(t>=self.last,'reordered native request')","  self.trace.mark('request-read');raw=self.h.read(folder,p,1024);mtime=p.stat().st_mtime;self.trace.mark('request-schema');t=request(self.c,raw,phase,mtime,self.native.since,time.time(),self.trace.mark);self.trace.mark('request-order');need(t>=self.last,'reordered native request')"),
 ("  p,raw,mtime,t=r;self.guard(stopped);need(","  p,raw,mtime,t=r;self.trace.mark('ack-guard');self.guard(stopped);self.trace.mark('ack-request');need("),
 ("  a=p.with_suffix('.ack');self.h.exact_path(a,p.parent);data=sha(raw).encode()","  self.trace.mark('ack-path');a=p.with_suffix('.ack');self.h.exact_path(a,p.parent);data=sha(raw).encode()"),
 ("  epoch=time.time();fd=os.open(a,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)","  self.trace.mark('ack-create');epoch=time.time();fd=os.open(a,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)"),
 ("  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())","  self.trace.mark('ack-write')\n  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())"),
 ("  need(self.h.read(a.parent,a,128)==data,'actual ACK bytes')","  self.trace.mark('ack-verify');need(self.h.read(a.parent,a,128)==data,'actual ACK bytes')"),
 ("  self.requests[phase]=dict(raw=raw,ack=data,requestEpoch=t,requestMtime=mtime,ackEpoch=epoch)","  self.trace.mark('ack-record');self.requests[phase]=dict(raw=raw,ack=data,requestEpoch=t,requestMtime=mtime,ackEpoch=epoch)"),
 ("   self.guard();a=time.time()","   self.trace.bump('captureAttempts');self.trace.mark('capture-guard');self.guard();a=time.time()"),
 ("   try:container,first=self.native.snapshot();b=time.time();time.sleep(.25);d=time.time();other,second=self.native.snapshot();e=time.time()","   try:self.trace.mark('snapshot-first');container,first=self.native.snapshot();b=time.time();time.sleep(.25);d=time.time();self.trace.mark('snapshot-second');other,second=self.native.snapshot();e=time.time()"),
 ("   except (FileNotFoundError,MissingRecord):time.sleep(.25);continue","   except (FileNotFoundError,MissingRecord):self.trace.bump('missingSnapshot');time.sleep(.25);continue"),
 ("   need(container==other,'actual app data container drift')","   self.trace.mark('snapshot-container');need(container==other,'actual app data container drift')"),
 ("    try:state=transition(self.c,phase,first,self.states)\n    except ValueError:pass\n    else:break","    try:self.trace.mark('snapshot-transition');state=transition(self.c,phase,first,self.states)\n    except ValueError:self.trace.bump('transitionRejected')\n    else:break\n   else:self.trace.bump('unstableSnapshot')"),
 ("  else:raise ValueError('actual stable sample state not observed')","  else:self.trace.mark('snapshot-deadline');raise ValueError('actual stable sample state not observed')"),
 ("  self.guard();need(self.inspect(phase)==r,'actual phase request changed before ACK')","  self.trace.mark('request-recheck');self.guard();same=self.inspect(phase)==r;self.trace.mark('request-recheck');need(same,'actual phase request changed before ACK')"),
 ("  epoch=self.ack(phase,r);self.states[phase]=state\n  self.rows.append","  self.trace.mark('capture-ack');epoch=self.ack(phase,r);self.states[phase]=state\n  self.trace.mark('capture-row');self.rows.append"),
 ("   for phase in REQUESTS:\n    r=None","   for phase in REQUESTS:\n    self.trace.begin(phase);r=None"),
 ("    need(r is not None,'actual phase request missing')","    self.trace.mark('phase-request-deadline');need(r is not None,'actual phase request missing')"),
 ("    if phase=='record-start':self.record=self.start(r[3]);self.guard();self.ack(phase,r)","    if phase=='record-start':self.trace.mark('record-start');self.record=self.start(r[3]);self.guard();self.ack(phase,r)"),
 ("    elif phase=='record-end':self.finish(self.record,r[3]);self.ack(phase,r,stopped=True);self.record=None","    elif phase=='record-end':self.trace.mark('record-end');self.finish(self.record,r[3]);self.ack(phase,r,stopped=True);self.record=None"),
 ("    else:self.capture(phase,r)\n  finally:self.persist()","    else:self.capture(phase,r)\n    self.trace.complete()\n  except BaseException as exc:\n   self.trace.failed(exc);raise\n  finally:\n   try:self.persist();self.trace.persist='ok'\n   except BaseException as exc:self.trace.persist='failed';self.trace.persistException=code(exc);raise\n   finally:self.trace.save()")
 ):s=once(s,a,b)
 return s
def verify(raw,commit,life,checkpoints=None,positive=False):
 need(type(raw) is bytes and 0<len(raw)<=LIMIT,'bounded trace')
 v=json.loads(raw);need(canonical(v)==raw and set(v)=={'version','commit','device','rows','persist','persistException'} and v['version']==VERSION and v['commit']==commit,'exact sender trace identity')
 created=[e for e in life['events'] if e['event']=='created'];need(len(created)==1 and v['device']==created[0]['udid'] and life['commit']==commit,'exact owned sender identity')
 need(sum(e.get('event')=='test-start' for e in life['events'])==1 and sum(e.get('event')=='booted' for e in life['events'])==1,'actual sender lifecycle entry')
 rows=v['rows'];need(type(rows) is list and 1<=len(rows)<=7 and [r['phase'] for r in rows]==list(PHASES[:len(rows)]),'exact phase prefix')
 for i,r in enumerate(rows):
  need(set(r)=={'phase','site','requestPresence','everRequestObserved','status','exception',*COUNTERS} and r['site'] in SITES and r['requestPresence'] in ('unknown','absent','present') and type(r['everRequestObserved']) is bool and (r['requestPresence']!='present' or r['everRequestObserved']),'exact sender phase shape')
  need(all(type(r[k]) is int and 0<=r[k]<=10000 for k in COUNTERS) and all(r[k]<=r['captureAttempts'] for k in COUNTERS[2:]),'bounded phase counters')
  if r['status']=='complete':need(r['site']=='phase-complete' and r['exception'] is None and r['everRequestObserved'] is True and r['inspectAttempts']>=1,'complete actual sender stage')
  else:need(i==len(rows)-1 and r['status']=='failed' and r['exception'] in EXCEPTIONS,'exact terminal sender failure')
  if r['phase'] in ('record-start','record-end'):need(r['captureAttempts']==0,'no state capture in recorder phase')
  elif r['status']=='complete':need(r['captureAttempts']>=1,'state capture required')
 need(v['persist'] in ('ok','failed') and (v['persistException'] in EXCEPTIONS if v['persist']=='failed' else v['persistException'] is None),'exact persist outcome')
 done=[r['phase'] for r in rows if r['status']=='complete']
 if checkpoints is not None:
  need(checkpoints['device']==v['device'] and checkpoints['case']==life['case'],'checkpoint identity')
  ack=list(checkpoints['requests']);want=list(PHASES[:len(ack)])
  need(set(ack)==set(want) and set(done)<=set(ack) and len(ack)<=len(done)+1,'sender ACK prefix binding')
  if len(ack)>len(done):need(rows[-1]['status']=='failed' and rows[-1]['site'] in ('ack-record','capture-row','phase-complete'),'unexpected acknowledged failed stage')
  captures=[x['phase'] for x in checkpoints['rows']]
  need(captures==[x for x in done if x not in ('record-start','record-end')],'exact completed state rows')
 if positive:need(done==list(PHASES) and v['persist']=='ok' and checkpoints is not None,'complete sender trace required')
 last=rows[-1]
 return dict(completedPhases=len(done),lastPhase=last['phase'],lastSite=last['site'],lastStatus=last['status'],lastException=last['exception'],requestPresence=last['requestPresence'],everRequestObserved=last['everRequestObserved'],counts={k:last[k] for k in COUNTERS},persist=v['persist'],persistException=v['persistException'],cause='not-established')
