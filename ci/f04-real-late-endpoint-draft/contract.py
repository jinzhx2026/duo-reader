"""Read-only exact rendezvous request admission; not a host ACK producer or native pass."""
import hashlib,json,re,uuid
SCHEMA='F04-REAL-LATE-ENDPOINT-1';STAGE='A-eligible-before-B'
ROWS=(('A','F04Fruit','苹果是一种水果。\n'),('B','F04Company','苹果是一家科技公司。\n番茄又称西红柿。\n'),('C','F04Tomato','西红柿又称番茄。\n'))
CHANGED='苹果是一种蔬菜。\n'.encode()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
RAW=tuple(t.encode() for _,_,t in ROWS);KEYS=tuple('owned.'+sha(b) for b in RAW)
def unique(pairs):
 d={}
 for k,v in pairs:
  need(k not in d,'duplicate JSON field');d[k]=v
 return d
def parse(raw,limit=16384):
 need(type(raw) is bytes and 0<len(raw)<=limit,'bounded raw JSON')
 return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _ : (_ for _ in ()).throw(ValueError('nonfinite')))
def token(value):
 need(type(value) is str and str(uuid.UUID(value)).upper()==value,'canonical fresh UUID')
 return value
def record(raw,key,paragraphs):
 r=parse(raw,1<<20);need(type(r) is dict and r.get('paragraphCount')==len(paragraphs) and type(r.get('paragraphCount')) is int,'actual paragraph count')
 extracts=r.get('extracts');need(type(extracts) is list,'actual dwell extracts')
 rev='import-1:'+key[6:]
 for i,line in enumerate(paragraphs):
  found=[e for e in extracts if type(e) is dict and type(e.get('index')) is int and e['index']==i]
  need(len(found)==1 and found[0].get('text')==line and found[0].get('capturedRevision')==rev and found[0].get('dwellRevision')==rev,'exact genuine-reader dwell requirement')
 return sha(raw)
def request(raw,nonce,pid,catalog,originals,records):
 # Host must independently obtain all arguments from verified dedicated live
 # process/container and real UI/state checkpoints. No paths are taken from request.
 token(nonce);need(type(pid) is int and pid>0,'independent process ID')
 need(type(catalog) is list and len(catalog)==3 and all(type(x) is dict for x in catalog),'exact disposable catalog')
 need(tuple('owned.'+x.get('id','') for x in catalog)==KEYS and all(x.get('title')==title and x.get('file')==key[6:]+'.txt' for x,(_,title,_),key in zip(catalog,ROWS,KEYS)),'exact three Files imports/order, no foreign volume')
 need(set(originals)==set(records)==set(KEYS) and tuple(originals[k] for k in KEYS)==RAW,'exact independently re-read original bytes')
 rs=[record(records[k],k,t.splitlines()) for k,(_,_,t) in zip(KEYS,ROWS)]
 want=dict(schema=SCHEMA,nonce=nonce,stage=STAGE,pid=pid,keys=list(KEYS),recordsSHA256=rs,originalSHA256=sha(RAW[0]),changedSHA256=sha(CHANGED),bytes=len(RAW[0]))
 got=parse(raw,2048);need(type(got) is dict and set(got)==set(want) and type(got['pid']) is int and type(got['bytes']) is int and got==want,'exact actual request identity/state')
 need(CHANGED!=RAW[0] and len(CHANGED)==len(RAW[0]),'exact same-length valid UTF-8 replacement')
 return want
