"""One fresh blank ordinary simulator, strict primary identity, one capture capability only."""
import argparse,ast,hashlib,json,math,os,platform,re,selectors,signal,stat,subprocess as sp,tempfile,time,types
from pathlib import Path
FOLDER='ci/coredevice-phone-capability-draft';KIND='coredevice-phone-primary-capture-capability-v1';VERSION='COREDEVICE-PHONE-CAP-1';CASE='blank-owned-phone-primary-capability-only';SCOPE='blank-ordinary-phone-capability-only';STEM='01-coredevice-phone';ORIGINAL=STEM+'.mp4'
V2='ci/duo-coredevice-display-bracketed-v2-draft/diagnostic.py';V2_SHA='7b8c7443d7de52a9b8fa28236d2d946e6b5338c7dbc49725693271e3ffc8d77d'
V2_FREEZE='4cea0e6ed3ce29c52da06344fbae888441726473';V2_TREE='2dbe68af2276e328825a814b0ad7fe7e90799ad3'
HELP_ACT='988aa48ac6b5c6816d5d5c89118cef7ad328257a';HELP_TREE='72438c45ef76c08b77fa4d89682ff2d5b04259a1'
PHONE='ci/record_phone_layout.py';PHONE_SHA='66a413d0e0b65a325de999fe0141ba2761f73b2ab6d2d779657913bb662b97d9'
TABLE='ci/original_sample_table.py';TABLE_SHA='85973b387d204fa9d249b9e21c196408ed380f2fc5f0e203894bb757e32398d5'
BOUNDARY='ci/epub16-boundary-recovery-draft/capture.py';BOUNDARY_SHA='b85f478918d33d2093cd783e296c0a8d7e22691746c9b8439e87f0c9226dc9b4'
BASE_RECEIPT='ci/epub-targeted-boot-receipt-draft/receipt.py';BASE_RECEIPT_SHA='4f3cd1f2f0fafef3863c5d780db67e1d311487a19ffd2b61abea29011ec455a8'
NAME='CoreDevicePhoneCapability';TYPE='com.apple.CoreSimulator.SimDeviceType.iPhone-17';RUNTIME='com.apple.CoreSimulator.SimRuntime.iOS-27-3';MODEL='iPhone18,3';PIXELS=[1206,2622];SDK=['Xcode 27.3','Build version 27C47','27.3'];DEVELOPER='/Applications/Xcode_27.3.app/Contents/Developer'
CAPTURE=['xcrun','devicectl','device','capture','screenrecording'];DEV=['xcrun','devicectl','device','info'];SIM=['xcrun','simctl']
DURATION=15;COMMAND_TIMEOUT=35;HOST_TIMEOUT=45;MAX_PIPE=1<<20;MAX_RAW=1<<30
CAPS={'run.log':32<<20,'checks.json':64<<10,'toolchain.txt':1024,ORIGINAL:MAX_RAW}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n,h):
 p=repo/n;b=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(b)==h and b==git(repo,'show','HEAD:'+n),'exact source '+n);return b
def module(repo,n,h):
 raw=exact(repo,n,h);m=types.ModuleType('phone_cap_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def once(s,a,b):
 need(s.count(a)==1,'exact schema transform anchor');return s.replace(a,b)
def function(raw,name):
 text=raw.decode();nodes=[x for x in ast.parse(text).body if isinstance(x,ast.FunctionDef) and x.name==name];need(len(nodes)==1,'exact historical function');return ast.get_source_segment(text,nodes[0])
def source(repo,ref):
 repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref and re.fullmatch('[a-f0-9]{40}',ref),'exact checked-out source')
 for c,t in ((V2_FREEZE,V2_TREE),(HELP_ACT,HELP_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact historical source/actual tree');git(repo,'merge-base','--is-ancestor',c,ref)
 v=module(repo,V2,V2_SHA);need(exact(repo,V2,V2_SHA)==git(repo,'show',V2_FREEZE+':'+V2),'exact V2 schema freeze');old=v.load(repo,ref);m=old.modules(repo,ref)
 # Adopt same actual schema, only ordinary-phone properties are candidate
 # values from prior actual native phone inventory. Unknown phones fail closed.
 raw=exact(repo,V2,V2_SHA);s=function(raw,'details_evidence');s=once(s,"'iPhone Duo'","'iPhone 17'");s=once(s,"'iPhone19,4'","'iPhone18,3'")
 s2=function(raw,'display_evidence');s2=once(s2,'len(rows)==2','len(rows)==1');s2=once(s2,"for n in ('LCD','LCD-1')","for n in ('LCD',)")
 v.PANELS={'LCD':PIXELS};exec(compile(s+'\n'+s2,str(repo/V2),'exec'),v.__dict__)
 p=types.ModuleType('phone_panel');p.__dict__.update(re=re,require=need);exec(compile(function(exact(repo,PHONE,PHONE_SHA),'panel'),str(repo/PHONE),'exec'),p.__dict__)
 t=module(repo,TABLE,TABLE_SHA);b=module(repo,BOUNDARY,BOUNDARY_SHA);exact(repo,BASE_RECEIPT,BASE_RECEIPT_SHA)
 return types.SimpleNamespace(v=v,old=old,m=m,panel=p.panel,table=t,boundary=b)
def help_ok(raw):
 need(type(raw) is str,'actual help text')
 usage=[l.strip() for l in raw.splitlines() if re.match(r'^\s*USAGE:',l)]
 need(len(usage)==1 and re.match(r'^USAGE:\s+devicectl\s+device\s+capture\s+screenrecording(?:\s|$)',usage[0]),'exact leaf help')
 for flag in ('--device','--display-unique-id','--destination','--codec','--mask-policy','--duration','--timeout','--json-output','--no-wake-display'):
  need(re.search(r'(?<![\w-])'+re.escape(flag)+r'(?![\w-])',raw),'observed required option missing')
 # Reconfirm actual installed seconds/MP4/codec/primary-only vocabulary;
 # this does not infer start event, exact flags from unknown help, or support.
 for pattern in (r'--duration\s+<seconds>',r'--timeout\s+<seconds>',r'\bMP4\b',r'\bhevc\b',r'\bignored\b',r'\bprimary\b'):
  need(re.search(pattern,raw,re.I),'required actual leaf vocabulary absent')
def capture_argv(uid,display,dest,result):
 return CAPTURE+['--device',uid,'--display-unique-id',display,'--destination',str(dest),'--codec','hevc','--mask-policy','ignored','--duration',str(DURATION),'--timeout',str(COMMAND_TIMEOUT),'--json-output',str(result),'--no-wake-display']
def base(host):
 return dict(version=VERSION,kind=KIND,case=CASE,scope=SCOPE,productAcceptance='not-evaluated',visualReview='not-evaluated',syntheticMotionEvidence=False,fullStaticTailEvidence=False,capabilityPass=False,physicalDeviceEvidence=False,dualDisplayEvidence=False,nativeHingeVerified=False,hostAccepted=host,stage='preflight',blocker=None,creationAttempted=False,deviceCreated=False,bootAttempted=False,recordingAttempted=False,readinessEstablished=False,cleanupConfirmed=None,detailsBefore=None,displayBefore=None,detailsAfter=None,displayAfter=None,original=None)
def bracket(s,driver,uid,phase,report):
 report['stage']=phase+'-native-panel';native=s.old.outcome(driver.command(phase+'-native-panel',SIM+['io',uid,'enumerate'],30));need(native.returncode==0,'actual native display query')
 n,size=s.panel(native.stdout);need(size==PIXELS,'exact native ordinary phone geometry')
 # Both returned detail identities independently bind the same explicit
 # target around a non-self-identifying CoreDevice display JSON response.
 report['stage']=phase+'-details';a=driver.query(phase+'-details','details',uid,30);state,first=s.v.details_evidence(a,uid,NAME);need(state=='same-returned-simulated-uuid','unknown/mismatched actual phone details')
 report['stage']=phase+'-displays';b=driver.query(phase+'-displays','displays',uid,30);state,display=s.v.display_evidence(b);need(display is not None and state=='observed-v6-699.4-integrated-displays','unknown actual phone display schema')
 p=display['panels'][0];need(p['name']=='LCD' and p['displayId']==int(n) and p['primary'] is True and p['backlightState']=='activeOn' and display['backlightState']=='activeOn' and p['currentOrientation']=='rot0','exact one active native primary candidate')
 raw=s.v.envelope(b,'displays')['displays'][0];unique=s.v.canonical_uuid(raw['uniqueId']);need(sha(unique.encode())==p['uniqueIdSHA256'],'actual returned primary ID')
 report['stage']=phase+'-details-after';c=driver.query(phase+'-details-after','details',uid,30);state,last=s.v.details_evidence(c,uid,NAME);need(state=='same-returned-simulated-uuid' and first==last,'independent same-phone details bracket')
 times=[s.v.timing_observation(q) for q in (a,b,c)]
 need(all(times[i]['hostEndMonotonic']<=times[i+1]['hostStartMonotonic'] and times[i]['hostEndEpoch']<=times[i+1]['hostStartEpoch'] for i in (0,1)),'exact ordered actual identity bracket clocks')
 return first,display,unique,times
def stable_original(s,out):
 p=out/ORIGINAL;d=dict(status='unavailable',reason='absent',raw=None,table=None)
 if not os.path.lexists(p):return d
 try:
  st=p.lstat()
  if p.resolve()!=p or not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_uid!=os.geteuid():d['reason']='unsafe';return d
  if not 0<st.st_size<=MAX_RAW:d['reason']='size-limit';return d
  if st.st_mode&0o077:d['reason']='non-private';return d
  d.update(status='retained',reason=None,raw=s.boundary.stable_file(out,ORIGINAL,MAX_RAW))
  try:
   x=s.table.read(p);pts=x['compositionPTS'];n=x['count'];d['table']=dict(codec=x['codec'],pixels=x['pixels'],timescale=x['timescale'],count=n,unique=len(set(pts)),span=(max(pts)-min(pts))/x['timescale'],nativeDecode='not-run',strictInterval='not-evaluated')
  except Exception:d['table']=None
  need(s.boundary.stable_file(out,ORIGINAL,MAX_RAW)==d['raw'],'original changed during review');return d
 except Exception:return dict(status='unavailable',reason='unstable-or-unreadable',raw=None,table=None)
def plan(s,driver,host,out,original_observer=stable_original):
 r=base(host);uid=None
 def cmd(label,argv,timeout):
  r['stage']=label;p=s.old.outcome(driver.command(label,argv,timeout));need(p.returncode==0,label+' failed');return p.stdout
 def js(label,argv,timeout):return s.old.obj(cmd(label,argv,timeout))
 try:
  need(host,'exact native arm64 host/toolchain')
  x=cmd('xcode',['xcodebuild','-version'],20);y=cmd('sdk',['xcrun','--sdk','iphonesimulator','--show-sdk-version'],20);need(x.strip().splitlines()+y.strip().splitlines()==SDK,'exact installed Xcode/SDK')
  help_ok(cmd('recorder-help',CAPTURE+['--help'],20))
  for leaf in ('details','displays'):s.old.help_ok(cmd(leaf+'-help',DEV+[leaf,'--help'],20),leaf)
  runtime=js('runtimes',SIM+['list','runtimes','-j'],45);need(s.m.rt.runtime_state(runtime)=='ready','exact installed runtime required; no download')
  types=js('types',SIM+['list','devicetypes','-j'],45)['devicetypes'];need(type(types) is list and all(type(t) is dict and type(t.get('identifier')) is str for t in types) and len({t['identifier'] for t in types})==len(types) and sum(t['identifier']==TYPE and t.get('name')=='iPhone 17' for t in types)==1,'exact unique ordinary phone type')
  old=s.m.hard.strict_inventory(js('before-create',SIM+['list','devices','-j'],45));need(all(row.get('name')!=NAME for _,row in old.values()),'dedicated name already exists')
  r['creationAttempted']=True;raw=cmd('create',SIM+['create',NAME,TYPE,RUNTIME],45).strip();need(s.v.UUID_RE.fullmatch(raw) and s.m.clean.identity(raw) not in old,'exact new owned UUID')
  uid=s.m.clean.identity(raw).upper();r.update(udid=uid,deviceCreated=True,bootAttempted=True)
  cmd('boot',SIM+['boot',uid],90);cmd('bootstatus',SIM+['bootstatus',uid,'-b'],180)
  dev=s.m.hard.strict_inventory(js('after-boot',SIM+['list','devices','-j'],60));rt,row=dev[s.m.clean.identity(uid)];need(rt==RUNTIME and row.get('name')==NAME and row.get('state')=='Booted' and row.get('deviceTypeIdentifier')==TYPE and row.get('isAvailable') is True,'exact owned booted phone')
  need(cmd('model',SIM+['getenv',uid,'SIMULATOR_MODEL_IDENTIFIER'],45).strip()==MODEL and cmd('runtime-version',SIM+['getenv',uid,'SIMULATOR_RUNTIME_VERSION'],45).strip()=='27.3','exact owned native phone/runtime')
  a,b,primary,times=bracket(s,driver,uid,'before',r);r.update(detailsBefore=a,displayBefore=b,beforeTimings=times)
  r['stage']='capture';r['recordingAttempted']=True;record=driver.capture(uid,primary)
  r['capture']={k:record[k] for k in ('status','code','spawnPid','hostStart','hostEnd','ownedGroupAbsent','readinessEstablished','termination','jsonState')}
  r['capture']['jsonSHA256']=record['json']['sha256'] if record['json'] else None
  need(times[-1]['hostEndMonotonic']<=record['hostStart']['monotonic'] and times[-1]['hostEndEpoch']<=record['hostStart']['epoch'],'capture after actual primary bracket')
  # Only a normal automatic return and absent owned group admits the
  # post-capture bracket. No live readiness established or ACK sent.
  need(record['status']=='returned' and record['code']==0 and record['ownedGroupAbsent'] is True,'actual capture command not normally complete')
  ca,cb,cp,atimes=bracket(s,driver,uid,'after',r);r.update(detailsAfter=ca,displayAfter=cb,afterTimings=atimes)
  need(record['hostEnd']['monotonic']<=atimes[0]['hostStartMonotonic'] and record['hostEnd']['epoch']<=atimes[0]['hostStartEpoch'],'post-capture bracket after actual recorder exit')
  need(ca==a and cp==primary and cb['panels']==b['panels'],'same primary and device after capture')
  r['stage']='capture-returned-review-required'
 except Exception as exc:r['blocker']=type(exc).__name__
 finally:
  if uid is not None:
   try:r['cleanupReport']=driver.cleanup(uid);r['cleanupConfirmed']=canon(r['cleanupReport'])==canon(s.old.STRICT)
   except Exception:r['cleanupConfirmed']=False
  elif r['creationAttempted']:r['cleanupConfirmed']=False
  r['original']=original_observer(s,out)
 return r
def clock_pair():return dict(epoch=time.time(),monotonic=time.monotonic())
def group_absent(pid):
 try:os.killpg(pid,0);return False
 except ProcessLookupError:return True
 except PermissionError:return False
def capture_process(argv):
 start=clock_pair();p=None;buf=[bytearray(),bytearray()];row=dict(status='command-error',code=None,stdout='',stderr='',spawnPid=None,hostStart=start,hostEnd=None,ownedGroupAbsent=False,readinessEstablished=False,termination='not-spawned')
 deadline=time.monotonic()+HOST_TIMEOUT
 try:
  p=sp.Popen(argv,stdout=sp.PIPE,stderr=sp.PIPE,start_new_session=True);row.update(spawnPid=p.pid,termination='normal-auto-stop')
  with selectors.DefaultSelector() as sel:
   for i,f in enumerate((p.stdout,p.stderr)):sel.register(f,selectors.EVENT_READ,i)
   while sel.get_map():
    left=deadline-time.monotonic()
    if left<=0:raise sp.TimeoutExpired(argv,HOST_TIMEOUT)
    for key,_ in sel.select(left):
     b=os.read(key.fileobj.fileno(),min(65536,MAX_PIPE+1-len(buf[key.data])))
     if not b:sel.unregister(key.fileobj);continue
     buf[key.data].extend(b);need(len(buf[key.data])<=MAX_PIPE,'bounded actual recorder output')
  row['code']=p.wait(timeout=max(.001,deadline-time.monotonic()));row['status']='returned'
 except Exception as exc:
  row['termination']='bounded-error-'+type(exc).__name__
  if p is not None and p.poll() is None:
   try:
    if os.getpgid(p.pid)==p.pid:os.killpg(p.pid,signal.SIGKILL)
   except ProcessLookupError:pass
   try:p.wait(timeout=4)
   except sp.TimeoutExpired:pass
 finally:
  if p is not None:
   row['ownedGroupAbsent']=p.poll() is not None and group_absent(p.pid)
   p.stdout.close();p.stderr.close()
  try:
   need(all(len(b)<=MAX_PIPE for b in buf),'capture output limit')
   row['stdout']=bytes(buf[0]).decode('utf8','strict');row['stderr']=bytes(buf[1]).decode('utf8','strict')
  except (UnicodeError,ValueError):row['stdout']=row['stderr']='';row['status']='command-error';row['code']=None;row['termination']='bounded-error-OutputUnavailable'
  row['hostEnd']=clock_pair()
 return row
def capture_row(row,uid,primary):
 need(type(row) is dict and set(row)=={'label','argv','status','code','stdout','stderr','spawnPid','hostStart','hostEnd','ownedGroupAbsent','readinessEstablished','termination','jsonState','json'},'exact capture row shape')
 a=row['argv'];need(type(a) is list and len(a)==len(capture_argv(uid,primary,'x','y')),'capture argv length')
 dest=Path(a[a.index('--destination')+1]);result=Path(a[a.index('--json-output')+1]);need(dest.is_absolute() and dest.name==ORIGINAL and dest.parent.name=='citation-proof' and result.is_absolute() and result.name=='output.json' and re.fullmatch(r'coredevice-phone-capture-[A-Za-z0-9_]+',result.parent.name) and dest!=result and '..' not in dest.parts and '..' not in result.parts,'exact private output paths')
 need(a==capture_argv(uid,primary,dest,result) and row['label']=='capture' and row['readinessEstablished'] is False and type(row['ownedGroupAbsent']) is bool,'exact single capability command/no ready')
 need(row['status'] in ('returned','command-error') and (type(row['code']) is int if row['status']=='returned' else row['code'] is None) and (row['spawnPid'] is None or type(row['spawnPid']) is int and row['spawnPid']>0),'actual capture process result')
 need(not row['ownedGroupAbsent'] or row['spawnPid'] is not None,'owned process absent without spawn')
 for k in ('stdout','stderr'):need(type(row[k]) is str and len(row[k].encode())<=MAX_PIPE,'bounded private capture log')
 for k in ('hostStart','hostEnd'):
  x=row[k];need(type(x) is dict and set(x)=={'epoch','monotonic'} and all(type(v) in (int,float) and math.isfinite(v) and v>=0 for v in x.values()),'actual capture clocks')
 need(row['hostEnd']['epoch']>=row['hostStart']['epoch'] and 0<=row['hostEnd']['monotonic']-row['hostStart']['monotonic']<=HOST_TIMEOUT+6,'bounded capture life')
 need(type(row['termination']) is str and re.fullmatch(r'normal-auto-stop|not-spawned|bounded-error-[A-Za-z_][A-Za-z0-9_]*',row['termination']),'actual termination type')
 if row['status']=='returned':need(row['spawnPid'] is not None and row['termination']=='normal-auto-stop','returned without actual auto-stop')
 need(row['jsonState'] in ('absent','invalid','observed'),'actual result JSON state')
 if row['jsonState']=='observed':
  j=row['json'];need(type(j) is dict and set(j)=={'raw','bytes','sha256'} and type(j['raw']) is str and type(j['bytes']) is int and 0<j['bytes']<=2<<20 and len(j['raw'].encode())==j['bytes'] and sha(j['raw'].encode())==j['sha256'],'exact returned private JSON')
 else:need(row['json'] is None,'unavailable result JSON no bytes')
class Actual:
 def __init__(self,s,out,emit):self.s=s;self.out=out;self.emit=emit;self.old=s.old.Actual(s.m,out,emit)
 def command(self,*a):return self.old.command(*a)
 def query(self,label,leaf,uid,timeout):
  with tempfile.TemporaryDirectory(prefix='coredevice-phone-'+leaf+'-',dir=self.out.parent) as d:
   p=Path(d).resolve()/'output.json';return self.old.exchange('coredevice-'+label,DEV+[leaf,'--device',uid,'--json-output',str(p)],timeout,p)
 def capture(self,uid,primary):
  dest=self.out/ORIGINAL;need(not os.path.lexists(dest),'fresh original destination')
  with tempfile.TemporaryDirectory(prefix='coredevice-phone-capture-',dir=self.out.parent) as d:
   result=Path(d).resolve()/'output.json';a=capture_argv(uid,primary,dest,result);row=capture_process(a);row.update(label='capture',argv=a,jsonState='absent',json=None)
   if os.path.lexists(result):
    try:
     raw=self.s.m.probe.read_output_file(result);row.update(jsonState='observed',json=dict(raw=raw,bytes=len(raw.encode()),sha256=sha(raw.encode())))
    except Exception:row['jsonState']='invalid'
   if row['ownedGroupAbsent'] and os.path.lexists(dest):
    try:self.s.boundary.stable_file(self.out,ORIGINAL,MAX_RAW,normalize=True)
    except Exception:pass
   capture_row(row,uid,primary);self.emit(row);return row
 def cleanup(self,uid):return self.old.cleanup(uid)
class Replay:
 def __init__(self,s,rows,r):self.s=s;self.rows=rows;self.r=r;self.i=0;self.paths=set()
 def take(self):
  need(self.i<len(self.rows),'missing actual command row');r=self.rows[self.i];self.i+=1;return r
 def command(self,label,argv,timeout):
  r=self.take();self.s.old.valid_row(r);need((r['label'],r['argv'],r['timeoutSeconds'])==(label,argv,timeout),'exact replay command');return r
 def query(self,label,leaf,uid,timeout):
  r=self.take();self.s.old.valid_row(r,True);a=r['argv'];need(r['label']=='coredevice-'+label and r['timeoutSeconds']==timeout and a[:-1]==DEV+[leaf,'--device',uid,'--json-output'],'exact replay same-device query')
  p=Path(a[-1]);need(p.is_absolute() and p.name=='output.json' and re.fullmatch('coredevice-phone-'+leaf+'-[A-Za-z0-9_]+',p.parent.name) and str(p) not in self.paths,'exact fresh query output');self.paths.add(str(p));return r
 def capture(self,uid,primary):r=self.take();capture_row(r,uid,primary);return r
 def cleanup(self,uid):
  need(uid==self.r.get('udid') and self.r.get('deviceCreated') is True,'exact owned cleanup replay')
  if 'cleanupReport' not in self.r:raise RuntimeError('cleanup unconfirmed')
  c=self.r['cleanupReport'];need(type(c) is dict and set(c)==set(self.s.old.STRICT),'cleanup report shape');return c
def run(repo,ref,out):
 s=source(repo,ref);out=Path(out).absolute();need(out.parent.resolve()==out.parent and out.name=='citation-proof' and not os.path.lexists(out),'fresh private output');out.mkdir(mode=0o700)
 host=platform.system()=='Darwin' and platform.machine()=='arm64' and os.environ.get('DEVELOPER_DIR')==DEVELOPER
 rows=[]
 with (out/'run.log').open('xb') as f:
  def emit(r):b=canon(r)+b'\n';need(f.tell()+len(b)<=CAPS['run.log']-(128<<10),'bounded actual ledger');f.write(b);f.flush();rows.append(r)
  r=plan(s,Actual(s,out,emit),host,out);f.write(canon({'phoneCapability':r})+b'\n');f.flush()
 s.old.put(out,'checks.json',canon(r))
 if s.old.toolchain(rows):s.old.put(out,'toolchain.txt',('\n'.join(SDK)+'\n').encode())
 return r
def replay(repo,ref,out):
 s=source(repo,ref);r=s.old.obj(s.old.read(out,'checks.json',CAPS['checks.json']));rows=[s.old.obj(x) for x in s.old.read(out,'run.log',CAPS['run.log']).splitlines()];need(rows and rows[-1]=={'phoneCapability':r} and type(r.get('hostAccepted')) is bool,'actual report/log')
 actual=stable_original(s,out);reported=r['original'];need(type(reported) is dict and set(reported)=={'status','reason','raw','table'},'exact original observation')
 if reported['status']=='retained':need(actual==reported,'retained original raw observation replay')
 else:need(reported['status']=='unavailable' and reported['reason'] in ('absent','unsafe','size-limit','non-private','unstable-or-unreadable') and reported['raw'] is None and reported['table'] is None and not os.path.lexists(out/ORIGINAL),'explicit unavailable original; reason is sender observation only')
 driver=Replay(s,rows[:-1],r);expected=plan(s,driver,r['hostAccepted'],out,lambda *_:reported);need(driver.i==len(rows)-1 and canon(r)==canon(expected),'exact independent lifecycle replay')
 tool=s.old.read(out,'toolchain.txt',1024) if (out/'toolchain.txt').exists() else None;need(tool==('\n'.join(SDK)+'\n').encode() if s.old.toolchain(rows[:-1]) else tool is None,'exact toolchain')
 return dict(kind=KIND,classification='cleanup-unconfirmed-no-capability-proof' if r['deviceCreated'] and r['cleanupConfirmed'] is not True else r['stage'],recordingAttempted=r['recordingAttempted'],original=r['original'],readinessEstablished=False,capabilityPass=False,productAcceptance='not-evaluated')
