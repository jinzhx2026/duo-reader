"""Bounded exact native prerequisites, separately replayable private command rows."""
import hashlib,json,math,os,re,subprocess as sp,sys,time,types
from pathlib import Path
CLEAN='ci/exact-uuid-cleanup-v2-draft/cleanup.py';CLEAN_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
RUNTIME='ci/duo-pose-runtime-install-draft/run.py';RUNTIME_SHA='d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649'
METAL='ci/duo-pose-metal-prefix-v5-draft/run.py';METAL_SHA='f5db230ec012cfdbefc1b6d76157f439039c723113970419a3acf06bb99a0d86'
GEN='ci/compile_inner_ticks.py';GEN_SHA='bac02dfdc1e4d7ea499fa5d73fb99dc898cd00e94bde7bee1d5ade2739a213a4'
GEN_ZIP='4d9e34b62172d645eed6457cac13fc222569974098ef4ee9c3368bedf0196806'
VERSION='A03-NORMAL-SETUP-1'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,n,d):
 p=repo/n;b=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(b)==d and git(repo,'show',ref+':'+n)==b,'exact setup pin '+n);return b
def mod(repo,ref,n,d):
 m=types.ModuleType('a03_setup_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(exact(repo,ref,n,d),m.__file__,'exec'),m.__dict__);return m
def modules(repo,ref):
 repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact setup ref')
 c=mod(repo,ref,CLEAN,CLEAN_SHA);rt=mod(repo,ref,RUNTIME,RUNTIME_SHA);m=mod(repo,ref,METAL,METAL_SHA).adapter(repo)
 exact(repo,ref,GEN,GEN_SHA);return c,rt,m
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def write(path,v):
 raw=canonical(v);need(len(raw)<=8<<20,'setup report bound')
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
GEN_ARGS=['-I','-B','-c','import sys;sys.path.insert(0,"ci");import compile_inner_ticks as c;c.generator_fetch();c.generator_install()']
BASE=(('arch',['uname','-m'],30),('xcode',['xcodebuild','-version'],45),('sdk',['xcrun','--sdk','iphonesimulator','--show-sdk-version'],45))
GENVER=['../xcodegen-dist/xcodegen/bin/xcodegen','--version']
def verify(repo,ref,v):
 c,rt,m=modules(repo,ref)
 need(type(v) is dict and set(v)=={'version','commit','completed','commands','generatorZipSHA256'} and (v['version'],v['commit'],v['completed'],v['generatorZipSHA256'])==(VERSION,ref,True,GEN_ZIP),'actual successful exact setup')
 rows=v['commands'];need(type(rows) is list and 7<=len(rows)<=11,'bounded actual setup command rows');i=0;prior=0
 def take(label,args,limit):
  nonlocal i,prior
  need(i<len(rows),'missing setup command');e=rows[i];i+=1
  need(type(e) is dict and set(e)=={'label','argv','started','finished','code','stdout','stderr'} and e['label']==label and e['argv']==args and type(e['code']) is int and 0<=e['code']<=255,'exact setup command identity')
  a,b=e['started'],e['finished'];need(type(a) in (int,float) and type(b) in (int,float) and math.isfinite(a) and math.isfinite(b) and prior<=a<=b<=a+limit+2,'actual bounded setup time');prior=b
  need(type(e['stdout']) is type(e['stderr']) is str and max(len(e['stdout'].encode()),len(e['stderr'].encode()))<=1<<20,'bounded setup outputs');return e
 def good(e):need(e['code']==0,'setup command failed');return e['stdout']
 for (label,args,limit),want in zip(BASE,('arm64','Xcode 27.3\nBuild version 27C47','27.3')):need(good(take(label,args,limit)).strip()==want,'exact native Xcode/SDK')
 state=rt.runtime_state(json.loads(good(take('runtimes',rt.LIST,45)),object_pairs_hook=c.pairs,parse_constant=c.reject_constant))
 if state!='ready':
  good(take('runtime-install',rt.INSTALL,540))
  need(rt.runtime_state(json.loads(good(take('runtimes-post-install',rt.LIST,45)),object_pairs_hook=c.pairs,parse_constant=c.reject_constant))=='ready','exact runtime absent')
 e=take('metal-probe',m.PROBE,45);state=m.metal_status(e['code'],e['stdout'],e['stderr'])
 if state!='ready':
  need(state=='missing','unknown Metal status');good(take('metal-install',m.INSTALL,540))
  e=take('metal-post-install',m.PROBE,45);need(m.metal_status(e['code'],e['stdout'],e['stderr'])=='ready','verified Metal not ready')
 # Exact Python executable basename varies; record actual interpreter absolute
 # path, require a canonical absolute python executable and exact arg vector.
 p=rows[i]['argv'][0];need(type(p) is str and Path(p).is_absolute() and re.fullmatch(r'python(?:3(?:\.\d+)?)?',Path(p).name),'actual generator Python identity')
 good(take('xcodegen-distribution',[p,*GEN_ARGS],180));need('2.46.0' in good(take('xcodegen-version',GENVER,30)),'exact XcodeGen version')
 need(i==len(rows),'unexpected setup command')
 return True
def run(repo,ref,report_path):
 repo=Path(repo).resolve();c,rt,m=modules(repo,ref);rows=[];v=dict(version=VERSION,commit=ref,completed=False,commands=rows,generatorZipSHA256=None)
 need(Path.cwd().resolve()==repo,'exact setup cwd')
 def call(label,args,timeout):
  a=time.time();code=None;stdout=stderr=''
  try:
   p=c.bounded_run(args,timeout=timeout,check=False,capture_output=True,text=True);code=p.returncode;stdout=c.decode(p.stdout);stderr=c.decode(p.stderr);return code,stdout,stderr
  finally:rows.append(dict(label=label,argv=args,started=a,finished=time.time(),code=code,stdout=stdout,stderr=stderr))
 def good(label,args,timeout):
  code,stdout,_=call(label,args,timeout);need(code==0,'setup command failed');return stdout
 try:
  for (label,args,limit),want in zip(BASE,('arm64','Xcode 27.3\nBuild version 27C47','27.3')):need(good(label,args,limit).strip()==want,'exact native Xcode/SDK')
  state=rt.runtime_state(json.loads(good('runtimes',rt.LIST,45),object_pairs_hook=c.pairs,parse_constant=c.reject_constant))
  if state!='ready':
   good('runtime-install',rt.INSTALL,540)
   need(rt.runtime_state(json.loads(good('runtimes-post-install',rt.LIST,45),object_pairs_hook=c.pairs,parse_constant=c.reject_constant))=='ready','exact runtime unavailable')
  state=m.metal_status(*call('metal-probe',m.PROBE,45))
  if state!='ready':
   need(state=='missing','unknown Metal status');good('metal-install',m.INSTALL,540)
   need(m.metal_status(*call('metal-post-install',m.PROBE,45))=='ready','Metal unavailable after conditional install')
  good('xcodegen-distribution',[sys.executable,*GEN_ARGS],180)
  p=repo.parent/'xcodegen.zip';need(p.is_file() and p.resolve()==p and p.stat().st_size<=60000000 and sha(p.read_bytes())==GEN_ZIP,'exact XcodeGen distribution');v['generatorZipSHA256']=GEN_ZIP
  need('2.46.0' in good('xcodegen-version',GENVER,30),'exact generator version')
  v['completed']=True
  try:verify(repo,ref,v)
  except Exception:v['completed']=False;raise
  os.environ['PATH']=str(repo.parent/'xcodegen-dist/xcodegen/bin')+os.pathsep+os.environ['PATH']
 finally:write(report_path,v)
