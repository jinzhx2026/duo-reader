"""Dormant exact E06/E01 standalone Apple host; retained synthetic scratch."""
import argparse,hashlib,json,os,platform,selectors,stat,subprocess as sp,sys,tempfile,time,types
from pathlib import Path
DIR='ci/e06-e01-retained-host-draft'
OLD='ci/e06-e01-combined-apple-host-draft/run.py';OLD_SHA='df1a528018f9ed35de931316b205823ee44b4507f19428fe7d9112a98a28f098';FREEZE='e254f98adb83f758039790fb81fbcbf711f07f85';TREE='26768a684583e3cfa2638f637ccaa986909eb8c6'
PRIOR='ci/e06-chapter-host-dependency-draft/run.py';PRIOR_SHA='4d78ebbe64ae54284a8464ffedd6bd1e4cff9302020d6e76eefb9cd8cc1673ad'
OWNER='ci/docx-xctest-searchpath-outer-draft/execute.py';OWNER_SHA='3c39529d656b4371febf619211584f561c616c6327559e4cd4387b17dc16b6bf'
SDK_GATE='ci/f02-f03-host-execution-v2-draft/invoke.py';SDK_SHA='e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d'
FIXTURE='ci/e06-chapter-snapshot-provenance-draft/ChapterSnapshotChecks.swift';FIXTURE_SHA='8367642f54900a73fa62e122916d7cebd54b77b5105c435235c49c4f202891f3'
MAKE='ci/epub-chapter-provenance-v2-draft/make_fixtures.py';MAKE_SHA='c3d9973317cf33487834fff6e59abd562c319db7b0955d908163aaf0917fb8f5'
ZIP={'commit':'02b6abe5f6eef7e3cbd5f247c5cc24e246efcfe0','url':'https://github.com/weichsel/ZIPFoundation.git','version':'0.9.19'}
WHOLE=2100;STOP=5;TERMINAL=120;MAX_STREAM=1<<20
# Outer fetch and every original E06 stage retain full caps. New group
# preparation and ZIP tracked-source identity checks have explicit caps.
PLAN=(('outer-init',30),('outer-fetch',120),('outer-checkout',30),('outer-pins',120),('source',180),('xcode',30),('sdk-path',30),('sdk-version',30),('swift-version',30),('developer',30),('fixture-bytes',60),('zip-init',30),('zip-fetch',120),('zip-fetch-head',30),('zip-checkout',30),('zip-inventory',120),('zip-compile',300),('host-compile',300),('host-run',120),('outer-final-status',30))
def need(ok,msg='fixed E06 retained guard'):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(root,*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120,stderr=sp.DEVNULL)
def exact(root,n,digest):
 p=root/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==digest and raw==git(root,'show','HEAD:'+n),'exact tracked source');return raw
def module(root,n,h):
 m=types.ModuleType(Path(n).stem);m.__file__=str(root/n);exec(compile(exact(root,n,h),m.__file__,'exec'),m.__dict__);return m
def local_exact(root,n,digest):
 # Outer verified the entire tracked tree and every pin; source child
 # separately replays frozen source. Parent checks identical regular bytes
 # without an unbudgeted Git subprocess, even before first source stage.
 p=root/n;raw=p.read_bytes()
 need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==digest,'exact pinned local source')
 return raw
def local_module(root,n,h):
 m=types.ModuleType(Path(n).stem);m.__file__=str(root/n);exec(compile(local_exact(root,n,h),m.__file__,'exec'),m.__dict__);return m
def budget(index):return sum(cap+STOP for _,cap in PLAN[index:])+TERMINAL
def admit(start,index,now=None):
 now=time.monotonic() if now is None else now
 need(type(start) in (int,float) and type(now) in (int,float) and 0<start<=now and 0<=index<len(PLAN) and start+WHOLE-now>=budget(index),'absolute whole-plan budget insufficient')
def bounded(argv,seconds,stop,*,cwd=None,env=None):
 # Only owned direct child; no process-group signaling, never delete scratch.
 deadline=time.monotonic()+seconds;p=sp.Popen([str(x) for x in argv],cwd=cwd,env=env,stdout=sp.PIPE,stderr=sp.PIPE,start_new_session=True)
 try:
  buffers={p.stdout.fileno():bytearray(),p.stderr.fileno():bytearray()}
  with selectors.DefaultSelector() as sel:
   for fd in buffers:sel.register(fd,selectors.EVENT_READ)
   while sel.get_map():
    remain=deadline-time.monotonic();need(remain>0,'owned command timeout')
    for key,_ in sel.select(remain):
     b=os.read(key.fd,min(65536,MAX_STREAM+1-len(buffers[key.fd])))
     if not b:sel.unregister(key.fd);continue
     buffers[key.fd].extend(b);need(len(buffers[key.fd])<=MAX_STREAM,'bounded output exceeded')
  remain=deadline-time.monotonic();need(remain>0,'owned command timeout')
  rc=p.wait(timeout=remain);need(rc==0,'owned command failed')
  return bytes(buffers[p.stdout.fileno()]),bytes(buffers[p.stderr.fileno()])
 except BaseException:
  # Exact prior owner stop_direct uses waitid un-reaped identity, fresh SID/
  # PGID, a bounded direct-child wait and no authority inference. Always red.
  if p.returncode is None:stop(p)
  raise
 finally:p.stdout.close();p.stderr.close()
def pure_source(root,ref,work):
 owner=module(root,OWNER,OWNER_SHA);old=module(root,OLD,OLD_SHA)
 need(git(root,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE and git(root,'show',FREEZE+':'+OLD)==exact(root,OLD,OLD_SHA),'exact combined runner freeze')
 git(root,'merge-base','--is-ancestor',FREEZE,ref);need(git(root,'rev-parse','HEAD').decode().strip()==ref,'exact source ref')
 # Retain even nested reviewed reconstruction temporaries; no auto deletion.
 prior=tempfile.TemporaryDirectory;tempfile.TemporaryDirectory=owner.RetainedTemporaryDirectory
 try:
  runner,loaded=old.load(root,ref);runner.extract(root,ref,work/'extract',loaded);runner.verify_extract(work/'extract',old.EXPECTED)
  expected=loaded[4]['generated_epub_fixtures']['standard'];need(len(expected)==12,'exact fixture inventory')
  with (work/'fixture-expected.json').open('x') as f:json.dump(expected,f,sort_keys=True,separators=(',',':'))
 finally:tempfile.TemporaryDirectory=prior
 exact(root,FIXTURE,FIXTURE_SHA);exact(root,MAKE,MAKE_SHA)
 print('E06 RETAINED EXACT SOURCE OK',flush=True)
def zip_inventory(root,work):
 prior=module(root,PRIOR,PRIOR_SHA)
 paths=prior.zip_sources(work/'zip',ZIP['commit'])
 need(paths and all(p.is_relative_to(work/'zip') for p in paths),'exact pinned ZIP source scope')
 with (work/'zip-sources.json').open('x') as f:json.dump([str(p.relative_to(work/'zip')) for p in paths],f,separators=(',',':'))
 print('E06 RETAINED ZIP SOURCE OK',flush=True)
def private_work(root,work):
 need(work.is_dir() and work.resolve()==work and not work.is_relative_to(root) and work.stat().st_mode&0o077==0,'exact retained synthetic directory')
def execute(root,ref,work,start):
 private_work(root,work);need(not list(work.iterdir()),'fresh retained scratch')
 need(platform.system()=='Darwin' and platform.machine()=='arm64' and os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and not os.environ.get('RUNNER_DEBUG'),'exact hosted Apple only')
 index=4;admit(start,index)
 owner=local_module(root,OWNER,OWNER_SHA);v=local_module(root,SDK_GATE,SDK_SHA);prior=local_module(root,PRIOR,PRIOR_SHA);old=local_module(root,OLD,OLD_SHA)
 os.environ['DEVELOPER_DIR']=v.DEVELOPER
 def step(label,argv,marker=None):
  nonlocal index
  need(PLAN[index][0]==label,'exact phase order');admit(start,index)
  out,err=bounded(argv,PLAN[index][1],owner.stop_direct,cwd=root)
  if marker:need(out.decode('utf8','strict').splitlines().count(marker)==1,'exact fixed success marker')
  print('E06 RETAINED '+label+' COMMAND OK',flush=True);index+=1;return out.decode('utf8','strict').strip()
 script=root/DIR/'run.py'
 step('source',[sys.executable,'-I','-B',script,'prepare','--ref',ref,'--work',work],marker='E06 RETAINED EXACT SOURCE OK')
 xcode=step('xcode',['xcodebuild','-version']);need(xcode==v.XCODE)
 sdk=step('sdk-path',['xcrun','--sdk','macosx','--show-sdk-path'])
 need(step('sdk-version',['xcrun','--sdk','macosx','--show-sdk-version'])==v.SDK_VERSION)
 need(v.swift_valid(step('swift-version',['xcrun','--sdk','macosx','swiftc','--version'])))
 developer=step('developer',[sys.executable,'-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER]);need(v.sdk_valid(sdk,developer) and Path(sdk).resolve()==Path(sdk) and Path(sdk).is_dir(),'exact macOS SDK')
 step('fixture-bytes',[sys.executable,'-I','-B',root/MAKE,work/'fixtures'])
 expectraw=(work/'fixture-expected.json').read_bytes();need(sha(expectraw)=='ccd20f599c33056746c67dbda69a265db0ee0eb7838b01e0f0cbb5bff99741ed','exact fixture manifest hash');expected=json.loads(expectraw);need(len(expected)==12,'exact fixture manifest')
 actual={p.name:sha(p.read_bytes()) for p in (work/'fixtures').iterdir() if p.is_file() and p.resolve()==p and p.stat().st_nlink==1}
 need(actual==expected and len(list((work/'fixtures').iterdir()))==12,'exact fixture bytes')
 zipdir=work/'zip';zipdir.mkdir(mode=0o700);(work/'lib').mkdir(mode=0o700)
 step('zip-init',['git','-C',zipdir,'init','-q'])
 step('zip-fetch',['git','-C',zipdir,'-c','credential.helper=','fetch','-q','--no-tags','--depth=1',ZIP['url'],ZIP['commit']])
 need(step('zip-fetch-head',['git','-C',zipdir,'rev-parse','FETCH_HEAD'])==ZIP['commit'],'exact pinned fetched ZIP commit')
 step('zip-checkout',['git','-C',zipdir,'checkout','-q','--detach','FETCH_HEAD'])
 step('zip-inventory',[sys.executable,'-I','-B',script,'zip-inventory','--ref',ref,'--work',work],marker='E06 RETAINED ZIP SOURCE OK')
 paths=json.loads((work/'zip-sources.json').read_bytes());need(paths and len(paths)==len(set(paths)) and all(p.startswith('Sources/ZIPFoundation/') and p.endswith('.swift') and '..' not in Path(p).parts for p in paths),'exact ZIP paths')
 zipcmd,hostcmd,fixturecmd=prior.compile_commands(root,None,sdk,work,[zipdir/p for p in paths],old.EXPECTED)
 step('zip-compile',zipcmd);prior.verify_extract(work/'extract',old.EXPECTED);local_exact(root,FIXTURE,FIXTURE_SHA)
 step('host-compile',hostcmd)
 step('host-run',fixturecmd,marker=prior.HOST_MARKER)
 need(index==len(PLAN)-1 and PLAN[index][0]=='outer-final-status','exact pending final status gate')
 admit(start,index)
 print('E06 RETAINED STANDALONE PROGRAM OK',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','zip-inventory','host'));p.add_argument('--ref',required=True);p.add_argument('--work',required=True,type=Path);p.add_argument('--start',type=float);a=p.parse_args();root=Path.cwd().resolve();work=a.work.resolve()
 try:
  private_work(root,work)
  if a.mode=='prepare':pure_source(root,a.ref,work)
  elif a.mode=='zip-inventory':zip_inventory(root,work)
  else:execute(root,a.ref,work,a.start)
 except Exception:print('E06 RETAINED HOST BLOCKED; SCRATCH RETAINED',flush=True);raise SystemExit(2)
