"""Dormant owned Duo CoreDevice details/display JSON discovery; fail-only."""
import argparse,hashlib,json,math,os,platform,re,stat,subprocess as sp,tempfile,types
from pathlib import Path
FREEZE='46f06e5fd588c8d586022578e043bd2991af0885';TREE='d073df433224ff02cc06beafd9a037ba6c496abb'
OLD_ACT='b405274151e4feedc1422c8e2b6cad46767952de';OLD_TREE='fb3c6522f9fcbc2ba2ea878451ca36682c76a3ec'
HARD='ci/duo-devicectl-cap-hardened-draft/host_hardened.py';PROBE='ci/duo-devicectl-cap-probe-draft/probe.py';CLEAN='ci/exact-uuid-cleanup-v2-draft/cleanup.py'
RT_SOURCE='ci/duo-pose-runtime-install-draft/run.py';AFTER='ci/duo-pose-afterboot-retry-draft/run.py'
PINS={HARD:'565371bceef0c7fea5d38186c56c93fd9baa651b2340b65ace880cc1e62f43bd',PROBE:'c70e70dcb4bdb7a7d79af56cf79ebb4ef83625ac4c73b1855c8966572e475e89',CLEAN:'1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f',RT_SOURCE:'d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649',AFTER:'9adc991d3d3691675c7815f69a936ec899c5d732b556507b3ebb4730c42e311b'}
KIND='duo-coredevice-display-readonly-v1';NAME='DuoCoreDeviceDisplayReadonly'
SIM=['xcrun','simctl'];DEV=['xcrun','devicectl','device','info']
RUNTIME='com.apple.CoreSimulator.SimRuntime.iOS-27-3';TYPE='com.apple.CoreSimulator.SimDeviceType.iPhone-Duo'
SDK=['Xcode 27.3','Build version 27C47','27.3'];DEVELOPER='/Applications/Xcode_27.3.app/Contents/Developer'
STRICT={'steps':{'shutdown':'ok','delete':'ok','cleanupVerify':'ok'},'observations':{'cleanupVerify':'absent'},'shutdownConfirmed':True,'deleteConfirmed':True,'shutdownStateObserved':False,'cleanupAbsenceConfirmed':True,'cleanupConfirmed':True}
CAPS={'run.log':32<<20,'checks.json':64<<10,'toolchain.txt':1024}
D09={'01-export.mp4','02-import.mp4','run.log','toolchain.txt','phone.json','displays.txt','clips.jsonl','checks.json','summary.json','pts.txt'}
MAX_JSON=2<<20;MAX_PIPE=1<<20
UUID_RE=re.compile(r'[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}')
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def pairs(rows):
 out={}
 for k,v in rows:need(k not in out,'duplicate JSON key');out[k]=v
 return out
def obj(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,n):
 p=repo/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==PINS[n] and raw==git(repo,'show',ref+':'+n)==git(repo,'show',FREEZE+':'+n),'exact previous source '+n)
 if n in (HARD,PROBE,CLEAN):need(raw==git(repo,'show',OLD_ACT+':'+n),'exact actual historical stage0 source')
 return raw
def modules(repo,ref):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',ref) and git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact checked-out source')
 for c,t in ((FREEZE,TREE),(OLD_ACT,OLD_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact source history');git(repo,'merge-base','--is-ancestor',c,ref)
 m={}
 for k,n in (('hard',HARD),('probe',PROBE),('clean',CLEAN),('rt',RT_SOURCE),('after',AFTER)):
  raw=exact(repo,ref,n);v=types.ModuleType('coredevice_display_'+k);v.__file__=str(repo/n);exec(compile(raw,v.__file__,'exec'),v.__dict__);m[k]=v
 m['strict_run']=m['after'].strict_bounded(exact(repo,ref,CLEAN))
 return types.SimpleNamespace(**m)
def help_ok(raw,leaf):
 # Exact leaf usage and actual installed options, no parent help or recorder flag.
 need(leaf in ('details','displays') and type(raw) is str,'exact info leaf')
 usage=[l.strip() for l in raw.splitlines() if re.match(r'^\s*USAGE:',l)]
 selector='--device <uuid|ecid|serial_number|udid|name|dns_name>'
 expected='USAGE: devicectl device info '+leaf+' '+selector
 need(len(usage)==1 and usage[0].startswith(expected+' ') and '[--json-output <path>]' in usage[0],'installed exact info leaf usage absent')
 need(re.search(r'(?m)^\s*-d, --device\s+<uuid\|ecid\|serial_number\|udid\|name\|dns_name>',raw) and re.search(r'(?m)^\s*-j, --json-output\s+<path>',raw),'installed exact leaf options absent')
def identity(m,raw,leaf,uid):
 # Deliberately recognize one conservative explicit returned-result shape.
 # No actual schema observed yet, no alias/recursive traversal, no input echo.
 # Unknown structure is retained for schema review, NOT accepted.
 try:value=obj(raw)
 except (ValueError,RuntimeError,TypeError):return 'unknown-schema'
 if type(value) is not dict or type(value.get('info')) is not dict or type(value.get('result')) is not dict:return 'unknown-schema'
 info=value['info'];result=value['result']
 if info.get('outcome')!='success' or info.get('commandType')!='devicectl.device.info.'+leaf:return 'unknown-schema'
 ident=result.get('identifier')
 if type(ident) is not str or not UUID_RE.fullmatch(ident):return 'unknown-schema'
 if m.clean.identity(ident)!=m.clean.identity(uid):return 'different-returned-identity'
 # A direct additional identity field cannot contradict the explicit
 # identifier. Do not interpret nested hardware IDs or echoed CLI inputs.
 for k in ('udid','deviceIdentifier'):
  if k in result:
   v=result[k]
   if type(v) is not str or not UUID_RE.fullmatch(v):return 'unknown-schema'
   if m.clean.identity(v)!=m.clean.identity(uid):return 'different-returned-identity'
 return 'same-returned-uuid'
def boot_identity(m,raw,uid):
 rows=m.hard.strict_inventory(obj(raw));key=m.clean.identity(uid);need(key in rows,'owned fresh UUID missing')
 rt,row=rows[key]
 need(rt==RUNTIME and row.get('name')==NAME and row.get('deviceTypeIdentifier')==TYPE and row.get('isAvailable') is True and row.get('state')=='Booted','exact owned booted Duo identity')
 path=row.get('dataPath');need(type(path) is str and path.startswith('/') and path.endswith('/Devices/'+uid+'/data'),'exact native owned data path')
 return row
def base(host):
 return dict(kind=KIND,deviceScope='fresh-disposable-simulator-only',physicalDeviceEvidence=False,recordingAttempted=False,nativeHingeVerified=False,fullEvidencePass=False,productEvidence=False,mappingObserved=False,capabilityPass=False,hostAccepted=host,stage='preflight',blocker=None,creationAttempted=False,deviceCreated=False,bootAttempted=False,cleanupConfirmed=None,detailsIdentity='not-issued',displaysIdentity='not-issued',runtimeInitialStatus='unknown',runtimePostStatus='unknown',runtimeReady=False,runtimeInstallAttempted=False,afterBootInventoryAttempts=0,afterBootInventoryRetryAttempted=False,afterBootInventoryTimeouts=[],afterBootInventoryReady=False)
def valid_row(row,query=False):
 fields={'label','argv','timeoutSeconds','status','code','stdout','stderr','jsonState','json'}
 need(type(row) is dict and set(row)==fields and type(row['label']) is str and type(row['argv']) is list and all(type(a) is str for a in row['argv']) and type(row['timeoutSeconds']) is int and 0<row['timeoutSeconds']<=540,'exact bounded command row')
 need(row['status'] in ('returned','timeout-owned-child-exited','command-error') and type(row['stdout']) is type(row['stderr']) is str and max(len(row['stdout'].encode()),len(row['stderr'].encode()))<=MAX_PIPE,'bounded actual command output')
 if row['status']=='returned':need(type(row['code']) is int and -255<=row['code']<=255,'actual command status')
 else:need(row['code'] is None and row['stdout']==row['stderr']=='','failed command cannot claim result')
 if not query:need(row['jsonState']=='not-requested' and row['json'] is None,'unexpected CoreDevice file')
 else:
  need(row['jsonState'] in ('absent','invalid','observed'),'exact CoreDevice JSON file outcome')
  if row['jsonState']=='observed':
   j=row['json'];need(type(j) is dict and set(j)=={'raw','bytes','sha256'} and type(j['raw']) is str and type(j['bytes']) is int and 0<j['bytes']<=MAX_JSON and len(j['raw'].encode())==j['bytes'] and sha(j['raw'].encode())==j['sha256'],'bounded exact raw returned file')
  else:need(row['json'] is None,'unavailable CoreDevice file has no raw')
def outcome(row):
 if row['status']=='timeout-owned-child-exited':raise sp.TimeoutExpired(row['argv'],row['timeoutSeconds'])
 need(row['status']=='returned','owned command returned no outcome')
 return sp.CompletedProcess(row['argv'],row['code'],row['stdout'],row['stderr'])
def plan(m,driver,host):
 report=base(host);uid=None
 def cmd(label,argv,timeout):
  report['stage']=label;row=driver.command(label,argv,timeout);p=outcome(row);need(p.returncode==0,label+' failed');return p.stdout
 def jsoncmd(label,argv,timeout):return obj(cmd(label,argv,timeout))
 try:
  need(host,'exact native arm64 host/toolchain path')
  x=cmd('xcode',['xcodebuild','-version'],20);s=cmd('sdk',['xcrun','--sdk','iphonesimulator','--show-sdk-version'],20);need(x.strip().splitlines()+s.strip().splitlines()==SDK,'exact installed toolchain')
  for leaf in ('details','displays'):
   raw=cmd(leaf+'-help',DEV+[leaf,'--help'],20);help_ok(raw,leaf)
  # Original actually observed conditional exact Apple runtime download,
  # never substitute another runtime or install Metal.
  m.rt.ensure_runtime(cmd,jsoncmd,report)
  types=jsoncmd('device-types',SIM+['list','devicetypes','-j'],45)['devicetypes']
  need(type(types) is list and all(type(r) is dict and type(r.get('identifier')) is str and bool(r['identifier']) for r in types),'complete device type list')
  need(len({r['identifier'] for r in types})==len(types) and len([r for r in types if r.get('identifier')==TYPE and r.get('name')=='iPhone Duo'])==1,'exact installed Duo device type')
  before=m.hard.strict_inventory(jsoncmd('before-create',SIM+['list','devices','-j'],45));need(all(row.get('name')!=NAME for _,row in before.values()),'fresh dedicated name collision')
  report['creationAttempted']=True
  raw=cmd('create',SIM+['create',NAME,TYPE,RUNTIME],45).strip()
  need(UUID_RE.fullmatch(raw) and m.clean.identity(raw) not in before,'create returned unowned/preexisting UUID')
  uid=m.clean.identity(raw).upper();report.update(deviceCreated=True,udid=uid,bootAttempted=True)
  cmd('boot',SIM+['boot',uid],90);cmd('bootstatus',SIM+['bootstatus',uid,'-b'],180)
  # Same exact afterboot complete inventory gate and sole confirmed timeout
  # retry previously exercised on this SDK, not a new broad command retry.
  report['stage']='after-boot'
  def inventory_run(argv,timeout,**kw):return outcome(driver.command('after-boot',argv,timeout))
  raw=m.after.afterboot(m.clean,inventory_run,lambda _:None,report)
  boot_identity(m,raw,uid);report['afterBootInventoryReady']=True
  need(cmd('model',SIM+['getenv',uid,'SIMULATOR_MODEL_IDENTIFIER'],45).strip()=='iPhone19,4','exact booted model')
  need(cmd('runtime-version',SIM+['getenv',uid,'SIMULATOR_RUNTIME_VERSION'],45).strip()=='27.3','exact booted SDK runtime')
  for leaf in ('details','displays'):
   report['stage']='coredevice-'+leaf
   row=driver.query(leaf,uid,30)
   p=outcome(row)
   # Even a nonzero result can leave a useful private error JSON. Never
   # use it for identity or advance to another target.
   if p.returncode!=0:
    report[leaf+'Identity']='command-failed';report['stage']=leaf+'-command-failed';break
   if row['jsonState']!='observed':
    report[leaf+'Identity']='json-unavailable';report['stage']=leaf+'-json-unavailable';break
   state=identity(m,row['json']['raw'],leaf,uid);report[leaf+'Identity']=state
   if state!='same-returned-uuid':
    report['stage']=leaf+'-schema-review-required' if state=='unknown-schema' else leaf+'-identity-mismatch';break
   if leaf=='displays':report['stage']='same-device-json-observed-schema-review-required'
 except Exception as exc:
  report['blocker']=type(exc).__name__
 finally:
  if uid is not None:
   try:
    clean=driver.cleanup(uid);report['cleanupReport']=clean;report['cleanupConfirmed']=canon(clean)==canon(STRICT)
   except Exception:
    report['cleanupConfirmed']=False;report['cleanupError']='cleanup-unconfirmed'
  elif report['creationAttempted']:report['cleanupConfirmed']=False
 return report
class Actual:
 def __init__(self,m,out,emit):self.m=m;self.out=out;self.emit=emit
 def exchange(self,label,argv,timeout,path=None):
  row=dict(label=label,argv=list(argv),timeoutSeconds=timeout,status='command-error',code=None,stdout='',stderr='',jsonState='not-requested' if path is None else 'absent',json=None)
  try:
   p=self.m.strict_run(argv,timeout=timeout,check=False,capture_output=True,text=True)
   a,b=self.m.clean.decode(p.stdout),self.m.clean.decode(p.stderr);row.update(status='returned',code=p.returncode,stdout=a,stderr=b)
  except sp.TimeoutExpired:
   # Existing strict collector only returns TimeoutExpired after owned child exit.
   row['status']='timeout-owned-child-exited'
  except Exception:pass
  if path is not None:
   try:
    entries=list(path.parent.iterdir())
    if entries:
     need(entries==[path],'exact CoreDevice JSON output route');raw=self.m.probe.read_output_file(path)
     row.update(jsonState='observed',json=dict(raw=raw,bytes=len(raw.encode()),sha256=sha(raw.encode())))
   except Exception:row.update(jsonState='invalid',json=None)
  valid_row(row,path is not None);self.emit(row);return row
 def command(self,label,argv,timeout):return self.exchange(label,argv,timeout)
 def query(self,leaf,uid,timeout):
  # Explicit actual created UUID. No CoreDevice enumeration or physical fallback.
  with tempfile.TemporaryDirectory(prefix='duo-coredevice-'+leaf+'-',dir=self.out.parent) as tmp:
   directory=Path(tmp).resolve();need(directory.is_dir() and not any(directory.iterdir()),'fresh private CoreDevice JSON directory');path=directory/'output.json'
   return self.exchange('coredevice-'+leaf,DEV+[leaf,'--device',uid,'--json-output',str(path)],timeout,path)
 def cleanup(self,uid):return self.m.clean.cleanup(uid)
class Replay:
 def __init__(self,rows,report):self.rows=rows;self.report=report;self.i=0;self.paths=[]
 def command(self,label,argv,timeout):
  need(self.i<len(self.rows),'missing actual command row');row=self.rows[self.i];valid_row(row);need((row['label'],row['argv'],row['timeoutSeconds'])==(label,argv,timeout),'exact actual command order/argv/timeout');self.i+=1;return row
 def query(self,leaf,uid,timeout):
  need(self.i<len(self.rows),'missing exact actual CoreDevice query');row=self.rows[self.i];valid_row(row,True)
  args=row['argv'];need(len(args)==9 and args[:-1]==DEV+[leaf,'--device',uid,'--json-output'] and row['label']=='coredevice-'+leaf and row['timeoutSeconds']==timeout,'exact read-only owned UUID CoreDevice command')
  p=Path(args[-1]);need(p.is_absolute() and str(p)==args[-1] and '..' not in p.parts and '\n' not in args[-1] and '\r' not in args[-1] and p.name=='output.json' and re.fullmatch('duo-coredevice-'+leaf+'-[A-Za-z0-9_]+',p.parent.name) and p not in self.paths,'exact distinct private JSON destination');self.paths.append(p);self.i+=1;return row
 def cleanup(self,uid):
  need(uid==self.report.get('udid') and self.report.get('deviceCreated') is True,'strict actual owned cleanup identity')
  if 'cleanupReport' not in self.report:raise RuntimeError('cleanup unconfirmed')
  c=self.report['cleanupReport'];need(type(c) is dict and set(c)==set(STRICT),'actual cleanup report shape');return c
def toolchain(rows):
 return len(rows)>=2 and all(row['status']=='returned' and row['code']==0 for row in rows[:2]) and rows[0]['stdout'].strip().splitlines()+rows[1]['stdout'].strip().splitlines()==SDK
def read(root,name,limit):
 p=root/name;need(p.resolve()==p,'safe proof path')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 with os.fdopen(fd,'rb') as f:
  a=os.fstat(f.fileno());need(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,'bounded regular private diagnostic');raw=f.read(limit+1);b=os.fstat(f.fileno())
 c=p.lstat();stamp=lambda x:(x.st_ino,x.st_dev,x.st_size,x.st_mtime_ns,x.st_ctime_ns,x.st_nlink)
 need(len(raw)==a.st_size and stamp(a)==stamp(b)==stamp(c),'private proof changed during read');return raw
def put(root,name,raw):
 need(name in CAPS and 0<len(raw)<=CAPS[name],'bounded private diagnostic')
 fd=os.open(root/name,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
def run(repo,ref,out):
 m=modules(repo,ref);out=Path(out).absolute();need(out.parent.resolve()==out.parent and out.name=='citation-proof' and not os.path.lexists(out),'fresh private diagnostic output')
 out.mkdir(mode=0o700);rows=[]
 host=platform.system()=='Darwin' and platform.machine()=='arm64' and os.environ.get('DEVELOPER_DIR')==DEVELOPER
 with (out/'run.log').open('xb') as log:
  def emit(row):
   raw=canon(row)+b'\n';need(log.tell()+len(raw)<=CAPS['run.log']-(64<<10),'bounded private ledger');log.write(raw);log.flush();rows.append(row)
  report=plan(m,Actual(m,out,emit),host)
  log.write(canon({'coredeviceDisplay':report})+b'\n');log.flush()
 put(out,'checks.json',canon(report))
 if toolchain(rows):put(out,'toolchain.txt',('\n'.join(SDK)+'\n').encode())
 return report
def replay(m,report,rows,tool):
 need(type(report) is dict and type(report.get('hostAccepted')) is bool,'exact diagnostic host state')
 for k,v in base(report['hostAccepted']).items():
  if k in ('kind','deviceScope','physicalDeviceEvidence','recordingAttempted','nativeHingeVerified','fullEvidencePass','productEvidence','mappingObserved','capabilityPass'):
   need(report.get(k)==v and type(report.get(k)) is type(v),'diagnostic-only scope')
 driver=Replay(rows,report);expected=plan(m,driver,report['hostAccepted'])
 need(driver.i==len(rows) and canon(report)==canon(expected),'exact independent actual command/state replay')
 need(tool==('\n'.join(SDK)+'\n').encode() if toolchain(rows) else tool is None,'exact installed toolchain proof')
 return dict(classification='cleanup-unconfirmed-no-capability-proof' if report['deviceCreated'] and report['cleanupConfirmed'] is not True else report['stage'],observedStage=report['stage'],detailsIdentity=report['detailsIdentity'],displaysIdentity=report['displaysIdentity'],strictCleanup=report['cleanupConfirmed'] is True,mappingObserved=False,capabilityPass=False,productEvidence=False)
def classify(repo,ref,root,run_id,commit):
 m=modules(repo,ref);root=Path(root).resolve();need(ref==commit and re.fullmatch('[0-9]{1,20}',run_id) and re.fullmatch('[a-f0-9]{40}',commit),'exact authenticated receipt identity')
 manifest=obj(read(root,'manifest.json',64<<10));need(type(manifest) is dict and set(manifest)=={'version','result','run','commit','files','missing'} and (manifest['version'],manifest['result'],manifest['run'],manifest['commit'])==('D09-1','fail',run_id,commit),'exact D09 fail-only diagnostic')
 files=manifest['files'];need(type(files) is dict and {'run.log','checks.json'}<=set(files)<=set(CAPS) and type(manifest['missing']) is list and len(manifest['missing'])==len(set(manifest['missing'])) and set(manifest['missing'])==D09-set(files) and {p.name for p in root.iterdir()}==set(files)|{'manifest.json'},'exact private allowlist')
 data={}
 for name,meta in files.items():
  raw=read(root,name,CAPS[name]);need(meta==dict(bytes=len(raw),sha256=sha(raw)),'actual authenticated member hash');data[name]=raw
 report=obj(data['checks.json']);rows=[obj(x) for x in data['run.log'].splitlines()];need(rows and rows[-1]=={'coredeviceDisplay':report},'actual report/log identity')
 return replay(m,report,rows[:-1],data.get('toolchain.txt'))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run','classify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);p.add_argument('--authenticated-proof',type=Path);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args();os.umask(0o077)
 if a.mode=='check':modules(a.repo,a.ref);print('DUO_COREDEVICE_DISPLAY_READONLY_SOURCE_ONLY_OK')
 elif a.mode=='run':
  need(a.out is not None and os.environ.get('GITHUB_SHA')==a.ref and re.fullmatch('[1-9][0-9]*',os.environ.get('GITHUB_RUN_ID','')),'authorized exact native invocation required')
  run(a.repo,a.ref,a.out);raise SystemExit(2)
 else:print(canon(classify(a.repo,a.ref,a.authenticated_proof,a.run,a.commit)).decode())
