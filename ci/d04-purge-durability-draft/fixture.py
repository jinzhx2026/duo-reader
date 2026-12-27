"""D04 disposable actual-path seed and private raw snapshot replay; no native CLI."""
import hashlib,json,os,platform,plistlib,re,stat
from pathlib import Path
BUNDLE='com.jin.duoreader'
A_TEXT=b'D04 synthetic selected A.\nOnly disposable test bytes.\n'
B_TEXT=b'D04 synthetic survivor B.\nKeep these bytes unchanged.\n'
SENTINEL=b'D04 anomalous directory sentinel. Never recursive-delete.\n'
def sha(raw):return hashlib.sha256(raw).hexdigest()
A,B=sha(A_TEXT),sha(B_TEXT)
KINDS=('success','rollback');PHASES=('launched','action','stopped','relaunched')
ROOT=('Library','Application Support','Collection');PREFS=('Library','Preferences',BUNDLE+'.plist');CACHE=('Library','Caches')
LIMIT=1<<20
def need(ok,msg):
 if not ok:raise ValueError(msg)
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def pairs(xs):
 out={}
 for k,v in xs:need(k not in out,'duplicate JSON key');out[k]=v
 return out
def parse(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _ : (_ for _ in ()).throw(ValueError('nonfinite JSON')))
def book(k,h):return dict(id=h,title='D04 '+k,author='Synthetic D04',file=h+'.txt',hints='D04 '+k,group='inbox',manual=True)
def manifest(removed=True):
 return dict(groups=[dict(id='inbox',name='待整理',words=[])],volumes=[book('B',B)],automatic=True,removed=[dict(book=book('A',A),position=0,batch='00000000-0000-4000-8000-000000000004')] if removed else [])
def cache_name(h):return 'duo-board-v1-'+h+'.jpg'
def cache_bytes(h):return b'D04 synthetic TXT cover-cache leaf '+h.encode()+b'\n'
def preferences(removed=True):
 d={}
 for h,n in ((A,1),(B,0)):
  if h==A and not removed:continue
  key='owned.'+h
  d[key]=canonical(dict(page=n,bookmarks=[n],paragraphCount=2))
  d[key+'.paragraph']=n
  d[key+'.pdf-v1']=canonical(dict(page=n,reflow=False,points=20))
 keys=['owned.'+h for h in ((A,B) if removed else (B,))]
 d['library.personalShelf.v1']=canonical(dict(favorites=keys,recent=keys))
 return d
def prefs_bytes(removed=True):
 return plistlib.dumps(preferences(removed),fmt=plistlib.FMT_BINARY,sort_keys=True)
def paths(kind,phase):
 need(kind in KINDS and phase in PHASES,'exact case/phase')
 present=kind=='rollback' or phase=='launched'
 names={'manifest':ROOT+('index.json',),'original-B':ROOT+(B+'.txt',),'cache-B':CACHE+(cache_name(B),),'prefs':PREFS}
 if present:
  names['cache-A']=CACHE+(cache_name(A),)
  if kind=='success':names['original-A']=ROOT+(A+'.txt',)
  else:names['sentinel-A']=ROOT+(A+'.txt','sentinel')
 return names
def expected(kind,phase):
 need(kind in KINDS and phase in PHASES,'exact case/phase')
 present=kind=='rollback' or phase=='launched'
 raw={'manifest':canonical(manifest(present)),'original-B':B_TEXT,'cache-B':cache_bytes(B),'prefs':prefs_bytes(present)}
 if present:
  raw['cache-A']=cache_bytes(A)
  raw['original-A' if kind=='success' else 'sentinel-A']=A_TEXT if kind=='success' else SENTINEL
 return raw
def verify(kind,phase,raw):
 want=expected(kind,phase);need(type(raw) is dict and set(raw)==set(want),'exact raw snapshot members')
 need(all(type(v) is bytes and 0<len(v)<=LIMIT for v in raw.values()),'bounded raw snapshot')
 for name,b in want.items():
  if name not in ('manifest','prefs'):need(raw[name]==b,'synthetic original/cache byte mismatch')
 if phase=='launched':need(raw['manifest']==want['manifest'],'initial seed raw manifest rewritten')
 else:need(canonical(parse(raw['manifest']))==want['manifest'],'actual persisted manifest mismatch')
 wantp=plistlib.loads(want['prefs']);gotp=plistlib.loads(raw['prefs'])
 need(type(gotp) is dict,'actual app domain dictionary')
 scoped={k for k in gotp if k.startswith('owned.'+A) or k.startswith('owned.'+B)}
 need(scoped=={k for k in wantp if k.startswith('owned.')},'exact selected/survivor reading keys')
 for k,v in wantp.items():
  if k=='library.personalShelf.v1':
   d=parse(gotp[k]);w=parse(v)
   need(set(d)=={'favorites','recent'} and type(d['favorites']) is list and sorted(d['favorites'])==sorted(w['favorites']) and d['recent']==w['recent'],'exact persisted favorites/recent')
  else:need(type(gotp[k]) is type(v) and gotp[k]==v,'exact persisted reading bytes/value')
 return {n:sha(v) for n,v in raw.items()}
def verify_sequence(rows):
 need(type(rows) is dict and tuple(rows)==KINDS,'two complete ordered fixture cases')
 result={}
 for kind,stages in rows.items():
  need(type(stages) is dict and tuple(stages)==PHASES,'exact complete ordered stage sequence')
  result[kind]={phase:verify(kind,phase,raw) for phase,raw in stages.items()}
  need(stages['action']['manifest']==stages['stopped']['manifest']==stages['relaunched']['manifest'],'post-action raw manifest changed across stop/relaunch')
 return dict(version='D04-PURGE-DURABILITY-RAW-1',rawHashes=result,scope='synthetic-normal-stop-relaunch',crashConsistency='not-evaluated',nativeLifecycle='requires-independent-proof')
def root_fd(container):
 container=Path(container)
 need(container.is_absolute() and container.resolve()==container and container.is_dir(),'exact owned root')
 return os.open(container,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
FLAGS=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
def walk(base,components,create=False):
 fd=os.dup(base)
 try:
  for name in components:
   need(Path(name).name==name and name not in ('.','..'),'safe fixed component')
   if create:
    try:os.mkdir(name,mode=0o700,dir_fd=fd)
    except FileExistsError:pass
   nxt=os.open(name,FLAGS,dir_fd=fd);os.close(fd);fd=nxt
  return fd
 except BaseException:os.close(fd);raise
def exists(base,parts):
 try:fd=walk(base,parts[:-1])
 except FileNotFoundError:return False
 try:
  try:os.stat(parts[-1],dir_fd=fd,follow_symlinks=False);return True
  except FileNotFoundError:return False
 finally:os.close(fd)
def write_new(base,parts,raw):
 parent=walk(base,parts[:-1],True)
 try:
  fd=os.open(parts[-1],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=parent)
  with os.fdopen(fd,'wb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
 finally:os.close(parent)
def read_at(base,parts):
 parent=walk(base,parts[:-1])
 try:fd=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent)
 finally:os.close(parent)
 with os.fdopen(fd,'rb') as stream:
  a=os.fstat(stream.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=LIMIT,'bounded ordinary snapshot')
  raw=stream.read(LIMIT+1);b=os.fstat(stream.fileno())
  need(len(raw)==a.st_size==b.st_size and (a.st_dev,a.st_ino,a.st_mtime_ns,a.st_ctime_ns)==(b.st_dev,b.st_ino,b.st_mtime_ns,b.st_ctime_ns),'stable bounded raw snapshot')
 return raw
def capture(container,kind,phase):
 """Read-only; caller must independently prove current actual app container."""
 wanted=paths(kind,phase);base=root_fd(container)
 try:
  root=walk(base,ROOT)
  try:
   members={n for n in os.listdir(root) if n=='index.json' or Path(n).suffix in ('.txt','.epub','.pdf','.docx')}
   wanted_names={'index.json',B+'.txt'}
   if kind=='rollback' or phase=='launched':wanted_names.add(A+'.txt')
   need(members==wanted_names,'exact original/catalog inventory')
  finally:os.close(root)
  if kind=='success' and phase!='launched':
   need(not exists(base,ROOT+(A+'.txt',)) and not exists(base,CACHE+(cache_name(A),)),'selected original/cache entry not absent')
  if kind=='rollback':
   directory=walk(base,ROOT+(A+'.txt',))
   try:need(os.listdir(directory)==['sentinel'],'exact anomalous directory child inventory')
   finally:os.close(directory)
  raw={n:read_at(base,p) for n,p in wanted.items()}
  verify(kind,phase,raw);return raw
 finally:os.close(base)
def seed_owned_path(container,kind):
 """Internal exclusive seed helper; no native operation. Never overwrite."""
 wanted=paths(kind,'launched');raw=expected(kind,'launched');base=root_fd(container)
 try:
  need(not any(exists(base,p) for p in (ROOT,PREFS,CACHE+(cache_name(A),),CACHE+(cache_name(B),))),'existing state: refuse seed')
  fd=walk(base,ROOT[:-1],True)
  try:os.mkdir(ROOT[-1],mode=0o700,dir_fd=fd)
  finally:os.close(fd)
  if kind=='rollback':
   fd=walk(base,ROOT)
   try:os.mkdir(A+'.txt',mode=0o700,dir_fd=fd)
   finally:os.close(fd)
  for n,p in wanted.items():write_new(base,p,raw[n])
 finally:os.close(base)
 return capture(container,kind,'launched')
def seed_fresh(native,lease,kind):
 """Only future verified, fresh unlaunched, exclusively owned device lease."""
 need(platform.system()=='Darwin' and platform.machine()=='arm64','future actual Apple host only')
 need(lease.issued is True and native.udid==lease.udid and native.name==lease.name and re.fullmatch(r'DuoD04Durable-[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}',lease.name),'exact dedicated fresh lease')
 need(re.fullmatch(r'[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}',lease.udid),'canonical device UUID')
 device=Path(native.device());need(device.parts[-2:]==(lease.udid,'data') and device.resolve()==device,'owned device data')
 native.app(BUNDLE,'app')
 container=Path(native.app(BUNDLE,'data'));need(container.parent==device/'Containers/Data/Application' and container.resolve()==container,'actual installed app data identity')
 base=root_fd(container)
 try:meta=plistlib.loads(read_at(base,('.com.apple.mobile_container_manager.metadata.plist',)))
 finally:os.close(base)
 need(meta.get('MCMMetadataIdentifier')==BUNDLE,'actual app container metadata')
 snapshot=seed_owned_path(container,kind)
 need(Path(native.app(BUNDLE,'data'))==container and Path(native.device())==device,'actual app/device data identity drift')
 return snapshot
