"""Read-only actual disposable D04 consumer synthetic originals/catalog proof."""
import base64,hashlib,json,uuid
STAGES=('a-selected','a-archived','ground-unfiltered','ground-retained')
A='44104a459bf108e0e5584cca97e57bd4504d3cb144233d418986309e3ec3c47c'
ORIGINALS={A:b'Orbit Harbor A.\nD04 synthetic local archive test A.\n'}
GROUPS={A:('orbit-d05','星港深空观测与航行档案甲')}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def unique(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate JSON');d[k]=v
 return d
def obj(raw):return json.loads(raw,object_pairs_hook=unique)
def blob(b):return dict(bytes=len(b),sha256=sha(b),base64=base64.b64encode(b).decode())
def unblob(v,limit):
 need(type(v) is dict and set(v)=={'bytes','sha256','base64'} and type(v['bytes']) is int and 0<v['bytes']<=limit and type(v['base64']) is str and len(v['base64'])==4*((v['bytes']+2)//3),'bounded raw evidence')
 b=base64.b64decode(v['base64'],validate=True);need(blob(b)==v,'raw bytes identity');return b
def expected(id):
 return dict(id=id,title='Orbit1',author='目录测试',file=id+'.txt',hints=ORIGINALS[id].decode(),group=GROUPS[id][0],manual=True)
def check_item(v,id):
 need(type(v) is dict and set(v) in (set(expected(id)),set(expected(id))|{'source'}) and v.get('source') is None and type(v.get('manual')) is bool and all(v.get(k)==x for k,x in expected(id).items()),'actual digest-addressed synthetic catalog identity')
def snapshot(cat,files):
 need(type(cat) is bytes and 0<len(cat)<=2<<20 and type(files) is dict and len(files)==1,'raw catalog/original inventory')
 return dict(catalog=blob(cat),files={k:blob(v) for k,v in files.items()})
def validate_prefix(rows):
 need(type(rows) is dict and list(rows)==list(STAGES[:len(rows)]) and 0<len(rows)<=len(STAGES),'actual D04 collapse stage order')
 groups=None;archived=None
 for n,s in rows.items():
  need(set(s)=={'catalog','files'},'snapshot schema');cat=obj(unblob(s['catalog'],2<<20));live=cat['volumes'];removed=cat.get('removed') or []
  need(type(live) is list and type(removed) is list and type(cat.get('automatic')) is bool and cat['automatic'] is True,'actual catalog schema')
  g=cat['groups'];need(type(g) is list and len(g)>=1,'actual group inventory')
  if groups is None:
   groups=g;need(g[:1]==[dict(id=GROUPS[A][0],name=GROUPS[A][1],words=[])],'exact selected A group')
  else:need(g==groups,'unexpected group mutation')
  if n=='a-selected':
   need(len(live)==1 and removed==[],'actual selected/live A state');check_item(live[0],A)
  else:
   need(live==[] and len(removed)==1 and set(removed[0])=={'book','position','batch'} and type(removed[0]['position']) is int and removed[0]['position']==0,'actual archived last A position')
   check_item(removed[0]['book'],A);uuid.UUID(removed[0]['batch'])
  need(type(s['files']) is dict and set(s['files'])=={A+'.txt'},'actual retained A original inventory')
  b=unblob(s['files'][A+'.txt'],1<<20);need(b==ORIGINALS[A] and sha(b)==A,'actual retained A original digest')
  if n=='a-archived':archived=s
  elif n.startswith('ground-'):need(s==archived,'actual catalog/original changed after ground clamp')
 return dict(checkpoints=len(rows),scope='actual-synthetic-local-last-A-archive-collapse',archivedOriginal=A,visual='not-evaluated',filesImport='not-tested')
