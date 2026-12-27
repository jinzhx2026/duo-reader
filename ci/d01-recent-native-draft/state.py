"""Actual D01 state: independent app-container preference and fixture bytes."""
import base64,hashlib,json,plistlib,re,uuid
BOOKS=('reader.sample.mist','reader.sample.river')
STAGES=('fallback-ground','fallback-upper','one-after-mist','selected-river','two-after-river','two-after-repeat','one-after-unpin','fallback-after-clear')
ORDERS=([],[],[0],[0],[1,0],[0,1],[1],[])
OWNED='owned.'+format(99,'064x')
def need(x,msg):
 if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def unique(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate JSON field');d[k]=v
 return d
def obj(b):return json.loads(b,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
class UniqueDict(dict):
 def __setitem__(self,k,v):
  need(k not in self,'duplicate plist key');super().__setitem__(k,v)
def uid(s):
 need(type(s) is str and str(uuid.UUID(s)).upper()==s.upper(),'invalid UUID');return s.upper()
def blob(raw):return dict(bytes=len(raw),sha256=sha(raw),base64=base64.b64encode(raw).decode())
def unblob(v,limit=1<<20,empty=False):
 need(type(v) is dict and set(v)=={'bytes','sha256','base64'} and type(v['bytes']) is int and (0 if empty else 1)<=v['bytes']<=limit and type(v['base64']) is str and len(v['base64'])==4*((v['bytes']+2)//3),'raw blob bounds')
 raw=base64.b64decode(v['base64'],validate=True);need(blob(raw)==v,'raw blob identity');return raw
def reading(raw):
 r=obj(raw);need(type(r) is dict and type(r.get('page')) is int and r['page']==0 and r.get('bookmarks')==[] and type(r.get('visited')) is list and len(r['visited'])==1 and type(r['visited'][0]) is int and r['visited'][0]==0,'actual sample first-page record')
 need(all(r.get(n) in (None,{},[]) for n in ('annotations','extracts','savedPassages')) and r.get('paragraphCount') is None,'unexpected reading mutation');return r
def snapshot(raw):
 a=obj(raw);need(type(a) is dict and set(a)=={'container','fixture','catalog','original','prefs'},'actual state envelope')
 uid(a['container']);need(type(a['fixture']) is str and a['fixture'].startswith('FiveRacks-'),'actual fixture UUID');uid(a['fixture'].removeprefix('FiveRacks-'))
 cat=unblob(a['catalog'],128<<10);original=unblob(a['original'],4096);prefs=unblob(a['prefs'],2<<20,empty=True)
 c=obj(cat);need(type(c) is dict and type(c.get('volumes')) is list and len(c['volumes'])==1 and c.get('bin') in (None,[]) and c.get('removed') in (None,[]),'actual single unread fixture')
 volume=c['volumes'][0];expected=dict(id=OWNED.removeprefix('owned.'),title='第五架校验册',author='目录测试',file='sample99.txt',hints='样本\n仅供楼层定位',group='tech',manual=True)
 need(all(volume.get(k)==v for k,v in expected.items()) and volume.get('source') is None and original==expected['hints'].encode(),'actual unread fixture identity')
 values=plistlib.loads(prefs,dict_type=UniqueDict) if prefs else {}
 need(type(values) is dict or isinstance(values,UniqueDict),'actual preferences')
 need(not any(k=='library.personalShelf.v1' or k.startswith('test.order.') or k.startswith('owned.') or (k.startswith('reader.sample.') and k not in BOOKS) for k in values),'unexpected injected history/records')
 keys=[k for k in values if k.startswith('test.recents.')];need(len(keys)<=1,'unique actual random recent history')
 key=keys[0] if keys else None
 order=[]
 if key:
  uid(key.removeprefix('test.recents.'));b=values[key]
  need(type(b) is bytes and len(b)<=4096,'actual history data');o=obj(b)
  need(type(o) is dict and set(o)=={'favorites','recent'} and o['favorites']==[] and type(o['recent']) is list and all(x in BOOKS for x in o['recent']) and len(set(o['recent']))==len(o['recent']),'actual isolated history')
  order=[BOOKS.index(x) for x in o['recent']]
 records={}
 for k in BOOKS:
  if k in values:
   b=values[k];need(type(b) is bytes and len(b)<=64<<10,'actual sample record data')
   records[k]=reading(b)
 return dict(container=a['container'],fixture=a['fixture'],catalogSHA256=sha(cat),originalSHA256=sha(original),key=key,order=order,records=records)
def validate_prefix(rows):
 need(type(rows) is dict and list(rows)==list(STAGES[:len(rows)]) and 0<len(rows)<=len(STAGES),'exact D01 stage prefix')
 key=None;fixture=None;old={}
 for i,(stage,row) in enumerate(rows.items()):
  need(type(row) is dict and set(row)=={'mode','snapshot'} and row['mode']==stage,'actual request stage')
  s=row['snapshot'];need(set(s)=={'container','fixture','catalogSHA256','originalSHA256','key','order','records'},'actual D01 state schema')
  identity=tuple(s[x] for x in ('container','fixture','catalogSHA256','originalSHA256'))
  need(fixture in (None,identity),'actual fixture/data container changed');fixture=identity
  if s['key'] is not None:
   need(key in (None,s['key']),'actual history key changed');key=s['key']
  elif key is not None:raise ValueError('actual history key disappeared')
  need(s['order']==ORDERS[i] and (i<2 or key is not None),'actual recent history mismatch')
  wanted=set(BOOKS[:0 if i<2 else 1 if i<4 else 2]);need(set(s['records'])==wanted,'unexpected actual sample reading state')
  for k,v in old.items():need(s['records'][k]==v,'actual prior sample semantic record changed')
  old=s['records']
 return dict(checkpoints=len(rows),scope='ordinary-phone-live-history-and-original-only',historyStages=list(rows),visual='not-evaluated')
