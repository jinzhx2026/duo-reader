"""Pure structural raw-state and time checks for a future A03 normal route receipt."""
import base64,hashlib,json,math,re
KEY='reader.sample.mist'
PHASES=('fixed-before','fixed-after','flow-before','flow-after','fixed-returned')
CASE='DuoReaderUITests/A03NormalLaunchUITests/testNormalFixedContinuousAnchorRoundTrip'
CLIP='01-normal-launch'
VERSION='A03-NORMAL-1'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def finite(x):
 need(type(x) in (int,float) and math.isfinite(x),'invalid epoch/state number');return float(x)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pairs(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate JSON key');d[k]=v
 return d
def parse(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite record')))
def blob(raw):return dict(bytes=len(raw),sha256=sha(raw),base64=base64.b64encode(raw).decode())
def decode(v):
 need(type(v) is dict and set(v)=={'bytes','sha256','base64'} and type(v['bytes']) is int and 0<v['bytes']<=1<<20 and type(v['base64']) is str and len(v['base64'])==4*((v['bytes']+2)//3),'invalid bounded raw sample record')
 raw=base64.b64decode(v['base64'],validate=True);need(blob(raw)==v,'raw sample record digest mismatch');return raw
def state(raw,flow):
 r=parse(raw);need(type(r) is dict and type(r.get('page')) is int and r['page']==1,'original fixed page2 anchor drift')
 need(r.get('continuous') is True if flow else r.get('continuous') in (None,False) and type(r.get('continuous')) in (type(None),bool),'wrong actual continuous mode')
 for key in ('bookmarks','annotations','savedPassages'):
  need(r.get(key) in ([],{},None),'unexpected note/bookmark mutation')
 seen=r.get('visited');need(type(seen) is list and 1 in seen and all(type(x) is int and x>=0 for x in seen),'actual original page visit absent')
 pos=r.get('flowPosition')
 if pos is not None:
  need(type(pos) is str and len(pos)<=1<<20,'invalid flow position bytes')
  base64.b64decode(pos,validate=True)
 return r
def validate(rows,uid,container,release,end):
 need(re.fullmatch(r'[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}',uid) and re.fullmatch(r'[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}',container),'exact simulator/app container identity')
 need(type(rows) is list and len(rows)==len(PHASES),'exact five raw checkpoints')
 last=finite(release);states=[]
 for phase,row in zip(PHASES,rows):
  need(type(row) is dict and set(row)=={'phase','device','container','key','requestEpoch','firstReadStart','firstReadEnd','secondReadStart','secondReadEnd','ackEpoch','uiAckEpoch','first','second'} and (row['phase'],row['device'],row['container'],row['key'])==(phase,uid,container,KEY),'wrong exact checkpoint identity')
  t=[finite(row[k]) for k in ('requestEpoch','firstReadStart','firstReadEnd','secondReadStart','secondReadEnd','ackEpoch','uiAckEpoch')]
  need(last<=t[0]<=t[1]<=t[2]<=t[3]<=t[4]<=t[5]<=t[6]<=end,'wrong actual read-only handshake order')
  a,b=decode(row['first']),decode(row['second']);need(a==b,'unstable raw actual sample record')
  states.append(state(a,phase.startswith('flow-')));last=t[-1]
 need(states[0]==states[1],'actual fixed tool cycle changed record')
 need(states[2]==states[3],'actual continuous tool cycle changed record')
 need(states[4].get('flowPosition')==states[3].get('flowPosition'),'actual fixed return changed flow anchor bytes')
 return dict(fixedPage=2,continuousToolCycleUnchanged=True,flowAnchorStored=states[3].get('flowPosition') is not None,lastCheckpoint=last)
def original_span(pts,request,ready,released,first_ui,last_ui,end,stop):
 # Caller must first independently validate original encoded sample table,
 # native full decode, exact raw PTS/count/geometry/digest, normal recorder exit.
 need(type(pts) is list and len(pts)>1,'actual original sample ledger absent')
 times=[finite(x) for x in pts];need(all(a<b for a,b in zip(times,times[1:])),'original sample repeats/nonincrease')
 req,rd,rel,first,last,finish,st=[finite(v) for v in (request,ready,released,first_ui,last_ui,end,stop)]
 need(req<=rd<=rel<=first<=last<=finish<=st,'wrong capture UI chronology')
 span=times[-1]-times[0]
 need(-.01<=times[0]<=1 and max(0,last-rel-2,finish-rel-2)<=span<=st-req+2,'original span does not cover actual UI')
 return {'span':span,'required':max(0,finish-rel-2),'maxGap':max(b-a for a,b in zip(times,times[1:]))}
