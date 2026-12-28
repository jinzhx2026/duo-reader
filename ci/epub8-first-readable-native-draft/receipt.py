"""Distinct EPUB16 boot-policy target encrypted receipt; structural only, no native on import."""
import hashlib,io,json,math,os,re,stat,subprocess as sp,tarfile,tempfile,sys
from pathlib import Path
VERSION='EPUB8-FIRST-READABLE-NATIVE-1';KIND='epub8-first-readable-original-structural'
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
CASE='DuoReaderUITests/EPUBRootTests/testExportEPUBFirstReadable8AndReopen';STEM='01-epub8-return'
BASE='60809a1d722c8ac40fde4351e8fe1af5db111162'
TARGET='ci/epub8-first-readable-native-draft/target.py';TARGET_SHA='2f4271fe38dea05957dc47b57821a3dcee9ab619c032515c2bc630d90c14dc6d'
FOLDER='ci/epub8-first-readable-native-draft'
BOOT_BASE='4684cd2a7122c6645ff08d50972e7b9168a79f4e';BOOT_TREE='c04b3af57a4716087ab9f4cc39eca9bba4aea5cd'
BOOT='ci/epub-targeted-boot-retry-draft/boot_retry.py';BOOT_SHA='58c3da196816bf4e36c15c0d5792a329dc16621e93334cedbba34e2fead45de3'
BOOT_POLICY='EPUB16-SAME-UUID-BOOTSTATUS-1'
BOOT_RUNNER_SHA='41383b5bee414d22756de0e6e478e3b4567ee8e5f3e81dbb543b7d615baa7ea4'
OLD_RECEIPT='ci/epub-targeted-receipt-draft/receipt.py';OLD_RECEIPT_SHA='aec181790c255b451b8f1210ec744516f49dc33d1018b46db4d121b974840658'
PIPE='ci/pdf-deadline-outer-draft/outer.py';PIPE_SHA='680ce0a8af7a6b59242e63ef64f63ba9dd4f687eaf8a08a362678a381cdce5ca'
STATE_PATHS={
 'state-book.epub':'target-state/Library/Application Support/Collection/c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a.epub',
 'state-index.json':'target-state/Library/Application Support/Collection/index.json',
 'state-prefs.plist':'target-state/Library/Preferences/com.jin.duoreader.plist',
 **{'state-'+n:'target-state/tmp/d09-'+n for n in ('selected','handoff','created','dismissed','epub-close-anchor','epub-restored-anchor')}}
STATE={n:(4<<20 if n=='state-prefs.plist' else 2<<20 if n=='state-index.json' else 1<<20 if n=='state-book.epub' else 64) for n in STATE_PATHS}
PASS={'run.log':8<<20,'toolchain.txt':1024,'phone.json':4096,'displays.txt':256<<10,'clips.jsonl':128<<10,'checks.json':2<<20,'summary.json':2<<20,'native-tests.json':2<<20,'pts.txt':4<<20,'target-check.json':64<<10,STEM+'.mp4':1<<30,STEM+'.log':1<<20,**STATE}
FAIL={**PASS,'failure.json':4096}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate JSON');d[k]=v
 return d
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def obj(b):return json.loads(b,object_pairs_hook=unique)
def num(x):need(type(x) in (int,float) and math.isfinite(x),'invalid epoch');return x
def ids(run,commit):
 need(type(run) is str and re.fullmatch(r'[0-9]{1,20}',run) and type(commit) is str and re.fullmatch(r'[0-9a-f]{40}',commit),'receipt identity')
def disk(root,n,limit):
 p=root/n;need(p.resolve()==p and p.is_relative_to(root),'unsafe evidence path')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_mode&0o077==0 and 0<a.st_size<=limit,'unsafe private evidence');raw=f.read(limit+1);b=os.fstat(fd)
 need(len(raw)==a.st_size==b.st_size and stamp(a)==stamp(b)==stamp(p.lstat()),'private evidence changed');return raw
def stamp(s):return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns
def path_for(n):return STATE_PATHS.get(n,n)
def private(p):need(p.resolve()==p and p.is_dir() and p.stat().st_mode&0o077==0,'private directory required')
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,name,pin=None):
 p=repo/name;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and git(repo,'show','HEAD:'+name)==raw and (pin is None or sha(raw)==pin),'exact tracked receipt support '+name);return raw
def target(repo,commit):
 import types
 repo=Path(repo).resolve();ids('0',commit);need(git(repo,'rev-parse','HEAD').decode().strip()==commit,'wrong exact source commit')
 git(repo,'merge-base','--is-ancestor',BASE,commit)
 raw=exact(repo,TARGET,TARGET_SHA);m=types.ModuleType('epub16_target_exact');m.__file__=str(repo/TARGET);exec(compile(raw,m.__file__,'exec'),m.__dict__)
 need((m.CASE,m.STEM)==(CASE,STEM),'exact target identity');m.source(repo);return m
def boot_policy(repo,commit):
 import types
 repo=Path(repo).resolve();ids('0',commit)
 need(git(repo,'rev-parse','HEAD').decode().strip()==commit,'wrong exact boot source commit')
 git(repo,'merge-base','--is-ancestor',BOOT_BASE,commit)
 need(git(repo,'show','-s','--format=%T',BOOT_BASE).decode().strip()==BOOT_TREE,'exact boot source freeze tree')
 raw=exact(repo,BOOT,BOOT_SHA)
 need(raw==git(repo,'show',BOOT_BASE+':'+BOOT),'exact frozen boot policy bytes')
 exact(repo,OLD_RECEIPT,OLD_RECEIPT_SHA)
 m=types.ModuleType('epub16_boot_policy_exact');m.__file__=str(repo/BOOT);exec(compile(raw,m.__file__,'exec'),m.__dict__)
 need(m.POLICY==BOOT_POLICY and m.NEW_RUNNER==BOOT_RUNNER_SHA,'exact boot policy identity')
 m.context(repo)
 need(sha(m.run_source(repo))==BOOT_RUNNER_SHA,"exact derived boot runner")
 return m
def evaluate(repo,out,commit):
 repo,out=map(lambda x:Path(x).resolve(),(repo,out));private(out);need(Path.cwd().resolve()==repo,'wrong source checkout cwd')
 m=target(repo,commit)
 # All members must be private regular stable files; do not load video
 # into memory. Independent raw sample verification remains target.evaluate.
 for n,limit in PASS.items():stream_file(out,path_for(n),limit)
 need(b'Recording started' in disk(out,STEM+'.log',PASS[STEM+'.log']),'actual recorder readiness absent')
 report=m.evaluate(repo,out);need(obj(disk(out,'target-check.json',PASS['target-check.json']))==report,'actual live target check changed')
 row=m.cleanup(repo,out);phone=obj(disk(out,'phone.json',PASS['phone.json']));need(row['udid']==phone['udid'],'exact target cleanup UUID')
 need(set(m.state_paths(m.load(repo,'ci/epub-d09/epub_d09.py')))=={n.removeprefix('target-state/') for n in STATE_PATHS.values()},'exact raw target receipt inventory')
 # The independent receiver replays the actual same-UUID, preceding-UI
 # readiness marker from the raw run log. No V1 success relabel or fallback.
 boot=boot_policy(repo,commit).verify_boot(disk(out,'run.log',PASS['run.log']),phone['udid'])
 return dict(report,version=VERSION,kind=KIND,commit=commit,udid=phone['udid'],boot=boot)
def add(t,n,raw):
 e=tarfile.TarInfo(n);e.mode=0o600;e.size=len(raw);t.addfile(e,io.BytesIO(raw));return dict(bytes=len(raw),sha256=sha(raw))
def stream_file(root,path,limit,t=None,name=None):
 p=root/path;need(p.resolve()==p and p.is_relative_to(root),'unsafe evidence path')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  a=os.fstat(fd);need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_mode&0o077==0 and 0<a.st_size<=limit,'unsafe private evidence')
  class Reader:
   def __init__(self):self.hash=hashlib.sha256();self.size=0
   def read(self,n):
    b=f.read(n);self.hash.update(b);self.size+=len(b);return b
  r=Reader()
  if t is None:
   while r.read(1<<20):pass
  else:
   e=tarfile.TarInfo(name);e.mode=0o600;e.size=a.st_size;t.addfile(e,r)
  z=os.fstat(fd);need(r.size==a.st_size and stamp(a)==stamp(z)==stamp(p.lstat()),'evidence changed during stream')
  return dict(bytes=r.size,sha256=r.hash.hexdigest())
def failure_detail(raw,reason):
 v=obj(raw);need(canonical(v)==raw and type(v) is dict and set(v)=={'version','phase','exception'} and v['version']==VERSION and v['phase']==reason and type(v['exception']) is str and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.<>]{0,255}',v['exception']),'invalid failure detail')
 return v
def report_ok(report,commit):
 need(type(report) is dict and set(report)=={'scope','visualReview','targetStart','targetEnd','captureSpan','original','samples','decoder','case','maxGap','version','kind','commit','udid','boot','container'} and (report['version'],report['kind'],report['case'],report['commit'],report['scope'],report['visualReview'])==(VERSION,KIND,CASE,commit,'same-session-first-readable-epub8-only','pending'),'wrong target report')
 b=report['boot'];need(type(b) is dict and set(b)=={'scope','uid','retryUsed','readyEpoch'} and b['scope']==BOOT_POLICY and b['uid']==report['udid'] and type(b['retryUsed']) is bool and 0<num(b['readyEpoch'])<=num(report['targetStart']),'exact boot policy report')
 need(type(report['container']) is dict and report['container'].get('udid')==report['udid'] and report['container'].get('bundle')=='com.jin.duoreader','exact container report')
 need(type(b['uid']) is str and re.fullmatch(r'[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}',b['uid']),'exact boot report UUID')
 need(0<num(report['targetStart'])<num(report['targetEnd']) and 0<num(report['captureSpan'])<=335 and 0<num(report['maxGap'])<=report['captureSpan'],'target report timing')
def pack(out,stream,run,commit,*,report=None,reason=None):
 ids(run,commit);out=Path(out).resolve();private(out);files={};positive=report is not None
 if positive:
  report_ok(report,commit);need(reason is None and not os.path.lexists(out/'failure.json'),'failure evidence excludes positive')
 else:need(reason in ('lifecycle-incomplete','structural-gate-failed'),'failure reason')
 allow=PASS if positive else FAIL
 with tarfile.open(fileobj=stream,mode='w|') as t:
  for n,limit in allow.items():
   path=path_for(n)
   if not os.path.lexists(out/path):
    need(not positive,'required file absent');continue
   if n=='failure.json':
    try:b=disk(out,path,limit);failure_detail(b,reason)
    except (OSError,ValueError,TypeError,KeyError):continue
    files[n]=add(t,n,b);continue
   # Failure-only unsafe optional files are omitted before tar writes. Never
   # continue after a partial member write (seal deletes entire ciphertext).
   if not positive:
    try:stream_file(out,path,limit)
    except (OSError,ValueError):continue
   files[n]=stream_file(out,path,limit,t,n)
  need(files and sum(v['bytes'] for n,v in files.items() if n in STATE)<=8<<20,'empty/excessive state evidence')
  if positive:files['structural.json']=add(t,'structural.json',canonical(report))
  manifest=dict(version=VERSION,kind=KIND,case=CASE,run=run,commit=commit,result='native-pass' if positive else 'fail',visualReview='pending' if positive else 'not-evaluated',reason=reason,files=files,missing=sorted(set(allow)-set(files)))
  add(t,'manifest.json',canonical(manifest))
 return manifest
def check(stream,run,commit,*,output=None):
 ids(run,commit);start=stream.tell();files={};seen=set();manifest=report=detail=None;state_total=0
 if output is not None:private(output);(output/'target-state').mkdir(mode=0o700)
 with tarfile.open(fileobj=stream,mode='r:') as t:
  for entry in t:
   n=entry.name;need(n not in seen and n in set(FAIL)|{'manifest.json','structural.json'} and entry.type==tarfile.REGTYPE and entry.mode==0o600 and entry.uid==entry.gid==entry.mtime==0 and not entry.uname and not entry.gname and not entry.linkname and not entry.pax_headers,'unsafe tar member');seen.add(n)
   limit=FAIL.get(n,64<<10);need(0<entry.size<=limit,'tar member bound')
   if n in STATE:state_total+=entry.size;need(state_total<=8<<20,'total state archive bound')
   f=t.extractfile(entry);need(f is not None,'missing tar member')
   if n=='failure.json':
    detail=f.read(limit+1);need(len(detail)==entry.size,'truncated failure detail');files[n]=dict(bytes=len(detail),sha256=sha(detail));continue
   if n in ('manifest.json','structural.json'):
    b=f.read(limit+1);need(len(b)==entry.size,'truncated report');x=obj(b);need(canonical(x)==b,'noncanonical report')
    if n=='manifest.json':manifest=x;continue
    report=x;files[n]=dict(bytes=len(b),sha256=sha(b));continue
   dest=None
   if output is not None:
    path=output/path_for(n);need(path.resolve()==path and path.is_relative_to(output),'unsafe replay destination')
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    need(path.parent.resolve()==path.parent,'unsafe state replay directory')
    dest=os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),'wb')
   try:
    d=hashlib.sha256();count=0
    for b in iter(lambda:f.read(1<<20),b''):
     count+=len(b);need(count<=limit,'replay member bound');d.update(b)
     if dest:dest.write(b)
    need(count==entry.size,'truncated evidence');files[n]=dict(bytes=count,sha256=d.hexdigest())
   finally:
    if dest:dest.close()
  end=t.offset
 # Exact producer pads its canonical archive to a 10240-byte record with
 # at least two zero blocks. Reject appended or hidden trailing plaintext.
 need(end>=start,'invalid tar position');pad=1024+(-(end-start+1024))%10240
 stream.seek(end);need(stream.read(pad)==b'\0'*pad and stream.read(1)==b'','unexpected archive trailer')
 need(type(manifest) is dict and set(manifest)=={'version','kind','case','run','commit','result','visualReview','reason','files','missing'} and (manifest['version'],manifest['kind'],manifest['case'],manifest['run'],manifest['commit'])==(VERSION,KIND,CASE,run,commit) and manifest['files']==files and files,'manifest identity')
 if manifest['result']=='native-pass':
  need(set(files)==set(PASS)|{'structural.json'} and manifest['missing']==[] and manifest['reason'] is None and manifest['visualReview']=='pending','incomplete native-pass')
  report_ok(report,commit)
 else:
  need(manifest['result']=='fail' and report is None and set(files)<=set(FAIL) and manifest['missing']==sorted(set(FAIL)-set(files)) and manifest['reason'] in ('lifecycle-incomplete','structural-gate-failed') and manifest['visualReview']=='not-evaluated','invalid fail receipt')
 if detail is not None:failure_detail(detail,manifest['reason'])
 return manifest,report
def replay(repo,stream,run,commit):
 # Caller provides authenticated private AGE-decrypted seekable stream.
 start=stream.tell();manifest,report=check(stream,run,commit)
 target(repo,commit);boot_policy(repo,commit)
 if manifest['result']=='fail':return dict(result='fail',visualReview='not-evaluated',semanticReplay='not-claimed')
 stream.seek(start)
 with tempfile.TemporaryDirectory(prefix='epub16-private-replay-') as d:
  out=Path(d).resolve();need(check(stream,run,commit,output=out)==(manifest,report),'receipt changed between reads')
  need(evaluate(repo,out,commit)==report,'actual semantic replay mismatch')
 return dict(result='native-pass',visualReview='pending',semanticReplay='verified',scope='same-session-first-readable-epub8-only',bootPolicy=BOOT_POLICY,bootRetryUsed=report['boot']['retryUsed'])
def failure(out,phase,exc):
 # Actual exception type only; no unbounded message, traceback, leaked paths.
 raw=canonical(dict(version=VERSION,phase=phase,exception=type(exc).__module__+'.'+type(exc).__qualname__))
 need(len(raw)<=4096,'failure type bound')
 fd=os.open(out/'failure.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
class Cancel:
 def __init__(self):self.requested=False
 def request(self,*_):self.requested=True
 def check(self):need(not self.requested,'known cancellation')
def save_exclusive(path,raw):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
def seal(repo,out,cipher,run,commit,*,age,native_failed=False):
 import signal,time,types
 ids(run,commit);repo,out,cipher=map(lambda x:Path(x).resolve(),(repo,out,cipher));private(out);private(cipher.parent)
 need(not cipher.is_relative_to(repo) and not cipher.is_relative_to(out) and not os.path.lexists(cipher),'fresh separate ciphertext')
 target(repo,commit);boot_policy(repo,commit);exact(repo,FOLDER+'/receipt.py');exact(repo,FOLDER+'/pack_worker.py')
 pipe=types.ModuleType('epub16_owned_pipe');pipe.__file__=str(repo/PIPE);exec(compile(exact(repo,PIPE,PIPE_SHA),pipe.__file__,'exec'),pipe.__dict__)
 report=None;reason='lifecycle-incomplete' if native_failed else None
 if not native_failed:
  try:
   need(not os.path.lexists(out/'failure.json'),'actual failure recorded');report=evaluate(repo,out,commit)
  except Exception as exc:
   reason='structural-gate-failed'
   try:failure(out,reason,exc)
   except (OSError,ValueError):pass
 pending=cipher.parent/'private.pending.age';need(not os.path.lexists(pending),'fresh pending ciphertext')
 cancel=Cancel();previous={sig:signal.signal(sig,cancel.request) for sig in (signal.SIGTERM,signal.SIGINT)};published=False
 try:
  with tempfile.TemporaryDirectory(prefix='epub16-private-pack-',dir=cipher.parent) as d:
   tmp=Path(d).resolve();ctx=tmp/'context.json';result=tmp/'manifest.json';private(tmp)
   save_exclusive(ctx,canonical(dict(report=report,reason=reason)))
   start=time.monotonic();end=start+420;stop=end+30
   left=[sys.executable,'-I','-B',str(repo/FOLDER/'pack_worker.py'),'--repo',str(repo),'--out',str(out),'--context',str(ctx),'--result',str(result),'--run',run,'--commit',commit]
   pipe.pipe_owned(left,[str(age),'--encrypt','--recipient',RECIPIENT,'-o',str(pending)],end,stop,cancel,cwd=repo)
   m=obj(disk(tmp,'manifest.json',64<<10));need(m['version']==VERSION and m['kind']==KIND and m['case']==CASE and m['run']==run and m['commit']==commit and m['result']==('native-pass' if report is not None else 'fail'),'exact worker manifest')
   # No second native decode. Re-evaluate unchanged source/state/sample metadata
   # after streaming, and rehash each exact original member.
   if report is not None:need(not os.path.lexists(out/'failure.json') and evaluate(repo,out,commit)==report,'positive replay changed')
   for n,v in m['files'].items():
    if n!='structural.json':need(stream_file(out,path_for(n),FAIL[n])==v,'packed evidence changed')
   desc=pipe.digest_cipher(pending,cancel,deadline=end);need(desc['bytes']<=(1<<30)+(64<<20),'target ciphertext bound')
   cancel.check();need(time.monotonic()<=end and not os.path.lexists(cipher),'late/unsafe target publication')
   if report is not None:need(not os.path.lexists(out/'failure.json'),'actual failure appeared before publication')
   os.rename(pending,cipher);published=True;cancel.check();need(time.monotonic()<=end,'late target publication')
   return m['result']
 except BaseException:
  pending.unlink(missing_ok=True)
  if published:cipher.unlink(missing_ok=True)
  raise
 finally:
  for sig,old in previous.items():signal.signal(sig,old)
