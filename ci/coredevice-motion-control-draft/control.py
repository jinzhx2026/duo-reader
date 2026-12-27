"""Independent synthetic CoreDevice transport control. No native work on import."""
import ast,base64,hashlib,json,math,os,re,selectors,shlex,signal,stat,subprocess as sp,sys,tempfile,time,types
from pathlib import Path
import live_start as live
FOLDER='ci/coredevice-motion-control-draft';VERSION='COREDEVICE-MOTION-CONTROL-1';KIND='coredevice-ordinary-phone-synthetic-transport';NAME='CoreDeviceMotionControl';STEM='01-recorder-transport';ORIGINAL=STEM+'.mp4';CASE='RecorderTransportUITests/RecorderTransportTests/testStaticMotionTransport'
V3='ci/coredevice-phone-capability-schema-v3-draft/diagnostic.py';V3_SHA='404864675c33736702fbbc6e752723fd340621db890c099834e0f8c0a776b0c2'
V3_FREEZE='adc092966d77a78212baa4b13c65c9a9cac9997e';V3_TREE='d98abf83c0820774f82a231bc059ad28c467a288'
ACT='9a40e310ed789c34e805f8b41a14964b6806146c';ACT_TREE='610d923cf3597e02a81d2cd12fdc7663aea1067e'
T='ci/recorder-transport-control-draft/control.py';T_SHA='6a4aec50ef875a7383250a75994be7e4dbca684cf70f558b27d245a83bebed3e';T_FREEZE='04c3432358d6cd2717ce492d5415764a160a8deb';T_TREE='1a7a959b0725070f93b4bc1acd082e7b9dfb2a24'
BASE='ci/epub-targeted-boot-receipt-draft/receipt.py';BASE_SHA='4f3cd1f2f0fafef3863c5d780db67e1d311487a19ffd2b61abea29011ec455a8'
CAPS={'run.log':8<<20,'device-ledger.jsonl':32<<20,'checks.json':64<<10,'toolchain.txt':1024,'build-pins.json':4096,'motion.jsonl':4096,'summary.json':2<<20,'native-tests.json':2<<20,'pts.txt':4<<20,'report.json':64<<10,ORIGINAL:1<<30}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def put(out,n,b):
 need(n in CAPS and 0<len(b)<=CAPS[n] and out.resolve()==out and (out/n).resolve()==out/n,'bounded private motion file')
 fd=os.open(out/n,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n,pin):
 p=repo/n;b=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(b)==pin and b==git(repo,'show','HEAD:'+n),'exact source '+n);return b
def mod(repo,n,pin):
 m=types.ModuleType('motion_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(exact(repo,n,pin),m.__file__,'exec'),m.__dict__);return m
def once(s,a,b):need(s.count(a)==1,'exact prior source anchor');return s.replace(a,b)
def source(repo,ref):
 repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact checkout')
 for c,t in ((V3_FREEZE,V3_TREE),(ACT,ACT_TREE),(T_FREEZE,T_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact history tree');git(repo,'merge-base','--is-ancestor',c,ref)
 need(exact(repo,V3,V3_SHA)==git(repo,'show',V3_FREEZE+':'+V3) and exact(repo,T,T_SHA)==git(repo,'show',T_FREEZE+':'+T),'exact frozen source')
 d=mod(repo,V3,V3_SHA);tr=mod(repo,T,T_SHA);tr.source(repo);s=d.source(repo,ref)
 # Only projection of prior exact plan: preserve all boot/runtime/device/
 # bracket/cleanup/identity conditions. Prepare bound XCTest before bracket.
 old=d.derive_v3(d.derive(d._raw));n=[n for n in ast.parse(old).body if isinstance(n,ast.FunctionDef) and n.name=='plan'];need(len(n)==1,'exact old plan')
 plan=ast.get_source_segment(old,n[0]);plan=once(plan,"  a,b,primary,times=bracket(s,driver,uid,'before',r);","  r['stage']='prepare-test';driver.prepare(uid);a,b,primary,times=bracket(s,driver,uid,'before',r);")
 d.NAME=NAME;d.ORIGINAL=ORIGINAL;d.STEM=STEM;d.VERSION=VERSION;d.KIND=KIND;d.CASE=CASE;d.SCOPE='synthetic-transport-only';exec(compile(plan,str(repo/V3),'exec'),d.__dict__)
 return d,tr,s
def argv(d,uid,primary,dest,result):
 return d.CAPTURE+['--device',uid,'--display-unique-id',primary,'--destination',str(dest),'--codec','hevc','--mask-policy','ignored','--duration',str(live.DURATION),'--timeout',str(live.COMMAND_TIMEOUT),'--json-output',str(result),'--no-wake-display']
def tick():return dict(epoch=time.time(),ns=time.monotonic_ns())
def ordered(a,b,max_s=None):
 for x in (a,b):need(type(x) is dict and set(x)=={'epoch','ns'},'exact clock');live.clock(x['epoch'],x['ns'])
 dt=(b['ns']-a['ns'])/1e9;need(dt>=0 and 0<=b['epoch']-a['epoch'] and abs(dt-(b['epoch']-a['epoch']))<.5 and (max_s is None or dt<=max_s),'ordered actual clocks')
def pg(p):
 try:return p.poll() is None and os.getpgid(p.pid)==p.pid
 except ProcessLookupError:return False
def absent(pid):
 try:os.killpg(pid,0);return False
 except ProcessLookupError:return True
 except PermissionError:return False
def reap(p):
 if p is None:return True
 if pg(p):
  try:os.killpg(p.pid,signal.SIGKILL)
  except ProcessLookupError:pass
 try:p.wait(timeout=5)
 except sp.TimeoutExpired:return False
 return absent(p.pid)
def marker(path):
 need(path.resolve()==path and path.is_file() and path.stat().st_nlink==1,'exact owned marker')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  a=os.fstat(f.fileno());raw=f.read(65);b=os.fstat(f.fileno())
 need(stat.S_ISREG(a.st_mode) and 0<len(raw)==a.st_size==b.st_size<=64 and a.st_ino==b.st_ino and a.st_mtime_ns==b.st_mtime_ns and a.st_ctime_ns==b.st_ctime_ns,'stable actual marker')
 text=raw.decode('ascii');need(re.fullmatch(r'[0-9]+\.[0-9]+',text),'exact marker clock string');x=float(text);at=tick();need(math.isfinite(x) and 0<x<=at['epoch'],'actual marker before observation')
 return dict(path=str(path),raw=text,epoch=x,seen=at)
def ack(path):
 p=Path(path+'.ack');need(p.resolve()==p,'exact exclusive marker sibling');a=tick()
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 try:os.fsync(fd)
 finally:os.close(fd)
 return dict(path=str(p),before=a,after=tick())
def marker_check(row,kind,uid):
 need(type(row) is dict and set(row)=={'path','raw','epoch','seen'},'exact marker row')
 p=Path(row['path']);need(p.is_absolute() and '..' not in p.parts and p.name==STEM+'.'+kind and re.fullmatch(r'phone-layout-[0-9A-Fa-f-]{36}',p.parent.name) and '/Devices/'+uid+'/data/Containers/Data/Application/' in str(p) and p.parent.parent.name=='Documents','owned runner marker path')
 need(live.UUID.fullmatch(p.parent.name.removeprefix('phone-layout-')) and live.UUID.fullmatch(p.parent.parent.parent.name) and p.parent.parent.parent.parent.name=='Application','exact current runner container UUID');need(type(row['raw']) is str and re.fullmatch(r'[0-9]+\.[0-9]+',row['raw']) and float(row['raw'])==row['epoch'] and 0<row['epoch']<=row['seen']['epoch'],'exact marker bytes/time');ordered(row['seen'],row['seen']);return p
def marker_in_inventory(row,inventory,uid,d,s):
 rt,v=s.m.hard.strict_inventory(inventory)[s.m.clean.identity(uid)];need(rt==d.RUNTIME and v.get('name')==NAME and type(v.get('dataPath')) is str,'exact returned runner device data root')
 base=Path(v['dataPath'])/'Containers/Data/Application';p=marker_check(row,'start',uid);need(base.is_absolute() and '..' not in base.parts and p.is_relative_to(base) and len(p.relative_to(base).parts)==4,'exact marker under owned returned data root')
def ack_check(a,m):
 need(type(a) is dict and set(a)=={'path','before','after'} and a['path']==m['path']+'.ack','exact marker ACK');ordered(m['seen'],a['before']);ordered(a['before'],a['after'],1)
def test_argv(plan,uid,out):
 return ['xcodebuild','test-without-building','-xctestrun',str(plan),'-destination','platform=iOS Simulator,id='+uid,'-parallel-testing-enabled','NO','-resultBundlePath',str(out/'Phone.xcresult'),'-only-testing:'+CASE]
def validate_pre(row,uid):
 need(type(row) is dict and set(row)=={'label','argv','pid','spawn','marker','error'} and row['label']=='prepare-test','exact test prep row')
 a=row['argv'];need(type(a) is list and len(a)==11 and Path(a[3]).is_absolute() and Path(a[3]).name=='RecorderTransport_iphonesimulator27.3-arm64.xctestrun' and Path(a[9]).is_absolute() and Path(a[9]).parent.name=='citation-proof' and a==test_argv(a[3],uid,Path(a[9]).parent),'exact test command')
 ordered(row['spawn'],row['spawn']);need(row['pid'] is None or type(row['pid']) is int and row['pid']>0,'actual test PID')
 if row['error'] is None:
  need(row['pid'] is not None,'test not spawned');marker_check(row['marker'],'start',uid);ordered(row['spawn'],row['marker']['seen'],91)
 else:need(type(row['error']) is str and row['marker'] is None,'actual failed preparation')
def capture_row(d,s,row,uid,id):
 fields={'label','argv','status','code','spawnPid','hostStart','hostEnd','captureSpawn','captureExit','ownedGroupAbsent','readinessEstablished','termination','jsonState','json','chunks','preAckCount','preAck','startAck','endMarker','endAck','testExit','testAbsent','error'}
 need(type(row) is dict and set(row)==fields and row['label']=='capture' and row['readinessEstablished'] is False,'exact capture ledger/no framebuffer readiness')
 a=row['argv'];dest=Path(a[a.index('--destination')+1]);result=Path(a[a.index('--json-output')+1]);need(dest.is_absolute() and dest.name==ORIGINAL and dest.parent.name=='citation-proof' and result.is_absolute() and result.name=='output.json' and re.fullmatch('coredevice-motion-[A-Za-z0-9_]+',result.parent.name) and a==argv(d,uid,id,dest,result),'exact capture argv')
 start=row['captureSpawn'];end=row['captureExit'];ordered(start,end,live.HOST_TIMEOUT+9);need(row['hostStart']==dict(epoch=start['epoch'],monotonic=start['ns']/1e9) and row['hostEnd']==dict(epoch=end['epoch'],monotonic=end['ns']/1e9),'exact host clock projection')
 need(type(row['chunks']) is list and type(row['preAckCount']) is int and 0<=row['preAckCount']<=len(row['chunks']),'exact raw ledger prefix')
 # Preserve complete raw bytes, enforce timestamps even on red; malformed
 # line content is a legitimate red observation, not positive evidence.
 raw={'stdout':bytearray(),'stderr':bytearray()};last=start
 for x in row['chunks']:
  need(type(x) is dict and set(x)=={'stream','bytesB64','epoch','monotonicNs'} and x['stream'] in raw,'exact raw pipe row')
  b=base64.b64decode(x['bytesB64'],validate=True);need(b and base64.b64encode(b).decode()==x['bytesB64'],'canonical raw pipe bytes');raw[x['stream']].extend(b);need(len(raw[x['stream']])<=live.MAX_BYTES,'bounded raw pipe')
  at=dict(epoch=x['epoch'],ns=x['monotonicNs']);ordered(last,at);ordered(at,end);last=at
 if row['preAck'] is not None:
  p=row['preAck'];obs,at=live.replay(row['chunks'][:row['preAckCount']],id,(start['epoch'],start['ns']),p);need(at is not None,'actual status observation')
  need(row['startAck'] is not None,'observed attempt lacks marker write');ordered(dict(epoch=at[0],ns=at[1]),row['startAck']['before'],1);ordered(row['startAck']['before'],row['startAck']['after'],1)
  for x in row['chunks'][row['preAckCount']:]:ordered(row['startAck']['after'],dict(epoch=x['epoch'],ns=x['monotonicNs']))
 else:need(row['preAckCount']==0 and row['startAck'] is None,'no fabricated pre-ACK')
 need(type(row['ownedGroupAbsent']) is bool and type(row['testAbsent']) is bool and row['status'] in ('returned','command-error') and (type(row['code']) is int if row['status']=='returned' else row['code'] is None),'actual process outcome')
 need(row['spawnPid'] is None or type(row['spawnPid']) is int and row['spawnPid']>0,'actual owned recorder PID')
 if row['ownedGroupAbsent']:need(row['spawnPid'] is not None,'absence without spawn')
 if row['endMarker'] is not None:marker_check(row['endMarker'],'end',uid)
 if row['endAck'] is not None:
  need(row['endMarker'] is not None and row['ownedGroupAbsent'],'end ACK before recorder absence');ack_check(row['endAck'],row['endMarker']);ordered(end,row['endAck']['before'])
 if row['jsonState']=='observed':
  j=row['json'];need(type(j) is dict and set(j)=={'raw','bytes','sha256'} and type(j['bytes']) is int and 0<j['bytes']<=2<<20 and len(j['raw'].encode())==j['bytes'] and sha(j['raw'].encode())==j['sha256'],'exact private capture JSON')
 else:need(row['jsonState'] in ('absent','invalid') and row['json'] is None,'unavailable capture JSON')
 if row['error'] is not None:return False
 need(row['status']=='returned' and row['code']==0 and row['ownedGroupAbsent'] and row['termination']=='normal-auto-stop' and row['testExit']==0 and row['testAbsent'] and row['preAck'] is not None and row['endAck'] is not None,'complete actual control process')
 # Exact actual terminal output grammar, no acceptance of buffer-at-exit.
 lines=raw['stdout'].decode('utf8','strict').splitlines();need(len(lines)==7 and lines[:3]==[live.START.decode(),'Display: '+id,live.HEADER.decode()] and lines[3:5]==['Stopping recording...','Screen recording saved to: '+str(dest)] and re.fullmatch(r'Duration: [0-9]+\.[0-9]+ seconds',lines[5]) and lines[6]=='Codec: hevc' and not raw['stderr'],'exact observed native capture transcript')
 need(row['jsonState']=='observed','actual result JSON absent');j=s.v.obj(row['json']['raw']);s.v.fields(j,{'info','result'});i=j['info'];s.v.fields(i,s.v.INFO_KEYS)
 need(i['version']=='699.4' and type(i['jsonVersion']) is int and i['jsonVersion']==6 and i['outcome']=='success' and i['commandType']=='devicectl.device.capture.screenrecording' and i['arguments']==a[1:] and type(i['environment']) is dict,'exact actual returned capture envelope')
 r=j['result'];s.v.fields(r,{'codec','destination','deviceIdentifier','duration'});need(r['codec']=='hevc' and r['destination']==dest.as_uri() and s.v.canonical_uuid(r['deviceIdentifier'])==uid and s.v.finite(r['duration']) and 0<r['duration']<=live.HOST_TIMEOUT,'exact returned capture identity / diagnostic duration')
 return True

class Driver:
 def __init__(self,d,tr,s,work,out,plan,emit):
  self.d=d;self.tr=tr;self.s=s;self.work=work;self.out=out;self.plan=plan;self.emit=emit;self.old=d.Actual(s,out,emit);self.test=None;self.root=None;self.pre=None;self.uid=None
 def command(self,label,argv,timeout):
  r=self.old.command(label,argv,timeout)
  if label=='after-boot' and r['status']=='returned' and r['code']==0:self.inventory=self.s.old.obj(r['stdout'])
  return r
 def query(self,*a):return self.old.query(*a)
 def prepare(self,uid):
  self.uid=uid;a=test_argv(self.plan,uid,self.out);row=dict(label='prepare-test',argv=a,pid=None,spawn=tick(),marker=None,error=None)
  try:
   rt,x=self.s.m.hard.strict_inventory(self.inventory)[self.s.m.clean.identity(uid)];root=Path(x['dataPath'])/'Containers/Data/Application'
   need(root.resolve()==root and root.is_dir() and '/Devices/'+uid+'/data/Containers/Data/Application' in str(root),'owned actual runner container root')
   self.root=root;print(shlex.join(a),flush=True);self.test=sp.Popen(a,cwd=self.work,start_new_session=True);row['pid']=self.test.pid
   p=self.tr.wait_marker(self.test,root,'*/Documents/phone-layout-*/'+STEM+'.start',row['spawn']['epoch']);row['marker']=marker(p);validate_pre(row,uid);marker_in_inventory(row['marker'],self.inventory,uid,self.d,self.s)
  except Exception as exc:row.update(error=type(exc).__name__,marker=None)
  finally:self.pre=row;self.emit(row)
  need(row['error'] is None,'actual test prep failed')
 def capture(self,uid,id):
  out=self.out;dest=out/ORIGINAL;need(not os.path.lexists(dest) and self.test is not None and self.pre['marker'] is not None,'fresh capture and prepared owned test')
  with tempfile.TemporaryDirectory(prefix='coredevice-motion-',dir=self.work) as tmp:
   result=Path(tmp).resolve()/'output.json';a=argv(self.d,uid,id,dest,result);start=tick();stamp=lambda t:dict(epoch=t['epoch'],monotonic=t['ns']/1e9)
   row=dict(label='capture',argv=a,status='command-error',code=None,spawnPid=None,hostStart=stamp(start),hostEnd=None,captureSpawn=start,captureExit=None,ownedGroupAbsent=False,readinessEstablished=False,termination='not-spawned',jsonState='absent',json=None,chunks=[],preAckCount=0,preAck=None,startAck=None,endMarker=None,endAck=None,testExit=None,testAbsent=False,error=None)
   proc=None;obs=live.StartObservation(id,start['epoch'],start['ns']);deadline=start['ns']/1e9+live.HOST_TIMEOUT;seen_total={'stdout':0,'stderr':0}
   try:
    proc=sp.Popen(a,cwd=self.work,stdout=sp.PIPE,stderr=sp.PIPE,start_new_session=True);row.update(spawnPid=proc.pid,termination='normal-auto-stop')
    with selectors.DefaultSelector() as sel:
     for stream,f in [('stdout',proc.stdout),('stderr',proc.stderr)]:os.set_blocking(f.fileno(),False);sel.register(f,selectors.EVENT_READ,stream)
     while sel.get_map() or proc.poll() is None:
      need(time.monotonic()<deadline,'bounded capture host deadline')
      events=sel.select(.05)
      # Drain all currently available bytes before considering the ACK.
      while events:
       for key,_ in events:
        try:b=os.read(key.fileobj.fileno(),65536)
        except BlockingIOError:continue
        at=tick()
        if not b:sel.unregister(key.fileobj);continue
        stream=key.data;seen_total[stream]+=len(b);need(seen_total[stream]<=live.MAX_BYTES,'bounded actual pipe read')
        x=dict(stream=stream,bytesB64=base64.b64encode(b).decode(),epoch=at['epoch'],monotonicNs=at['ns']);row['chunks'].append(x)
        if row['startAck'] is None:obs.feed(stream,b,at['epoch'],at['ns'])
       events=sel.select(0)
      if row['startAck'] is None:
       at=tick();alive=proc.poll() is None;owned=pg(proc)
       if obs.candidate(at['epoch'],at['ns'],child_alive=alive,owned_group=owned,drained=True):
        need(pg(self.test),'owned XCTest no longer alive');p=dict(epoch=at['epoch'],monotonicNs=at['ns'],childAlive=alive,ownedGroup=owned,drained=True);obs.acknowledge(at['epoch'],at['ns'],child_alive=alive,owned_group=owned,drained=True)
        # Keep only actual successful marker write as an ACK. A failed
        # marker write remains red and raw chunks preserved.
        write=ack(self.pre['marker']['path']);row.update(preAck=p,preAckCount=len(row['chunks']),startAck=write)
       elif obs.blocked or time.monotonic()-start['ns']/1e9>20:raise ValueError('actual live start status unavailable')
      if row['startAck'] is not None and row['endMarker'] is None:
       p=Path(self.pre['marker']['path']).with_name(STEM+'.end')
       if os.path.lexists(p) and pg(proc):row['endMarker']=marker(p)
      need(self.test.poll() is None,'XCTest exited before recorder completion')
    row.update(status='returned',code=proc.wait(timeout=max(.001,deadline-time.monotonic())),ownedGroupAbsent=absent(proc.pid));row['captureExit']=tick();row['hostEnd']=stamp(row['captureExit'])
    need(row['code']==0 and row['ownedGroupAbsent'] and row['startAck'] is not None and row['endMarker'] is not None,'incomplete actual recorder or test action interval')
    row['endAck']=ack(row['endMarker']['path']);row['testExit']=self.test.wait(timeout=100);row['testAbsent']=absent(self.test.pid);need(row['testExit']==0 and row['testAbsent'],'actual XCTest completion')
   except Exception as exc:
    row['error']=type(exc).__name__
    if row['hostEnd'] is None:
     row['ownedGroupAbsent']=reap(proc) if proc is not None else False;row['captureExit']=tick();row['hostEnd']=stamp(row['captureExit']);row['termination']='bounded-error-'+type(exc).__name__
    if self.test is not None:row['testAbsent']=reap(self.test);row['testExit']=self.test.poll()
   finally:
    if proc is not None:
     proc.stdout.close();proc.stderr.close()
    if os.path.lexists(result):
     try:raw=self.s.m.probe.read_output_file(result);row.update(jsonState='observed',json=dict(raw=raw,bytes=len(raw.encode()),sha256=sha(raw.encode())))
     except Exception:row['jsonState']='invalid'
    if row['ownedGroupAbsent'] and os.path.lexists(dest):
     try:self.s.boundary.stable_file(out,ORIGINAL,1<<30,normalize=True)
     except Exception:pass
    # Collect genuine native result and journal before deleting device.
    for n,verb in (('summary.json','summary'),('native-tests.json','tests')):
     try:
      b=sp.check_output(['xcrun','xcresulttool','get','test-results',verb,'--path',str(out/'Phone.xcresult')],timeout=60);put(out,n,b)
     except Exception:row['error']=row['error'] or 'NativeResultUnavailable'
    try:self.tr.collect_motion(self.repo,self.work,out,uid)
    except Exception:row['error']=row['error'] or 'MotionJournalUnavailable'
    self.emit(row)
   need(capture_row(self.d,self.s,row,uid,id),'actual motion control did not complete');return row
 def cleanup(self,uid):
  # Only owned XCTest process, then prior exact UUID cleanup. Never leave
  # a still-live test while deleting the simulator.
  test_clean=reap(self.test)
  c=self.old.cleanup(uid)
  need(test_clean,'owned test group cleanup unconfirmed');return c

class Replay:
 def __init__(self,d,s,rows,r):
  self.d=d;self.s=s;self.old=d.Replay(s,rows,r);self.pre=None;self.capture_record=None
 def command(self,*a):
  r=self.old.command(*a)
  if a[0]=='after-boot' and r['status']=='returned' and r['code']==0:self.inventory=self.s.old.obj(r['stdout'])
  return r
 def query(self,*a):return self.old.query(*a)
 def prepare(self,uid):
  self.pre=self.old.take();validate_pre(self.pre,uid);need(self.pre['error'] is None,'actual test prep failed');marker_in_inventory(self.pre['marker'],self.inventory,uid,self.d,self.s)
 def capture(self,uid,primary):
  row=self.old.take();self.capture_record=row;need(capture_row(self.d,self.s,row,uid,primary),'actual motion control did not complete');return row
 def cleanup(self,uid):return self.old.cleanup(uid)

def lifecycle_replay(d,s,out):
 r=s.old.obj(s.old.read(out,'checks.json',CAPS['checks.json']));rows=[s.old.obj(x) for x in s.old.read(out,'device-ledger.jsonl',CAPS['device-ledger.jsonl']).splitlines()];need(rows and rows[-1]=={'phoneCapability':r} and type(r.get('hostAccepted')) is bool,'actual lifecycle report')
 reported=r['original'];actual=d.stable_original(s,out)
 if reported['status']=='retained':need(actual==reported,'exact original retained')
 else:need(reported['status']=='unavailable' and reported['raw'] is None and reported['table'] is None and not os.path.lexists(out/ORIGINAL),'actual unavailable original')
 driver=Replay(d,s,rows[:-1],r);expected=d.plan(s,driver,r['hostAccepted'],out,lambda *_:reported);need(driver.old.i==len(rows)-1 and canon(r)==canon(expected),'independent exact lifecycle replay')
 return r,driver

def analyze(repo,ref,out):
 d,tr,s=source(repo,ref);r,driver=lifecycle_replay(d,s,out)
 report=dict(version=VERSION,kind=KIND,productAcceptance='not-evaluated',visualReview='not-evaluated',framebufferReadiness=False,fullStaticTailEvidence=False,transport='fail',stage=r['stage'],checks={},metrics={},original=r['original'])
 if r['blocker'] is not None or r['stage']!='capture-returned-review-required' or r['cleanupConfirmed'] is not True:return report
 cap=driver.capture_record;pre=driver.pre;need(cap is not None and pre is not None,'actual control rows')
 start=pre['marker'];end=cap['endMarker'];marker_check(start,'start',r['udid']);ack_check(cap['startAck'],start)
 need(Path(start['path']).parent==Path(end['path']).parent,'exact same runner marker directory')
 a=cap['startAck']['after'];b=cap['endMarker']['seen'];ordered(a,b);stop=cap['captureExit'];ordered(b,stop)
 need(start['seen']['epoch']<=r['beforeTimings'][0]['hostStartEpoch'] and start['seen']['ns']/1e9<=r['beforeTimings'][0]['hostStartMonotonic'],'actual marker before identity bracket')
 g,raw,obj=tr.objects(repo,out);g.CLIPS=(STEM,);g.CASES={CASE}
 need(raw('toolchain.txt',1024).decode().splitlines()==d.SDK,'exact toolchain')
 summary=obj('summary.json',2<<20);st_raw=tr.exact(repo,tr.STRUCT,tr.PINS[tr.STRUCT]).decode();st_raw=tr.once(st_raw,"all(v=='DuoReaderUITests' for v in labels)","all(v=='RecorderTransportUITests' for v in labels)");st=tr.module(repo,tr.STRUCT,st_raw.encode());st.CASE=CASE;st.actual_tests(raw('native-tests.json',2<<20),summary,dict(udid=r['udid'],name=NAME))
 log=raw('run.log',8<<20);tr.invocation(log,dict(udid=r['udid']));marks=tr.marks(log);motions=tr.motion_events(raw('motion.jsonl',4096),marks)
 need(marks[0][1]<=start['epoch']<=start['seen']['epoch']<=a['epoch']<=marks[1][1]<=marks[-1][1]<=end['epoch']<=b['epoch']<=stop['epoch'],'exact actual released action interval')
 text=log.decode();bind=re.findall(r'^D09 DECODER_PREFLIGHT_OK (\{[^\n]+\})$',text,re.M);ran=re.findall(r'^D09 PREFLIGHT_DECODER_EXECUTED (\{[^\n]+\})$',text,re.M)
 need(len(bind)==len(ran)==1 and json.loads(bind[0])==json.loads(ran[0]) and text.index('D09 DECODER_PREFLIGHT_OK ')<text.index('TRANSPORT control-ready ')<text.index('TRANSPORT control-complete ')<text.index('D09 PREFLIGHT_DECODER_EXECUTED '),'exact native decoder order')
 binding=json.loads(bind[0]);need(set(binding)=={'source_sha256','toolchain_sha256','binary_sha256'} and binding['source_sha256']==tr.DEC_POST and binding['toolchain_sha256']==sha(raw('toolchain.txt',1024)) and re.fullmatch(r'[a-f0-9]{64}',binding['binary_sha256']),'exact native decoder binding')
 pins=obj('build-pins.json',4096);need(set(pins)=={'app','plugin','runner','plan'} and all(type(v) is str and re.fullmatch(r'[a-f0-9]{64}',v) for v in pins.values()),'exact synthetic build pins')
 p=out/ORIGINAL;table=g.raw_table.read(p);need(table['pixels']==d.PIXELS and table['codec'] in ('hvc1','hev1'),'exact raw HEVC')
 report['metrics'].update(motionSeconds=motions,rawCount=table['count'],rawUnique=len(set(table['compositionPTS'])),required=max(marks[-1][1]-marks[1][1],end['epoch']-a['epoch'])-2)
 pts=None
 try:pts=g.decoder_rows(raw('pts.txt',4<<20))[STEM];report['checks']['decoderRows']=True;report['metrics'].update(nativeCount=len(pts),span=pts[-1]-pts[0],maxGap=max(y-x for x,y in zip(pts,pts[1:])))
 except (ValueError,RuntimeError,OSError):report['checks']['decoderRows']=False
 try:need(pts is not None,'missing native PTS');g.raw_table.verify(p,pts,d.PIXELS,hevc=True);report['checks']['strictSamples']=True
 except (ValueError,RuntimeError,OSError):report['checks']['strictSamples']=False
 try:
  need(pts is not None and len(pts)>1 and -.01<=pts[0]<=1 and report['metrics']['required']<=pts[-1]-pts[0]<=stop['epoch']-cap['captureSpawn']['epoch']+5,'strict original action interval');report['checks']['strictSpan']=True
 except (ValueError,RuntimeError,OSError):report['checks']['strictSpan']=False
 need(d.stable_original(s,out)==r['original'],'unchanged original after decode/replay');report['metrics']['commandResultDuration']=json.loads(cap['json']['raw'])['result']['duration'];report['transport']='pass' if all(report['checks'].values()) else 'fail';return report

def evaluated(repo,ref,out):
 try:return analyze(repo,ref,out)
 except Exception as exc:
  d,tr,s=source(repo,ref);return dict(version=VERSION,kind=KIND,productAcceptance='not-evaluated',visualReview='not-evaluated',framebufferReadiness=False,fullStaticTailEvidence=False,transport='fail',stage='evidence-review-incomplete',error=type(exc).__name__,original=d.stable_original(s,out))
def run_native(repo,ref,work,xcodegen):
 repo=Path(repo).resolve();work=Path(work).absolute();d,tr,s=source(repo,ref);out=tr.stage(repo,work);mask=os.umask(0o077);cwd=os.getcwd();f=open(out/'run.log','xb');fds=[os.dup(1),os.dup(2)]
 try:
  os.dup2(f.fileno(),1);os.dup2(f.fileno(),2);os.chdir(work)
  need(sys.platform=='darwin' and os.uname().machine=='arm64' and os.environ.get('DEVELOPER_DIR')==d.DEVELOPER,'exact native arm64 host')
  tool=sp.check_output(['xcodebuild','-version'],timeout=20)+sp.check_output(['xcrun','--sdk','iphonesimulator','--show-sdk-version'],timeout=20);put(out,'toolchain.txt',tool);need(tool.decode().splitlines()==d.SDK,'exact native toolchain')
  h=tr.helper(repo);bound=work/'bound';bound.mkdir(mode=0o700);h.compile_decoder(work,bound)
  gen=Path(xcodegen).resolve();need(gen.is_file() and '2.46.0' in sp.check_output([str(gen),'--version'],timeout=15,text=True),'exact native generator');tr.owned([str(gen),'generate'],work,60)
  tr.owned(['xcodebuild','build-for-testing','-project','RecorderTransport.xcodeproj','-scheme','RecorderTransport','-configuration','Debug','-destination','generic/platform=iOS Simulator','-derivedDataPath','build','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-'],work,300)
  plans=list((work/'build/Build/Products').glob('*.xctestrun'));need(len(plans)==1 and plans[0].name=='RecorderTransport_iphonesimulator27.3-arm64.xctestrun','exact built plan');plan=plans[0];pins=tr.build_pins(work,plan);put(out,'build-pins.json',canon(pins))
  with (out/'device-ledger.jsonl').open('xb') as ledger:
   def emit(row):
    b=canon(row)+b'\n';need(ledger.tell()+len(b)<=CAPS['device-ledger.jsonl']-(128<<10),'bounded private device ledger');ledger.write(b);ledger.flush()
   driver=Driver(d,tr,s,work,out,plan,emit);driver.repo=repo
   r=d.plan(s,driver,True,out);ledger.write(canon({'phoneCapability':r})+b'\n');ledger.flush()
  put(out,'checks.json',canon(r))
  need(tr.build_pins(work,plan)==pins,'synthetic build pins changed')
  # Only after recorder and exact phone cleanup. No read or mutation of any
  # product original. If sample decoder fails retain original, diagnostic red.
  if r['cleanupConfirmed'] is True and r['original']['status']=='retained':h.decode_originals(work,bound)
 except Exception as exc:print('COREDEVICE MOTION LIFECYCLE ERROR',type(exc).__name__,flush=True)
 finally:
  sys.stdout.flush();sys.stderr.flush();os.dup2(fds[0],1);os.dup2(fds[1],2);[os.close(x) for x in fds];f.close();os.chdir(cwd);os.umask(mask)
 report=evaluated(repo,ref,out);put(out,'report.json',canon(report));return out,report
