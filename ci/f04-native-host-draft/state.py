"""Strict actual F04 state/corruption invariant, no product imports or state writes."""
import base64,hashlib,json,plistlib,re
ORIGINALS=('6e7e33b995061981b568a87ccae556b2e9c83f3a215d313eaef70db18daf1f6f','47ca86b8f56f08a27762b7ae0ff2d8cd9f6de9979d862815220418cb5f919784')
STAGES=('baseline','malformed-before','malformed-after','duplicate-before','duplicate-after','restored','final')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate JSON key');d[k]=v
 return d
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def jsonobj(b):return json.loads(b,object_pairs_hook=unique)
def blob(raw):return dict(size=len(raw),sha256=sha(raw),base64=base64.b64encode(raw).decode())
def decode(v,limit):
 need(type(v) is dict and set(v)=={'size','sha256','base64'} and type(v['size']) is int and 0<=v['size']<=limit and type(v['base64']) is str and len(v['base64'])==4*((v['size']+2)//3),'F04 evidence blob bound')
 raw=base64.b64decode(v['base64'],validate=True);need(blob(raw)==v,'F04 evidence blob digest');return raw

def expected(join):
 left,right=ORIGINALS
 def loc(d):return dict(key='owned.'+d,revision='import-1:'+d,paragraph=0)
 result=dict(relation='alias',left=loc(left),right=loc(right))
 if join:result['display']='join'
 return result

def invariant(rows):
 need(set(rows)=={'catalog','fixture','prefs','decision',*ORIGINALS},'exact F04 snapshot fields')
 cat=jsonobj(rows['catalog']);need(type(cat) is dict and type(cat.get('volumes')) is list and len(cat['volumes'])==2 and cat.get('removed') in (None,[]),'actual isolated catalog')
 need({x.get('id') for x in cat['volumes']}==set(ORIGINALS),'actual expected catalog originals')
 for x in cat['volumes']:need(x['file']==x['id']+'.epub','actual catalog source filename')
 prefs=plistlib.loads(rows['prefs']);fixture=plistlib.loads(rows['fixture']);need(type(prefs) is dict and type(fixture) is dict and len(fixture)==7 and fixture['catalog']==rows['catalog'],'actual fixture baseline catalog')
 result={'catalog':rows['catalog'],'fixture':rows['fixture']}
 for d in ORIGINALS:
  k='owned.'+d;need(sha(rows[d])==d and fixture[k+'.source']==rows[d] and fixture[k]==prefs[k] and type(prefs[k+'.paragraph']) is int and prefs[k+'.paragraph']==1,'actual source/record/anchor drift')
  rec=jsonobj(prefs[k]);need(rec.get('page')==1 and rec.get('paragraphCount')==3 and 1 in rec.get('bookmarks',[]),'actual fixture progress/record shape')
  result[d]=rows[d];result[k]=prefs[k];result[k+'.paragraph']=prefs[k+'.paragraph']
 return result

def validate_prefix(snapshots):
 need(tuple(snapshots)==STAGES[:len(snapshots)] and 1<=len(snapshots)<=len(STAGES),'actual F04 checkpoint order')
 baseline=None;prior=None
 for stage,rows in snapshots.items():
  current=invariant(rows)
  if baseline is None:baseline=current
  need(current==baseline,'actual original/catalog/record/anchor changed')
  raw=rows['decision']
  if stage=='baseline':need(jsonobj(raw)==[expected(True)],'actual baseline manual grouping absent')
  elif stage.startswith('malformed'):
   need(raw==b'broken','actual malformed bytes changed')
   if stage.endswith('after'):need(raw==prior,'actual malformed undo altered file')
  elif stage.startswith('duplicate'):
   need(jsonobj(raw)==[expected(True),expected(True)],'actual duplicate records changed')
   if stage.endswith('after'):need(raw==prior,'actual duplicate undo altered file')
  else:
   need(jsonobj(raw)==[expected(False)],'actual final confirmation/ungroup mismatch')
   if stage=='final':need(raw==prior,'actual new-process decision changed')
  prior=raw
 return dict(scope='actual-f04-read-only-negative-state',stages=len(snapshots),sourceDigests=list(ORIGINALS))
