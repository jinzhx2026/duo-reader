"""Read-only private acquisition primitives and replay. Never authenticates native evidence."""
import hashlib,json,math,os,plistlib,re,stat,time,types,uuid
from pathlib import Path
FIXTURE='f0ddad0c0292767329da59d3e3939d3c7475906465e5ec69a6e75c0aed72568e'
VERIFY='0ca141568d722c5e24ecc79d0b5326d55978bc2d848d1f639471158421eb2c40'
STAGES=('baseline-start','import-returned','baseline-ready','baseline-closed','baseline-stop','baseline-terminated','probe-start','probe-ready','probe-closed','probe-stop')
PS=['/bin/ps','-ww','-axo','pid=,comm=']
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def ident(x):need(type(x) is str and str(uuid.UUID(x))==x,'canonical nonce');return x
def unique(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate JSON');d[k]=v
 return d
def obj(raw):return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def num(x):return type(x) in (int,float) and math.isfinite(x) and 0<x<1e12
def safe(path,root,cap):
 path,root=Path(path),Path(root)
 need(root.is_absolute() and root.resolve()==root and path.is_relative_to(root) and path.resolve()==path,'confined nonlink actual path')
 with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW),'rb') as f:
  def signature(s):return s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns
  before=os.fstat(f.fileno());need(stat.S_ISREG(before.st_mode) and 0<before.st_size<=cap,'bounded actual regular file')
  raw=f.read(cap+1);need(len(raw)==before.st_size<=cap and signature(before)==signature(os.fstat(f.fileno()))==signature(path.stat(follow_symlinks=False)),'stable actual bytes')
 return raw,before.st_mtime_ns/1e9
def process_rows(raw,device,exe):
 device,exe=Path(device),Path(exe)
 need(device.is_absolute() and device.name=='data' and exe.parent.parent.parent==device/'Containers/Bundle/Application' and exe.parts[-2:]==('DuoReader.app','DuoReader'),'owned executable identity')
 uuid.UUID(exe.parent.parent.name);rows=[];seen=set()
 need(type(raw) is bytes and 0<len(raw)<=1<<20,'bounded actual process inventory')
 for line in raw.decode('utf8','strict').splitlines():
  m=re.fullmatch(r'\s*(\d+)[ \t]+([^\n]+)',line);need(m is not None,'unparseable process inventory')
  pid=int(m[1]);p=m[2];need(pid>0 and pid not in seen,'duplicate process');seen.add(pid)
  if p.startswith(str(device)+'/') and p.endswith('/DuoReader.app/DuoReader'):
   need(p==str(exe),'unexpected owned executable');rows.append(pid)
 need(len(rows)<=1,'ambiguous owned process');return rows
def process_observation(bounded_run):
 start=time.time();r=bounded_run(PS,timeout=5,check=False,capture_output=True,text=False)
 need(r.returncode==0 and not r.stderr and type(r.stdout) is bytes and 0<len(r.stdout)<=1<<20,'actual process command')
 return dict(command=PS,rc=0,start=start,end=time.time(),stdout=r.stdout)
def replay_process(r,device,exe):
 need(set(r)=={'command','rc','start','end','stdout'} and r['command']==PS and type(r['rc']) is int and r['rc']==0 and num(r['start']) and num(r['end']) and 0<=r['end']-r['start']<=8,'actual bounded process observation')
 return process_rows(r['stdout'],device,exe)
def state(app,stage,nonce):
 app=Path(app);ident(nonce);need(stage in STAGES,'exact stage')
 collection=app/'Library/Application Support/Collection';prefs=app/'Library/Preferences/com.jin.duoreader.plist'
 packet=app/'tmp'/('e06-r1-'+nonce+'.json')
 result={'packet':None,'catalog':None,'original':None,'prefs':None}
 if stage in ('import-returned','baseline-closed','probe-closed'):
  result.update(catalog=safe(collection/'index.json',app,1<<20)[0],original=safe(collection/(FIXTURE+'.epub'),app,8<<20)[0])
  if prefs.exists():result['prefs']=safe(prefs,app,2<<20)[0]
 if stage in ('probe-closed','probe-stop'):
  first=safe(packet,app,2<<20);second=safe(packet,app,2<<20);need(first==second,'stable raw packet capture')
  result['packet']=first
 else:need(not packet.exists() and not packet.is_symlink(),'unexpected packet before ordinary probe disappearance')
 return result
def check_state(s,stage):
 need(set(s)=={'packet','catalog','original','prefs'},'exact state shape')
 if stage not in ('import-returned','baseline-closed','probe-closed'):
  need(all(s[k] is None for k in ('catalog','original','prefs')),'unexpected state scope');return
 cat=obj(s['catalog']);vol=cat['volumes'];need(len(vol)==1 and cat.get('removed') in (None,[]) and all(vol[0].get(k)==v for k,v in dict(id=FIXTURE,title='valid',file=FIXTURE+'.epub',author='作者未标注',source=None).items()),'exact fresh actual import')
 need(sha(s['original'])==FIXTURE,'actual unchanged original')
 p=plistlib.loads(s['prefs']) if s['prefs'] else {};key='owned.'+FIXTURE
 if stage=='import-returned':
  need(not any(k.startswith('owned.') for k in p),'no preseeded reading position');return
 need(type(p.get(key+'.paragraph')) is int and p[key+'.paragraph']==0,'actual persisted original paragraph zero')
 r=obj(p[key]);need(r.get('paragraphCount')==7 and r.get('page')==0 and r.get('annotations') in (None,{}) and r.get('bookmarks')==[] and r.get('savedPassages') in (None,[]),'actual unchanged original position and no user note/bookmark')
def verify_module(raw):
 need(sha(raw)==VERIFY,'exact existing packet checker');m=types.ModuleType('r1_checked');exec(compile(raw,'verify_observation.py','exec'),m.__dict__);return m
def replay(rows,nonce,device,exe,verify_raw):
 ident(nonce);need([r['stage'] for r in rows]==list(STAGES),'ordered exact native stages')
 baseline=probe=None;last=0;start=None;packet=None;closed={}
 for row in rows:
  need(set(row)=={'stage','request','requestMtime','before','state','after','ackEpoch','ack'},'exact stage observation')
  name=row['stage'];req=obj(row['request']);need(set(req)=={'stage','nonce','epoch'} and (req['stage'],req['nonce'])==(name,nonce) and num(req['epoch']) and num(row['requestMtime']) and abs(req['epoch']-row['requestMtime'])<=3,'actual request identity/time')
  a,b=row['before'],row['after'];p=replay_process(a,device,exe);q=replay_process(b,device,exe)
  need(p==q and num(row['ackEpoch']) and last<=req['epoch']<=a['start']<=a['end']<=b['start']<=b['end']<=row['ackEpoch']<=req['epoch']+55 and row['ack']==nonce.encode(),'actual stage/ACK clocks and stable PID')
  last=row['ackEpoch'];s=row['state'];check_state(s,name)
  if name in ('baseline-start','baseline-terminated','probe-start'):need(not p,'actual owned process absent')
  elif name in ('import-returned','baseline-ready','baseline-closed','baseline-stop'):
   need(len(p)==1 and (baseline is None or baseline==p[0]),'same baseline process');baseline=p[0]
  else:
   need(len(p)==1 and p[0]!=baseline and (probe is None or probe==p[0]),'distinct same-app probe process');probe=p[0]
  if name=='probe-start':start=last
  if name in ('probe-closed','probe-stop'):
   raw,mtime=s['packet'];need(num(mtime) and start<=mtime<=b['start'],'actual packet after probe launch and before ACK')
   if packet is not None:need(packet==s['packet'],'unchanged raw packet through stop')
   packet=s['packet']
   if name=='probe-closed':
    v=verify_module(verify_raw).replay(raw,nonce,probe)
    events=obj(raw)['events'];need(all(start<=e['epoch']<=mtime for e in events),'actual event clock bounds')
    need(v['classification']=='layout-observations-only' and 3 in v['taggedParagraphs'] and v['sawInteractingAndIdle'],'usable tagged long-row layout and actual interacting/idle')
  else:need(s['packet'] is None,'no earlier nonce packet')
  if name in ('baseline-closed','probe-closed'):closed[name]=s
 need(closed['baseline-closed']['catalog']==closed['probe-closed']['catalog'] and closed['baseline-closed']['original']==closed['probe-closed']['original'],'same unchanged catalog/original')
 return dict(classification='layout-only-capture-shape',baselinePID=baseline,probePID=probe,packetSHA256=sha(packet[0]),observation=v,sourceRangeProof=False,readingProof=False,chapterEndProof=False,offerProof=False,authenticated=False,visualParityProven=False)
