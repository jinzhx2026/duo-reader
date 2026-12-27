"""Explicit synthetic fixture and read-only state contract; no native CLI."""
import hashlib,json,os,stat,uuid
from pathlib import Path
KINDS=('malformed','healthy')
STAGES={'malformed':('malformed-launched','malformed-edit-rejected','malformed-relaunched'),'healthy':('healthy-launched','healthy-batch-rejected','healthy-individual-retry','healthy-relaunched')}
TEXT={'healthy':b'D10 healthy synthetic archive copy.\nSecond paragraph.\n','missing':b'D10 missing synthetic archive copy.\nNot installed.\n','duplicate':b'D10 duplicate synthetic original.\n'}
TITLES={'healthy':'D10 Healthy Fixture','missing':'D10 Missing Fixture','duplicate':'D10 Duplicate Fixture'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def unique(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate JSON key');d[k]=v
 return d
def parse(raw):return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def book(kind):
 id=sha(TEXT[kind]);return dict(id=id,title=TITLES[kind],author='Synthetic D10',file=id+'.txt',hints=TITLES[kind],group='inbox',manual=True)
def manifest(kind):
 need(kind in KINDS,'unknown fixture')
 # Exact supported model shape. One inbox group, no actual prior history.
 groups=[dict(id='inbox',name='待整理',words=[])]
 def removed(b,p):return dict(book=b,position=p,batch='00000000-0000-4000-8000-000000000010')
 if kind=='malformed':
  b=book('duplicate');return dict(groups=groups,volumes=[b,b],automatic=False,removed=[removed(b,0),removed(b,1)])
 return dict(groups=groups,volumes=[],automatic=True,removed=[removed(book('healthy'),0),removed(book('missing'),1)])
def files(kind):
 m=manifest(kind);b=book('duplicate' if kind=='malformed' else 'healthy');return {'index.json':canonical(m),b['file']:TEXT['duplicate' if kind=='malformed' else 'healthy']}
def normal_manifest(kind):
 m=manifest(kind);need(kind=='healthy','invalid retry')
 m['volumes']=[book('healthy')];m['removed']=m['removed'][1:];return m
def read(root,path,limit):
 need(root.is_absolute() and root.resolve()==root and path.is_relative_to(root) and path.resolve()==path,'unsafe snapshot path')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,'unsafe snapshot file')
  raw=f.read(limit+1);b=os.fstat(f.fileno())
  need(len(raw)==a.st_size==b.st_size and (a.st_dev,a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_mtime_ns,b.st_ctime_ns),'unstable snapshot')
 return raw
def capture(container,kind,stage):
 """Read-only exact owned container passed by independently verified live host."""
 root=container/'Library/Application Support/Collection'
 need(container.is_absolute() and container.resolve()==container and root.is_dir() and root.resolve()==root,'unsafe collection root')
 want=files(kind);names={p.name for p in root.iterdir() if p.suffix in ('.txt','.epub','.pdf','.docx') or p.name=='index.json'}
 need(names==set(want),'unexpected/missing actual catalog or original')
 raw={n:read(root,root/n,1<<20) for n in want};validate(kind,stage,raw);return raw
def validate(kind,stage,raw):
 need(kind in KINDS and stage in STAGES[kind],'wrong stage')
 want=files(kind);need(set(raw)==set(want),'exact synthetic original inventory')
 for n in want:
  if n!='index.json':need(raw[n]==want[n],'synthetic source changed')
 if kind=='malformed' or stage in ('healthy-launched','healthy-batch-rejected'):
  need(raw['index.json']==want['index.json'],'raw original synthetic manifest changed')
 else:
  need(parse(raw['index.json'])==normal_manifest(kind),'actual retry catalog mismatch')
 return {n:sha(v) for n,v in raw.items()}
def verify_sequence(kind,rows):
 need(type(rows) is dict and tuple(rows)==STAGES[kind],'exact complete ordered stage sequence')
 result={stage:validate(kind,stage,raw) for stage,raw in rows.items()}
 if kind=='healthy':
  need(rows['healthy-individual-retry']['index.json']==rows['healthy-relaunched']['index.json'],'successful retry manifest rewritten/drifted after restart')
 return result
