"""Typed R1 diagnostic shape replay only; never authenticates native success."""
import json,math,re,uuid
FIXTURE='f0ddad0c0292767329da59d3e3939d3c7475906465e5ec69a6e75c0aed72568e'
PHASES={'idle','tracking','interacting','decelerating','animating','unknown'}
ISSUES={'layout-cap','invalid-viewport','invalid-context','line-cap','invalid-tagged-layout','no-tagged-layout'}
FLAGS={'active','idle','closing','tools','noteBlocked','notePresented','lamp','lampOpening','historical','failed','leasePresent','progressPresent'}
CTX=FLAGS|{'viewportWidth','viewportHeight','foldInset','revision'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def unique(rows):
 out={}
 for k,v in rows:need(k not in out,'duplicate JSON');out[k]=v
 return out
def finite(v,limit=1_000_000):
 return type(v) in (int,float) and math.isfinite(v) and abs(v)<=limit
def rect(v):
 need(type(v) is dict and set(v)=={'x','y','width','height'} and all(finite(x) for x in v.values()) and v['width']>=0 and v['height']>=0,'bounded typographic rect')
def sample(s):
 need(type(s) is dict and {'context','rows','issues'}<=set(s)<={'context','rows','issues','observerGlobal'},'exact layout sample')
 c=s['context'];need(type(c) is dict and CTX<=set(c)<=CTX|{'readerGlobal','requestedParagraph'},'exact context schema')
 need(all(type(c[k]) is bool for k in FLAGS),'actual context flags')
 need(all(finite(c[k]) for k in ('viewportWidth','viewportHeight','foldInset')) and type(c['revision']) is int and 0<=c['revision']<=1_000_000,'bounded context')
 if 'requestedParagraph' in c:need(type(c['requestedParagraph']) is int and 0<=c['requestedParagraph']<7,'fixture anchor')
 if 'readerGlobal' in c:rect(c['readerGlobal'])
 if 'observerGlobal' in s:rect(s['observerGlobal'])
 issues=s['issues'];need(type(issues) is list and len(issues)<=64 and all(x in ISSUES for x in issues) and issues==sorted(issues),'bounded diagnostic issues')
 rows=s['rows'];need(type(rows) is list and len(rows)<=7,'bounded layout rows')
 previous=-1
 for r in rows:
  need(type(r) is dict and set(r)=={'paragraph','truncated','originX','originY','lineRects','runRects','slices'},'exact layout row, no source-range field')
  i=r['paragraph'];need(type(i) is int and previous<i<7,'unique ordered fixture rows');previous=i
  need(type(r['truncated']) is bool and finite(r['originX']) and finite(r['originY']) and type(r['slices']) is int and 0<r['slices']<=2048,'actual typographic observation')
  for key,limit in (('lineRects',128),('runRects',512)):
   rs=r[key];need(type(rs) is list and 0<len(rs)<=limit,'bounded actual layout counts')
   for x in rs:rect(x)
 return rows,issues
def replay(raw,nonce,pid):
 """Caller must separately authenticate actual packet/clip/source/commit identity."""
 need(type(raw) is bytes and 0<len(raw)<=2<<20 and type(pid) is int and pid>0 and type(nonce) is str and str(uuid.UUID(nonce))==nonce,'bounded exact packet identity')
 v=json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
 need(type(v) is dict and set(v)=={'schema','nonce','fixture','pid','capped','completedOnDisappear','events'} and (v['schema'],v['nonce'],v['fixture'],v['pid'])==('E06-R1-TYPED-LAYOUT-OBSERVATION-1',nonce,FIXTURE,pid),'exact private diagnostic identity')
 need(type(v['pid']) is int and type(v['capped']) is bool and type(v['completedOnDisappear']) is bool,'exact report flags')
 events=v['events'];need(type(events) is list and len(events)<=96,'bounded actual event ledger')
 epoch=uptime=0;layout_samples=usable=0;scroll=0;phases=[];paragraphs=set();issues=0
 for index,e in enumerate(events):
  need(type(e) is dict and {'sequence','uptime','epoch','type'}<=set(e) and e['sequence']==index and type(e['sequence']) is int,'ordered exact events')
  need(finite(e['uptime'],1e12) and finite(e['epoch'],1e12) and epoch<=e['epoch'] and uptime<=e['uptime'],'actual clock order')
  epoch=e['epoch'];uptime=e['uptime']
  if e['type']=='layout':
   need(set(e)=={'sequence','uptime','epoch','type','sample'},'layout event shape')
   rows,bad=sample(e['sample']);layout_samples+=1;issues+=len(bad)
   if rows and not bad:usable+=1;paragraphs.update(r['paragraph'] for r in rows)
  elif e['type']=='scroll':
   need(set(e)=={'sequence','uptime','epoch','type','oldPhase','newPhase','offsetX','offsetY'} and e['oldPhase'] in PHASES and e['newPhase'] in PHASES and finite(e['offsetX']) and finite(e['offsetY']),'actual scroll geometry shape')
   scroll+=1;phases.append(e['newPhase'])
  elif e['type']=='invalid-scroll-offset':
   need(set(e)=={'sequence','uptime','epoch','type','oldPhase','newPhase'} and e['oldPhase'] in PHASES and e['newPhase'] in PHASES,'invalid scroll diagnostic shape');issues+=1
  else:raise ValueError('unknown event type')
 complete=not v['capped'] and v['completedOnDisappear'] and usable>0
 return dict(classification='typed-layout-packet-shape-only' if complete else 'incomplete-typed-layout-packet-shape',layoutSamples=layout_samples,usableLayoutSamples=usable,diagnosticIssueCount=issues,taggedParagraphs=sorted(paragraphs),scrollEvents=scroll,sawInteractingAndIdle=('interacting' in phases and 'idle' in phases[phases.index('interacting')+1:]),sourceRangeProof=False,glyphVisibilityProof=False,occlusionProof=False,readingProof=False,chapterEndProof=False,nativeProof=False,authenticated=False)
