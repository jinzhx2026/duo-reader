"""Distinct bounded E06 R1 passive native dual-original encrypted receipt; structural only, no native on import."""
import hashlib,io,json,math,os,re,stat,subprocess as sp,tarfile,tempfile,sys
from pathlib import Path
VERSION='E06-R1-NATIVE-1';KIND='r1-passive-layout-dual-original-structural'
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
CASE='DuoReaderUITests/E06R1NativeLayoutTests/testFilesPassiveLayoutComparison';STAGES=('baseline-start','import-returned','baseline-ready','baseline-closed','baseline-stop','baseline-terminated','probe-start','probe-ready','probe-closed','probe-stop');STEMS={'baseline':'01-r1-baseline','probe':'02-r1-probe'}
BASE='ab00883d00e7243f462c217cf75213ce849bdef0';TREE='ff6b811dfe4ca258efd4dd36ddd299410f84120f'
SENDER='ci/e06-r1-native-sender-draft';FOLDER='ci/e06-r1-native-receipt-draft'
SENDER_PINS={'README.md':'fdf8d6600036783023bf018fc92bcacbbe89b5d470d499723f91eaa24ccab7ba','sender.py':'119c5602f702ecdb25a65c08c23de843ced442483c37090a719ac1598a61775f','test_sender.py':'49b1a0a72ea57cf11606bbae91112f0ee98c0d70e1ff67d03f3fe9695c4651d4'}
PIPE='ci/pdf-deadline-outer-draft/outer.py';PIPE_SHA='680ce0a8af7a6b59242e63ef64f63ba9dd4f687eaf8a08a362678a381cdce5ca'
# Prioritize bounded lifecycle/checkpoint/command evidence before original media.
PASS={'setup.json':8<<20,'lifecycle.json':64<<10,'cleanup.json':64<<10,'commands.json':32<<20,'phone.json':4096,'build.json':16<<20,'session.json':4096,'xctest.log':32<<20,'native-summary.json':2<<20,'native-tests.json':2<<20,'decoder-build.json':4096,'replay.json':64<<10,
 **{n+'.json':8<<20 for n in STAGES},
 **{mode+'/'+n:limit for mode,stem in STEMS.items() for n,limit in (('record.log',1<<20),('recording.json',4096),('decoder-execution.json',4096),('decoder.json',4096),('pts.txt',64<<20),(stem+'.mp4',480<<20))}}
# Failure capture remains a subset. No whole simulator, build, xcresult tree.
FAIL={'failure.json':4096,**PASS}
STATE={n+'.json':PASS[n+'.json'] for n in STAGES}
MAX_TOTAL=500<<20;MAX_CIPHER=512<<20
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
def path_for(n):return n
def private(p):need(p.resolve()==p and p.is_dir() and p.stat().st_mode&0o077==0,'private directory required')
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,name,pin=None):
 p=repo/name;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and git(repo,'show','HEAD:'+name)==raw and (pin is None or sha(raw)==pin),'exact tracked receipt support '+name);return raw
def sender(repo,commit):
 import types
 repo=Path(repo).resolve();ids('0',commit);need(git(repo,'rev-parse','HEAD').decode().strip()==commit,'wrong exact source commit')
 git(repo,'merge-base','--is-ancestor',BASE,commit)
 need(git(repo,'rev-parse',BASE+'^{tree}').decode().strip()==TREE,'official sender freeze tree')
 need(git(repo,'ls-tree','-r',commit,'--',SENDER)==git(repo,'ls-tree','-r',BASE,'--',SENDER),'immutable sender package')
 for n,d in SENDER_PINS.items():need(exact(repo,SENDER+'/'+n,d)==git(repo,'show',BASE+':'+SENDER+'/'+n),'frozen sender source')
 p=SENDER+'/sender.py';m=types.ModuleType('e06_r1_native_sender');m.__file__=str(repo/p);exec(compile(exact(repo,p,SENDER_PINS['sender.py']),m.__file__,'exec'),m.__dict__)
 need((m.CASE,m.STEMS)==(CASE,STEMS),'exact sender identity');m.modules(repo,commit);return m
def evaluate(repo,out,commit):
 repo,out=map(lambda x:Path(x).resolve(),(repo,out));private(out)
 need(sum(stream_file(out,n,limit)['bytes'] for n,limit in PASS.items())<=MAX_TOTAL,'exact positive aggregate bound')
 report=sender(repo,commit).evaluate(repo,commit,out)
 return dict(report,version=VERSION,kind=KIND,visualReview='pending')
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
 keys={'capture','originals','visual','commit','case','device','strictCleanup','actualLayoutObservation','actualNativeTest','visualParityProven','sourceRangeProof','readingProof','chapterEndProof','offerProof','formalIntegration','version','kind','visualReview'}
 need(type(report) is dict and set(report)==keys and (report['version'],report['kind'],report['case'],report['commit'],report['visual'],report['visualReview'])==(VERSION,KIND,CASE,commit,'not-evaluated','pending'),'wrong exact R1 structural report')
 for k in ('strictCleanup','actualLayoutObservation','actualNativeTest'):need(report[k] is True,'actual structural predicate absent')
 for k in ('visualParityProven','sourceRangeProof','readingProof','chapterEndProof','offerProof','formalIntegration'):need(report[k] is False,'unsupported scope escalation')
 need(type(report['device']) is str and re.fullmatch(r'[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}',report['device']),'actual exact UUID')
 cap=report['capture'];need(type(cap) is dict and set(cap)=={'classification','baselinePID','probePID','packetSHA256','observation','sourceRangeProof','readingProof','chapterEndProof','offerProof','authenticated','visualParityProven'} and cap['classification']=='layout-only-capture-shape' and all(cap[k] is False for k in ('sourceRangeProof','readingProof','chapterEndProof','offerProof','authenticated','visualParityProven')) and all(type(cap[k]) is int and cap[k]>0 for k in ('baselinePID','probePID')) and cap['baselinePID']!=cap['probePID'] and re.fullmatch('[0-9a-f]{64}',cap['packetSHA256']),'exact capture scope')
 o=cap['observation'];need(type(o) is dict and set(o)=={'classification','layoutSamples','usableLayoutSamples','diagnosticIssueCount','taggedParagraphs','scrollEvents','sawInteractingAndIdle','sourceRangeProof','readingProof','chapterEndProof','authenticated'} and o['classification']=='layout-observations-only' and o['sawInteractingAndIdle'] is True and all(o[k] is False for k in ('sourceRangeProof','readingProof','chapterEndProof','authenticated')),'exact raw layout observation classification')
 need(all(type(o[k]) is int and o[k]>=0 for k in ('layoutSamples','usableLayoutSamples','diagnosticIssueCount','scrollEvents')) and 0<o['usableLayoutSamples']<=o['layoutSamples']<=96 and 2<=o['scrollEvents']<=96 and o['layoutSamples']+o['scrollEvents']<=96 and o['diagnosticIssueCount']<=96*64,'bounded layout observation census')
 tags=o['taggedParagraphs'];need(type(tags) is list and all(type(x) is int and 0<=x<7 for x in tags) and tags==sorted(set(tags)) and 3 in tags,'actual usable tagged long-row layout')
 need(type(report['originals']) is dict and set(report['originals'])==set(STEMS),'two actual originals')
 for v in report['originals'].values():
  need(type(v) is dict and set(v)=={'sample','span'},'exact original result')
  span=v['span'];need(type(span) is dict and set(span)=={'span','required','maxGap'} and 0<=num(span['required'])<=num(span['span']) and 0<num(span['maxGap'])<=num(span['span']),'actual original span')
  sample=v['sample'];need(type(sample) is dict and set(sample)=={'scope','samples','visual','receipt'} and (sample['scope'],sample['visual'],sample['receipt'])==('original-encoded-sample-metadata-only','not-evaluated','not-created'),'actual original sample scope')
  stats=sample['samples'];need(type(stats) is dict and set(stats)=={'count','timescale','codec'} and all(type(stats[k]) is int and stats[k]>0 for k in ('count','timescale')) and stats['count']>=2 and stats['codec'] in ('hvc1','hev1'),'actual HEVC sample metadata')
def pack(out,stream,run,commit,*,report=None,reason=None):
 ids(run,commit);out=Path(out).resolve();private(out);files={};positive=report is not None
 if positive:
  report_ok(report,commit);need(reason is None and not os.path.lexists(out/'failure.json'),'failure evidence excludes positive')
 else:need(reason in ('lifecycle-incomplete','structural-gate-failed'),'failure reason')
 allow=PASS if positive else FAIL
 used=state_used=0
 with tarfile.open(fileobj=stream,mode='w|') as t:
  for n,limit in allow.items():
   path=path_for(n)
   if not os.path.lexists(out/path):
    need(not positive,'required file absent');continue
   if n=='failure.json':
    try:b=disk(out,path,limit);failure_detail(b,reason)
    except (OSError,ValueError,TypeError,KeyError):continue
    files[n]=add(t,n,b);used+=len(b);continue
   # Failure-only unsafe optional files are omitted before tar writes. Never
   # continue after a partial member write (seal deletes entire ciphertext).
   try:desc=stream_file(out,path,limit)
   except (OSError,ValueError):
    if positive:raise
    continue
   if n in STATE and state_used+desc['bytes']>24<<20:
    need(not positive,'positive state aggregate bound');continue
   if used+desc['bytes']>MAX_TOTAL:
    need(not positive,'positive archive aggregate bound');continue
   files[n]=stream_file(out,path,limit,t,n);need(files[n]==desc,'evidence changed pre-stream');used+=desc['bytes']
   if n in STATE:state_used+=desc['bytes']
  need(files and sum(v['bytes'] for n,v in files.items() if n in STATE)<=24<<20,'empty/excessive state evidence')
  if positive:files['structural.json']=add(t,'structural.json',canonical(report))
  manifest=dict(version=VERSION,kind=KIND,case=CASE,run=run,commit=commit,result='native-pass' if positive else 'fail',visualReview='pending' if positive else 'not-evaluated',reason=reason,files=files,missing=sorted(set(allow)-set(files)))
  add(t,'manifest.json',canonical(manifest))
 return manifest
def check(stream,run,commit,*,output=None):
 ids(run,commit);start=stream.tell();files={};seen=set();manifest=report=detail=None;state_total=0
 total=0
 if output is not None:private(output);need(not list(output.iterdir()),'fresh exact replay root')
 with tarfile.open(fileobj=stream,mode='r:') as t:
  for entry in t:
   n=entry.name;need(n not in seen and n in set(FAIL)|{'manifest.json','structural.json'} and entry.type==tarfile.REGTYPE and entry.mode==0o600 and entry.uid==entry.gid==entry.mtime==0 and not entry.uname and not entry.gname and not entry.linkname and not entry.pax_headers,'unsafe tar member');seen.add(n)
   limit=FAIL.get(n,64<<10);need(0<entry.size<=limit,'tar member bound');total+=entry.size;need(total<=MAX_TOTAL+(128<<10),'archive aggregate bound')
   if n in STATE:state_total+=entry.size;need(state_total<=24<<20,'total state archive bound')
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
 sender(repo,commit)
 if manifest['result']=='fail':return dict(result='fail',visualReview='not-evaluated',semanticReplay='not-claimed')
 stream.seek(start)
 with tempfile.TemporaryDirectory(prefix='e06-r1-native-private-replay-') as d:
  out=Path(d).resolve();need(check(stream,run,commit,output=out)==(manifest,report),'receipt changed between reads')
  need(evaluate(repo,out,commit)==report,'actual semantic replay mismatch')
 return dict(result='native-pass',visualReview='pending',semanticReplay='verified',scope='r1-passive-layout-dual-original-only',visualParityProven=False,sourceRangeProof=False,readingProof=False,chapterEndProof=False,offerProof=False,formalIntegration=False)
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
 sender(repo,commit);exact(repo,FOLDER+'/receipt.py');exact(repo,FOLDER+'/pack_worker.py')
 pipe=types.ModuleType('e06_r1_owned_pipe');pipe.__file__=str(repo/PIPE);exec(compile(exact(repo,PIPE,PIPE_SHA),pipe.__file__,'exec'),pipe.__dict__)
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
  with tempfile.TemporaryDirectory(prefix='e06-r1-native-private-pack-',dir=cipher.parent) as d:
   tmp=Path(d).resolve();ctx=tmp/'context.json';result=tmp/'manifest.json';private(tmp)
   save_exclusive(ctx,canonical(dict(report=report,reason=reason)))
   start=time.monotonic();end=start+420;stop=end+30
   left=[sys.executable,'-I','-B',str(repo/FOLDER/'pack_worker.py'),'--repo',str(repo),'--out',str(out),'--context',str(ctx),'--result',str(result),'--run',run,'--commit',commit]
   pipe.pipe_owned(left,[str(age),'--encrypt','--recipient',RECIPIENT,'-o',str(pending)],end,stop,cancel,cwd=repo)
   m=obj(disk(tmp,'manifest.json',64<<10));need(m['version']==VERSION and m['kind']==KIND and m['case']==CASE and m['run']==run and m['commit']==commit and m['result']==('native-pass' if report is not None else 'fail'),'exact R1 worker manifest')
   # No second native decode. Re-evaluate unchanged source/state/sample metadata
   # after streaming, and rehash each exact original member.
   if report is not None:need(not os.path.lexists(out/'failure.json') and evaluate(repo,out,commit)==report,'positive replay changed')
   for n,v in m['files'].items():
    if n!='structural.json':need(stream_file(out,path_for(n),FAIL[n])==v,'packed evidence changed')
   desc=pipe.digest_cipher(pending,cancel,deadline=end);need(desc['bytes']<=MAX_CIPHER,'R1 ciphertext bound')
   cancel.check();need(time.monotonic()<=end and not os.path.lexists(cipher),'late/unsafe R1 publication')
   if report is not None:need(not os.path.lexists(out/'failure.json'),'actual failure appeared before publication')
   os.rename(pending,cipher);published=True;cancel.check();need(time.monotonic()<=end,'late R1 publication')
   return m['result']
 except BaseException:
  pending.unlink(missing_ok=True)
  if published:cipher.unlink(missing_ok=True)
  raise
 finally:
  for sig,old in previous.items():signal.signal(sig,old)
def receive(repo,cipher,expected_sha256,run,commit,*,age,identity):
 """Explicit authorized receiver; private identity never read by this code.
 AEAD decryption must finish successfully before tar/semantic replay. Caller
 must bind expected ciphertext digest to the original artifact/run separately.
 """
 import signal,time
 repo,cipher,identity=map(lambda p:Path(p).resolve(),(repo,cipher,identity));ids(run,commit)
 need(type(expected_sha256) is str and re.fullmatch('[0-9a-f]{64}',expected_sha256),'exact encrypted artifact digest')
 private(cipher.parent);need(identity.is_absolute() and identity.is_file() and identity.stat().st_mode&0o077==0,'private authorized identity')
 desc=stream_file(cipher.parent,cipher.name,MAX_CIPHER);need(desc['sha256']==expected_sha256,'exact encrypted artifact bytes')
 with tempfile.TemporaryDirectory(prefix='e06-r1-authenticated-private-') as d:
  folder=Path(d).resolve();private(folder);plain=folder/'authenticated.tar'
  # Bound the decrypt output by a hard file-size limit in the child, not a
  # trust assumption about an encrypted archive's compressed size.
  import resource
  def file_limit():resource.setrlimit(resource.RLIMIT_FSIZE,(MAX_TOTAL+(2<<20),MAX_TOTAL+(2<<20)))
  fd=os.open(plain,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
  with os.fdopen(fd,'wb') as f:
   p=sp.Popen([str(age),'--decrypt','--identity',str(identity),str(cipher)],stdout=f,stderr=sp.DEVNULL,start_new_session=True,preexec_fn=file_limit)
   try:code=p.wait(timeout=420)
   except BaseException:
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    p.wait(timeout=15);raise
   f.flush();os.fsync(f.fileno());need(code==0,'age authenticated decrypt failed')
  need(stream_file(cipher.parent,cipher.name,MAX_CIPHER)==desc,'ciphertext changed during authenticated decrypt')
  need(0<plain.stat().st_size<=MAX_TOTAL+(2<<20),'bounded authenticated plaintext')
  with plain.open('rb') as stream:return replay(repo,stream,run,commit)
