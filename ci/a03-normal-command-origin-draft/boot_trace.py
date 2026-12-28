"""A03 exact native boot/display diagnostic journal; no changed native action."""
import base64,hashlib,json,math,os,re,stat,subprocess as sp,sys,time,types
from pathlib import Path
SENDER='ci/a03-normal-sender-draft/lifecycle.py';SENDER_SHA='2d99a387b70e9733f38632c9971673b24e4800d86fdaf3db7d33e877c1409a28'
HOST='ci/a03-normal-sender-draft/host.py';HOST_SHA='102c3c8c453528bd5fb90799d718390406c97d0046fcb1feccd43f992b3962ea'
FREEZE='81d506984b426e250ade17b8f66009670529dbd4';TREE='528742d346cf43c781a65ebe6810df1d4b8b15e4'
RECEIPT='74054ba123160bc1132542816987e404f70f0665';RECEIPT_TREE='406410481e846c01c624e2fc45b054bad5300c98'
VERSION='A03-NORMAL-BOOT-COMMANDS-2';FILE='boot-stages.jsonl'
PREV_ACT='11be956e1111944abd4451d0bb6814b9bb7d7df3';PREV_TREE='756cb5953b67f184875dc3d36fdceb3840b9c6bc'
PREV_TRACE='ci/a03-normal-boot-inventory-retry-draft/boot_trace.py';PREV_SHA='f300ec573d06d3bc97855d68abd2d9be705f15bdcca4b682554165a768db891f'
V4_ACT='cf19055131f69d5e5771a14cd9ec9785f571f1d7';V4_TREE='82c1ca3224b605b95980d2aa875b037fee050483'
V4_TRACE='ci/a03-normal-sender-stage-draft/sender_trace.py';V4_TRACE_SHA='f72c0fac61c7eb07c668aa81229c46534b64eb727f16dd49464b1d631e48c1b7'
TRACE='ci/a03-normal-command-origin-draft/sender_trace.py';ORIGIN='ci/a03-normal-command-origin-draft/command_origin.py'
MAX_PREFIX=128<<10;MAX_FILE=8<<20;MAX_COMMANDS=20
INVENTORY=['xcrun','simctl','list','devices','-j'];FIRST=60;RETRY=120
AFTER='ci/duo-pose-afterboot-retry-draft/run.py';AFTER_SHA='9adc991d3d3691675c7815f69a936ec899c5d732b556507b3ebb4730c42e311b'
CLEAN='ci/exact-uuid-cleanup-v2-draft/cleanup.py';CLEAN_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
ACT='ceba33fa1f1ba43901ca31c42c74d68475a10da1';ACT_TREE='050cebbeed3d99da093a0ce1d9215efc0e9142ba'
OLD='ci/a03-normal-boot-trace-draft/boot_trace.py';OLD_SHA='ff5e14afe17bec5d9f2d5ab60286e0a82d1f2735ee82d414aba64bdbf5b18268'
SIM=['xcrun','simctl'];BUNDLE='com.jin.duoreader'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def pairs(items):
 d={}
 for k,v in items:need(k not in d,'duplicate JSON');d[k]=v
 return d
def parse(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,n,d):
 p=repo/n;st=p.lstat();need(p.resolve()==p and stat.S_ISREG(st.st_mode) and st.st_nlink==1,'exact regular source')
 raw=p.read_bytes();need(sha(raw)==d==sha(git(repo,'show',ref+':'+n)),'exact frozen source');return raw
def once(s,a,b):need(s.count(a)==1,'exact lifecycle transform anchor');return s.replace(a,b,1)
def uuid(u):return type(u) is str and re.fullmatch(r'[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}',u) is not None
def owned_name(n):return type(n) is str and re.fullmatch(r'DuoA03Normal-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',n) is not None
def payload(value):
 if value is None:return None
 need(type(value) in (str,bytes),'native output type')
 b=value.encode('utf8',errors='surrogatepass') if isinstance(value,str) else value
 return dict(kind='text' if isinstance(value,str) else 'bytes',bytes=len(b),sha256=sha(b),prefixBase64=base64.b64encode(b[:MAX_PREFIX]).decode(),truncated=len(b)>MAX_PREFIX)
def unpayload(v):
 if v is None:return None
 need(type(v) is dict and set(v)=={'kind','bytes','sha256','prefixBase64','truncated'} and v['kind'] in ('text','bytes') and type(v['bytes']) is int and v['bytes']>=0 and type(v['truncated']) is bool and type(v['prefixBase64']) is str and re.fullmatch('[0-9a-f]{64}',v['sha256']),'bounded native output')
 b=base64.b64decode(v['prefixBase64'],validate=True);need(len(b)==min(v['bytes'],MAX_PREFIX) and v['truncated']==(v['bytes']>MAX_PREFIX),'native output prefix bound')
 if not v['truncated']:need(sha(b)==v['sha256'],'native output digest')
 return b
class Journal:
 def __init__(self,out,ref,uid,name):
  need(uuid(uid) and owned_name(name) and re.fullmatch('[a-f0-9]{40}',ref),'exact owned journal identity')
  self.path=out/FILE;self.seq=0;self.total=0;self.active=True;self.healthy=True;self.identity=dict(version=VERSION,commit=ref,device=uid,name=name)
  try:
   fd=os.open(self.path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600);os.close(fd)
  except OSError:self.healthy=False
 def put(self,row):
  if not self.healthy:return
  try:
   raw=canonical(dict(self.identity,**row))+b'\n';need(self.total+len(raw)<=MAX_FILE,'boot journal bound')
   fd=os.open(self.path,os.O_WRONLY|os.O_APPEND|os.O_NOFOLLOW|os.O_NONBLOCK)
   with os.fdopen(fd,'ab') as f:
    s=os.fstat(f.fileno());need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_mode&0o077==0 and s.st_size==self.total,'stable private boot journal')
    f.write(raw);f.flush();os.fsync(f.fileno())
   self.total+=len(raw)
  except (OSError,ValueError):self.healthy=False
 def call(self,label,argv,timeout,invoke):
  # Exact command is invoked once, using the prior implementation/deadline;
  # the journal captures its returned string or real subprocess exception.
  if not self.healthy or self.seq>=MAX_COMMANDS:return invoke()
  i=self.seq;self.seq+=1
  head=dict(seq=i,label=label,argv=argv,timeout=timeout)
  self.put(dict(head,phase='enter',epoch=time.time(),uptime=time.monotonic()))
  try:result=invoke()
  except BaseException as exc:
   try:
    code=exc.returncode if isinstance(exc,sp.CalledProcessError) else None
    known=isinstance(exc,(sp.TimeoutExpired,sp.CalledProcessError))
    self.put(dict(head,phase='exit',epoch=time.time(),uptime=time.monotonic(),status='timeout' if isinstance(exc,sp.TimeoutExpired) else 'error',exception=type(exc).__name__,returncode=code,exceptionArgvMatches=(list(exc.cmd)==argv if known and isinstance(exc.cmd,(list,tuple)) else None),stdout=payload(getattr(exc,'output',None)),stderr=payload(getattr(exc,'stderr',None)),ownedChildExitConfirmed=getattr(exc,'a03OwnedChildExitConfirmed',False) is True))
   except (ValueError,TypeError,OSError):self.healthy=False
   raise
  self.put(dict(head,phase='exit',epoch=time.time(),uptime=time.monotonic(),status='ok',exception=None,returncode=0,exceptionArgvMatches=None,stdout=payload(result),stderr=None,ownedChildExitConfirmed=False))
  return result
 def command(self,label,command,argv,timeout):
  return self.call(label,argv,timeout,lambda:command(argv,timeout))
 def boot_inventory(self,strict):
  # Only the frozen strict collector can produce the exact reaped timeout.
  # No other native command uses this retry path.
  def invoke(args,seconds):
   try:
    p=strict(args,timeout=seconds,check=False,capture_output=True,text=True)
   except sp.TimeoutExpired as exc:
    need(exc.cmd==INVENTORY and exc.timeout==seconds,'unexpected strict timeout identity')
    exc.a03OwnedChildExitConfirmed=True
    raise
   need(type(p.returncode) is int and type(p.stdout) is type(p.stderr) is bytes and len(p.stdout)<=1<<20 and len(p.stderr)<=1<<20,'bounded native inventory streams')
   if p.returncode:raise sp.CalledProcessError(p.returncode,args,output=p.stdout,stderr=p.stderr)
   # Match old check_output(...,stderr=STDOUT,text=True).strip() only
   # for actual clean JSON stdout. Any separate stderr fails closed.
   need(p.stderr==b'','unexpected native inventory stderr')
   return p.stdout.decode('utf-8','strict').strip()
  try:return self.command('boot-inventory',invoke,INVENTORY,FIRST)
  except sp.TimeoutExpired as exc:
   need(getattr(exc,'a03OwnedChildExitConfirmed',False) is True and self.healthy and self.seq==3,'no verified/reported first inventory timeout')
  return self.command('boot-inventory-retry',invoke,INVENTORY,RETRY)
 def owned_inventory(self,h):
  old=h.command
  def captured(args,timeout=60):return self.command('owned-boot-inventory',old,args,timeout)
  h.command=captured
  try:return h.inventory()
  finally:h.command=old
 def native_class(self,base):
  journal=self
  class Native(base):
   def command(self,*args):
    label=None
    if args==('list','devices','-j'):label='native-inventory'
    elif args==('getenv',self.udid,'SIMULATOR_RUNTIME_VERSION'):label='native-runtime-version'
    elif args==('getenv',self.udid,'SIMULATOR_MODEL_IDENTIFIER'):label='native-model'
    elif args in (('get_app_container',self.udid,BUNDLE,'app'),('get_app_container',self.udid,BUNDLE,'data')):label='native-container-'+args[-1]
    original=super().command
    if journal.active and label:return journal.call(label,[*SIM,*args],20,lambda:original(*args))
    return original(*args)
  return Native
def derive(raw):
 need(sha(raw)==SENDER_SHA,'exact frozen lifecycle bytes')
 s=raw.decode()
 s=once(s,"  life.command([*SIM,'boot',u],90);life.command([*SIM,'bootstatus',u,'-b'],240)","  journal=BootJournal(out,ref,u,lease.name)\n  journal.command('boot',life.command,[*SIM,'boot',u],90);journal.command('bootstatus',life.command,[*SIM,'bootstatus',u,'-b'],240)")
 s=once(s,"  boot=life.command([*SIM,'list','devices','-j']);","  boot=journal.boot_inventory(strict_inventory_run);")
 s=once(s,"  row=h.own_row(h.inventory(),lease.name,u);need(row['state']=='Booted'","  row=h.own_row(journal.owned_inventory(h),lease.name,u);need(row['state']=='Booted'")
 s=once(s,"  listing=life.command([*SIM,'listapps',u]);","  listing=journal.command('fresh-apps',life.command,[*SIM,'listapps',u],60);")
 s=once(s,"  life.command([*SIM,'install',u,str(paths[a.BUNDLE])],120);native=a.native_class(h,g,c)(lease,time.time(),pins['apps'],pins['pluginSHA256']);native.preflight()","  journal.command('install-app',life.command,[*SIM,'install',u,str(paths[a.BUNDLE])],120);native=journal.native_class(a.native_class(h,g,c))(lease,time.time(),pins['apps'],pins['pluginSHA256']);native.preflight()")
 s=once(s,"  mapping=life.command([*SIM,'io',u,'enumerate']);","  mapping=journal.command('display-before-test',life.command,[*SIM,'io',u,'enumerate'],60);")
 s=once(s,"save('phone.json',phone);event('booted')","save('phone.json',phone);event('booted');journal.active=False")
 s=once(s,"life.panel(life.command([*SIM,'io',u,'enumerate']))==display","life.panel(journal.command('display-after-test',life.command,[*SIM,'io',u,'enumerate'],60))==display")
 return s
def adapter(repo,ref):
 repo=Path(repo).resolve()
 for r,t in ((FREEZE,TREE),(RECEIPT,RECEIPT_TREE),(ACT,ACT_TREE),(PREV_ACT,PREV_TREE),(V4_ACT,V4_TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact official source tree');git(repo,'merge-base','--is-ancestor',r,ref)
 old_trace=exact(repo,ref,OLD,OLD_SHA);need(old_trace==git(repo,'show',ACT+':'+OLD),'exact failed V2 trace source')
 raw=exact(repo,ref,SENDER,SENDER_SHA);host=exact(repo,ref,HOST,HOST_SHA)
 helper=types.ModuleType('a03_strict_inventory_helper');helper.__file__=str(repo/AFTER);exec(compile(exact(repo,ref,AFTER,AFTER_SHA),helper.__file__,'exec'),helper.__dict__)
 need(helper.LIST==INVENTORY and helper.RETRY==RETRY,'exact known strict inventory policy')
 strict=helper.strict_bounded(exact(repo,ref,CLEAN,CLEAN_SHA))
 previous=exact(repo,ref,PREV_TRACE,PREV_SHA);need(previous==git(repo,'show',PREV_ACT+':'+PREV_TRACE),'exact V3 trace')
 trace=types.ModuleType('a03_sender_stage_trace');trace.__file__=str(repo/TRACE);raw_trace=git(repo,'show',ref+':'+TRACE);need((repo/TRACE).read_bytes()==raw_trace,'exact sender trace source');exec(compile(raw_trace,trace.__file__,'exec'),trace.__dict__)
 need(raw_trace==exact(repo,ref,V4_TRACE,V4_TRACE_SHA)==git(repo,'show',V4_ACT+':'+V4_TRACE),'exact V4 stage trace unchanged')
 origin=types.ModuleType('a03_sender_command_origin');origin.__file__=str(repo/ORIGIN);origin_raw=git(repo,'show',ref+':'+ORIGIN);need((repo/ORIGIN).read_bytes()==origin_raw,'exact origin source');exec(compile(origin_raw,origin.__file__,'exec'),origin.__dict__)
 h=types.ModuleType('a03_boot_trace_host');h.__file__=str(repo/HOST);h.SenderTrace=origin.decorate(trace.Trace);h.TRACE_COMMIT=ref;exec(compile(origin.derive(trace.derive(host)),h.__file__,'exec'),h.__dict__)
 m=types.ModuleType('a03_boot_trace_lifecycle');m.__file__=str(repo/SENDER);m.__dict__['BootJournal']=Journal;m.__dict__['strict_inventory_run']=strict
 old=sys.modules.get('host');sys.modules['host']=h
 try:exec(compile(derive(raw),m.__file__,'exec'),m.__dict__)
 finally:
  if old is None:sys.modules.pop('host',None)
  else:sys.modules['host']=old
 return m
def expected_commands(uid,source_root):
 need(uuid(uid) and type(source_root) is str and Path(source_root).is_absolute() and str(Path(source_root))==source_root and '..' not in Path(source_root).parts,'exact actual source root')
 inventory=[*SIM,'list','devices','-j'];display=[*SIM,'io',uid,'enumerate']
 return [('boot',[*SIM,'boot',uid],90),('bootstatus',[*SIM,'bootstatus',uid,'-b'],240),('boot-inventory',inventory,60),('owned-boot-inventory',inventory,60),
         ('fresh-apps',[*SIM,'listapps',uid],60),('install-app',[*SIM,'install',uid,source_root+'/build/Build/Products/Debug-iphonesimulator/DuoReader.app'],120),
         ('native-inventory',inventory,20),('native-runtime-version',[*SIM,'getenv',uid,'SIMULATOR_RUNTIME_VERSION'],20),('native-model',[*SIM,'getenv',uid,'SIMULATOR_MODEL_IDENTIFIER'],20),
         ('native-inventory',inventory,20),('native-container-app',[*SIM,'get_app_container',uid,BUNDLE,'app'],20),
         ('native-inventory',inventory,20),('native-container-data',[*SIM,'get_app_container',uid,BUNDLE,'data'],20),
         ('display-before-test',display,60),('display-after-test',display,60)]
def number(x):need(type(x) in (int,float) and math.isfinite(x),'actual finite clock');return x
def verify(raw,life,build,commit,*,positive=False):
 need(type(raw) is bytes and 0<len(raw)<=MAX_FILE and raw.endswith(b'\n'),'bounded complete journal rows')
 need(life.get('commit')==commit and life.get('version')=='A03-NORMAL-LIFECYCLE-1','actual lifecycle identity')
 events=life['events'];names=[x['event'] for x in events];need(names.count('created')==names.count('built')==1,'actual created/built identity required for boot trace')
 created=events[names.index('created')];built=events[names.index('built')];uid=created['udid'];name=created['name'];need(uuid(uid) and owned_name(name) and number(created['epoch'])<=number(built['epoch']),'actual owned identity')
 need(build.get('commit')==commit and build.get('version')=='A03-NORMAL-BUILD-1','actual compiler source identity')
 expected=expected_commands(uid,build['sourceRoot'])
 rows=raw.splitlines()
 # A retry can be entered only immediately after an exact reaped timeout;
 # the original schedule otherwise remains unchanged, including failure prefixes.
 retry=len(rows)>6 and parse(rows[6]).get('label')=='boot-inventory-retry'
 if retry:expected.insert(3,('boot-inventory-retry',INVENTORY,RETRY))
 need(0<len(rows)<=2*len(expected),'exact bounded command rows')
 base={'version','commit','device','name','seq','label','argv','timeout','phase','epoch','uptime'}
 ext={'status','exception','returncode','exceptionArgvMatches','stdout','stderr','ownedChildExitConfirmed'}
 states=[];last_epoch=built['epoch'];last_u=0;pending=None
 for i,line in enumerate(rows):
  row=parse(line);need(canonical(row)==line and type(row) is dict,'canonical exact journal row')
  phase='enter' if i%2==0 else 'exit';seq=i//2;label,argv,timeout=expected[seq]
  need(set(row)==(base if phase=='enter' else base|ext) and (row['version'],row['commit'],row['device'],row['name'],row['seq'],row['label'],row['argv'],row['timeout'],row['phase'])==(VERSION,commit,uid,name,seq,label,argv,timeout,phase) and type(row['seq']) is int and type(row['timeout']) is int,'exact actual command row identity/order/deadline')
  t,u=number(row['epoch']),number(row['uptime']);need(last_epoch<=t and last_u<=u,'actual monotonic/wall stage order');last_epoch,last_u=t,u
  if phase=='enter':
   if label=='boot-inventory-retry':
    need(states[-1]['label']=='boot-inventory' and states[-1]['status']=='timeout' and states[-1]['reaped'] is True,'retry without exact reaped timeout')
   else:need(not states or states[-1]['status']=='ok','native command after terminal command failure')
   pending=row;continue
  out=unpayload(row['stdout']);err=unpayload(row['stderr']);status=row['status']
  if status=='ok':need(type(row['returncode']) is int and row['returncode']==0 and row['exception'] is None and row['exceptionArgvMatches'] is None and row['stdout'] is not None and row['stdout']['kind']=='text' and err is None,'actual successful native command result')
  elif status=='timeout':need(row['exception']=='TimeoutExpired' and row['returncode'] is None and row['exceptionArgvMatches'] is True,'actual timeout exception identity')
  else:need(status=='error' and type(row['exception']) is str and re.fullmatch('[A-Za-z_][A-Za-z0-9_]{0,128}',row['exception']) and (row['returncode'] is None or type(row['returncode']) is int and row['returncode']!=0) and row['exceptionArgvMatches'] in (None,True),'actual failed native command result')
  elapsed=u-pending['uptime'];reaped=row['ownedChildExitConfirmed']
  need(type(reaped) is bool and (not reaped or (status=='timeout' and label in ('boot-inventory','boot-inventory-retry') and elapsed>=timeout)),'invalid strict child reaping claim')
  states.append(dict(label=label,status=status,timeout=timeout,elapsed=elapsed,stdout=row['stdout'],exception=row['exception'],reaped=reaped))
  pending=None
 if positive:
  need(len(states)==len(expected) and pending is None and all(x['status']=='ok' or (retry and x['label']=='boot-inventory' and x['status']=='timeout' and x['reaped'] is True) for x in states) and names.count('booted')==names.count('test-exit')==1,'complete successful original boot command trace')
  need(parse(rows[2*(13+int(retry))+1])['epoch']<=events[names.index('booted')]['epoch'] and events[names.index('test-exit')]['epoch']<=parse(rows[2*(14+int(retry))])['epoch'],'actual pre/post display chronology')
  for label,want in (('native-runtime-version',b'27.3'),('native-model',b'iPhone18,3')):
   x=next(v for v in states if v['label']==label);need(unpayload(x['stdout'])==want and not x['stdout']['truncated'],'exact actual runtime/model command')
  need(life['diagnosticCompleted'] is True,'original diagnostic incomplete')
 last=states[-1] if states else None
 return dict(device=uid,complete=positive,completedCommands=len(states),lastCompleted=None if last is None else last['label'],lastStatus=None if last is None else last['status'],lastException=None if last is None else last['exception'],enteredWithoutExit=None if pending is None else pending['label'],inventoryRetryAttempted=retry,inventoryTimeoutReaped=any(x['label']=='boot-inventory' and x['status']=='timeout' and x['reaped'] is True for x in states),cause='not-established')
def bind_success(raw,life,build,commit,files):
 result=verify(raw,life,build,commit,positive=True)
 rows=[parse(x) for x in raw.splitlines()[1::2]]
 for label,name in (('boot-inventory','boot-inventory.json'),('fresh-apps','fresh-apps.txt'),('display-before-test','displays.txt')):
  row=next(x for x in rows if x['label']==('boot-inventory-retry' if label=='boot-inventory' and result['inventoryRetryAttempted'] else label));value=files[name]
  need(row['stdout']['bytes']==len(value) and row['stdout']['sha256']==sha(value),'actual command output vs retained evidence '+label)
 return result
