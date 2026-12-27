"""Replay the exact pre-tap actual PNG and same-process decoder/entry raw gate."""
import hashlib,importlib.util,json,re,uuid
from pathlib import Path
SOURCE='ci/b02-real-canopy-failure-draft'
FREEZE='bb26af69f7f53bdfa35d9466b4a5927585afd72f';TREE='3204dc78a0853af9bc4f113009e8b717e556d378'
EVIDENCE_SHA='aa73a967f3dcf7361802fe5f13f5c6c5c172f637dab85b30022f6625f2549495'
REST='DuoReader/Assets.xcassets/CanopyRest.imageset/CanopyRest.png';BOOK='DuoReader/Assets.xcassets/BookCanopy.imageset/BookCanopy.png'
BAD_SHA='013c358de5807708bcb827084659b8d5de05c222e73350256ca41aabf1ecae0c'
LIMITS={'launch.json':4096,'gate.json':4096,'gate.ack.json':4096,'audit-before.tsv':2<<20,'audit-gate.tsv':2<<20,'audit-final.tsv':2<<20,'canopy-rest.png':24<<20,'tap.json':4096,'end.json':4096}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def unique(rows):
 out={}
 for k,v in rows:need(k not in out,'duplicate JSON key');out[k]=v
 return out
def obj(b):return json.loads(b,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def uid(s):
 need(type(s) is str and re.fullmatch('[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',s),'exact native UUID')
 return str(uuid.UUID(s))
def exact_module(repo,git,ref):
 repo=Path(repo).resolve();p=SOURCE+'/evidence.py';raw=git(repo,'show',FREEZE+':'+p)
 need(sha(raw)==EVIDENCE_SHA and raw==git(repo,'show',ref+':'+p) and (repo/p).resolve()==repo/p and (repo/p).read_bytes()==raw,'exact B02 native observation gate')
 spec=importlib.util.spec_from_file_location('b02_independent_observation_gate',repo/p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 return m
def evaluate(repo,git,commit,raw,accepted,finished,device):
 """Device is the independently verified exact native lease UUID.
 Raw accessor reads only bounded immutable receipt members; accepted/finished
 are actual host adapter return records, never evidence by themselves."""
 e=exact_module(repo,git,commit)
 need(type(accepted) is dict and type(finished) is dict,'actual host metadata')
 need(accepted.get('udid')==uid(device),'same independently owned simulator')
 ids=[accepted.get(k) for k in ('appContainer','runnerContainer','bundleContainer')]
 need(all(uid(k)==k for k in ids) and len(set(ids))==3,'same app/runner/bundle identity bindings')
 launch=e.marker(raw('launch.json'),('epoch',))['epoch'];req=e.marker(raw('gate.json'),('epoch','width','height'));request=req['epoch']
 need(req['height']>req['width']>0,'actual portrait native request')
 tap=e.marker(raw('tap.json'),('epoch',))['epoch'];end=e.marker(raw('end.json'),('epoch',))['epoch']
 a,b,ack0,ack1=map(e.num,(accepted['captureStart'],accepted['captureEnd'],accepted['ackStart'],accepted['ackEnd']))
 need(launch<=request<=a<=b<=ack0<=ack1<request+55 and ack1<=tap<=end,'actual screenshot/ACK/tap chronology')
 before,gated,after=(raw(n) for n in ('audit-before.tsv','audit-gate.tsv','audit-final.tsv'))
 need(e.prefix(before,gated),'same append-only before/gate audit')
 g0=e.gate(before,launch,request,a,a);g1=e.gate(gated,launch,request,a,b)
 need(g0['pid']==g1['pid'] and g0['failureEpoch']==g1['failureEpoch'] and g0['completeEpoch']==g1['completeEpoch'],'same actual callback and app PID through screenshot')
 rest=git(repo,'show',commit+':'+REST);book=git(repo,'show',commit+':'+BOOK)
 png=raw('canopy-rest.png');visual=e.poster(png,rest,book)
 expected={**g1,**visual,'udid':uid(device),'appContainer':ids[0],'runnerContainer':ids[1],'bundleContainer':ids[2],'resourceSHA256':BAD_SHA,'captureStart':a,'captureEnd':b,'ackStart':ack0,'ackEnd':ack1}
 need(canonical(accepted)==canonical(expected),'actual host observation metadata mismatch')
 ack=obj(raw('gate.ack.json'))
 need(type(ack) is dict and set(ack)=={'requestEpoch','captureEnd','snapshotSHA256','auditSHA256'} and e.num(ack['requestEpoch'])==request and e.num(ack['captureEnd'])==b and ack['snapshotSHA256']==sha(png) and ack['auditSHA256']==sha(gated),'exact original XCTest ACK')
 result=e.final(gated,after,launch,ack1,tap,end)
 need(result['pid']==g1['pid'] and canonical(result)==canonical(finished),'actual post-tap same-process result mismatch')
 return {'device':uid(device),'pid':g1['pid'],'launchEpoch':launch,'requestEpoch':request,'captureStart':a,'captureEnd':b,'ackStart':ack0,'ackEnd':ack1,'tapMarkerEpoch':tap,'endEpoch':end,'failureEpoch':g1['failureEpoch'],'completeEpoch':g1['completeEpoch'],'tapEpoch':result['tapEpoch'],'readyEpoch':result['readyEpoch'],'poster':visual,'auditSHA256':result['auditSHA256'],'appContainer':ids[0],'runnerContainer':ids[1],'bundleContainer':ids[2],'resourceSHA256':BAD_SHA,'scope':'actual-decoder-failure-static-poster-and-tap-only','originalVideoReviewedByObservation':False}
