"""Passive local E07 preference/actual sample-reading record state contract."""
import base64,hashlib,json,plistlib,uuid
KEY='desk.localInsights.consent.v1';LEGACY='desk.localInsights'
BOOKS=('reader.sample.mist','reader.sample.night')
STAGES=('initial-off','pair-off','pair-on','cold-on','pair-revoked','pair-reenabled','final-cold-off')
ON={'pair-on','cold-on','pair-reenabled'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def unique(rows):
 out={}
 for k,v in rows:need(k not in out,'duplicate JSON key');out[k]=v
 return out
def obj(raw):return json.loads(raw,object_pairs_hook=unique)
class UniqueDict(dict):
 def __setitem__(self,k,v):
  need(k not in self,'duplicate plist key');super().__setitem__(k,v)
def blob(raw):
 return dict(bytes=len(raw),sha256=sha(raw),base64=base64.b64encode(raw).decode())
def unblob(v,limit=1<<20,empty=False):
 need(type(v) is dict and set(v)=={'bytes','sha256','base64'} and type(v['bytes']) is int and (0 if empty else 1)<=v['bytes']<=limit and type(v['base64']) is str and len(v['base64'])==4*((v['bytes']+2)//3),'record blob bounds')
 raw=base64.b64decode(v['base64'],validate=True);need(blob(raw)==v,'record blob identity');return raw
def uid(v):
 need(type(v) is str and str(uuid.UUID(v)).upper()==v.upper(),'bad UUID');return v.upper()
def snapshot(raw):
 # Only selected actual local preferences are retained; no other user data.
 need(type(raw) is bytes and len(raw)<=4<<20,'preference size')
 values=plistlib.loads(raw,dict_type=UniqueDict) if raw else {}
 need(isinstance(values,dict) and LEGACY not in values and not any(k.startswith('owned.') or (k.startswith('reader.sample.') and k not in BOOKS) for k in values),'unexpected old/owned state in fresh E07 device')
 token=values.get(KEY);need(token is None or type(token) is str,'bad consent preference type')
 records={}
 for k in BOOKS:
  if k in values:
   v=values[k];need(type(v) is bytes and 0<len(v)<=1<<20,'actual sample reading record bound');records[k]=blob(v)
 return dict(token=token,records=records)
def record(raw):
 r=obj(raw);need(type(r) is dict and type(r.get('page')) is int and r['page']==0 and type(r.get('visited')) is list and len(r['visited'])==1 and type(r['visited'][0]) is int and r['visited'][0]==0 and r.get('bookmarks')==[],'actual first-page visit missing')
 need(r.get('annotations') in (None,{}) and r.get('savedPassages') in (None,[]) and r.get('extracts') in (None,[]),'unexpected note/bookmark/extract mutation')
 return r
def validate_prefix(rows):
 need(type(rows) is dict and list(rows)==list(STAGES[:len(rows)]) and 0<len(rows)<=len(STAGES),'exact E07 checkpoint prefix')
 first=None;tokens=[]
 for stage,row in rows.items():
  need(type(row) is dict and set(row)=={'mode','snapshot'},'checkpoint state schema')
  mode=row['mode'];s=row['snapshot'];need(type(s) is dict and set(s)=={'token','records'},'passive snapshot schema')
  token=s['token'];records=s['records'];need(type(records) is dict,'record inventory')
  if stage in ON:
   need(mode in ('available-idle','unavailable'),'actual local availability observation missing');t=uid(token);need(token==t,'actual consent UUID representation')
   if stage=='pair-on':tokens.append(t)
   elif stage=='cold-on':need(tokens==[t],'cold opt-in token changed')
   else:need(len(tokens)==1 and t!=tokens[0],'re-enable reused revoked token');tokens.append(t)
  else:need(token in (None,'') and (mode=='desk' if stage=='initial-off' else mode=='disabled'),'consent revoked/default off or real unavailable card mismatch')
  if stage=='initial-off':need(records=={},'pre-seeded sample records');continue
  need(set(records)==set(BOOKS),'actual two sample reading records required')
  for b in records.values():record(unblob(b))
  if first is None:first=records
  else:need(records==first,'actual reading record bytes changed after passive card/settings')
 return dict(checkpoints=len(rows),sampleRecords=0 if first is None else 2,consentCycles=len(tokens),scope='local-consent-and-original-only',modelInference='not-requested',visual='not-evaluated')
