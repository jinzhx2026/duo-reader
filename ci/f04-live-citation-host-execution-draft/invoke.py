"""Exact extracted F04 old/new Apple-host regressions; no simulator/app."""
import argparse,base64,hashlib,json,os,platform,re,stat,subprocess as sp,sys,time,types
from pathlib import Path
SCHEMA='F04-LIVE-CITATION-EXTRACTED-HOST-1'
SCOPE='actual-extracted-Swift-citation-worker-synthetic-TXT-parser-not-app-or-UI'
DIR='ci/f04-live-citation-host-draft';FREEZE='8a1f523dd7b8caffcb8710b728f519372d70e77f';TREE='41006795c7ba49aa7cbb78fa8b3d44c338c079d9'
PINS={'README.md':'5cb7e88f947fdb23bcb9dbe4ec5c1e773dc8f07d5297006c0fdb26081d968ee6','F04Checks.swift':'0a1cccf3e8717c93062f9522b369bb787464e63ecd16c716fb2e86b3a931607f','SyntheticParser.swift':'4446438873fea1b8069db62e98af192e558a9e55c1e3edc39074317988a5c20f','prepare.py':'0f815639883123dfd6045a7a29af7d0105b39a3d88fa475e3efaeca32f468c14','test_source.py':'3db8226d662193926ad0439e1c79e36f020b2cceced18519b201536d46d47f35'}
V2='768fd688631335f88d94c93edb14aa2e116ff529';V2_TREE='f8fc51bbe168398ff8458357111fd77a73e197ee'
V2_INVOKE='ci/f02-f03-host-execution-v2-draft/invoke.py';V2_SHA='e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d'
SOURCE_FREEZE='cea731705116328dee810ca895457f51ba23f981';SOURCE_TREE='2f1a07eca6030abd9ef1c188c0ff50e73857b09a'
ACT='78e94919ff2500b96f36e271248faf99b0763621';ACT_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
GENERATED={'old/CitationWorker.swift': '9a9c1ec7eac6aa4d634968483fcb43d53187d87400739cc682a7dca97c66b7df', 'new/CitationWorker.swift': '0caaf96606627de7e4dd73e33fa9dd088a07b43d93c403172a7529a9e3aa15a4', 'common/VolumeSnapshot.swift': '290536e9d5082a8e117fa217a42458faef54ba6d640b57a38861d986b620297a', 'common/CollectionSource.swift': '9631461b0d81fe468d13fb413dc21fa6fcc72a99f5f491f348219d42b04c62f0', 'common/ReadingRecord.swift': 'fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6', 'common/ReadingWindow.swift': 'a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff', 'common/ReaderLayout.swift': '66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06', 'common/SyntheticParser.swift': '4446438873fea1b8069db62e98af192e558a9e55c1e3edc39074317988a5c20f', 'common/F04Checks.swift': '0a1cccf3e8717c93062f9522b369bb787464e63ecd16c716fb2e86b3a931607f'}
COLLECT='ci/exact-uuid-cleanup-v2-draft/cleanup.py';COLLECT_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
DEVELOPER='/Applications/Xcode_27.3.app/Contents/Developer'
DEVELOPER_RC='/Applications/Xcode_27.3_Release_Candidate.app/Contents/Developer'
SDK_VERSION='27.3'
SDK_SUFFIX='/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk'
RESOLVE_DEVELOPER='import sys; from pathlib import Path; p=Path(sys.argv[1]).resolve(strict=True); assert p.is_dir(); print(p)'
XCODE='Xcode 27.3\nBuild version 27C47'
VARIANTS=('old','new')
MARKERS={'old':'F04_EXACT_LEGACY_WORKER_STALE_CITATION_OBSERVED','new':'F04_EXACT_WORKER_LATE_CITATION_RECHECK_OK'}
PHASES=('toolchain','source','compile-old','run-old','compile-new','run-new','validate-result')
COMMANDS={'toolchain':('xcode','developer-realpath','sdk-path','sdk-version','swift-version'),'source':('prepare',),'validate-result':()}
for v in VARIANTS:COMMANDS['compile-'+v]=('compile','arch');COMMANDS['run-'+v]=('execute',)
TOTAL=1200;STREAM_LIMIT=1<<20;TAIL=16<<10
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def unique(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate JSON key');d[k]=v
 return d
def git(repo,*a,input=None):
 return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],input=input,stderr=sp.PIPE,timeout=30,umask=0o022)
def blob(repo,ref,n):
 row=git(repo,'ls-tree',ref,'--',n).decode().strip()
 need(re.fullmatch(r'100(?:644|755) blob [a-f0-9]{40}\t'+re.escape(n),row),'exact regular tracked input '+n)
 return git(repo,'show',ref+':'+n)
def regular(p,maxsize=STREAM_LIMIT):
 st=p.lstat();need(stat.S_ISREG(st.st_mode) and p.resolve()==p and st.st_nlink==1 and 0<st.st_size<=maxsize,'bounded regular file '+p.name)
 return p.read_bytes()
def exact(repo,ref,n,h):
 data=regular(repo/n);need(sha(data)==h and data==blob(repo,ref,n)==blob(repo,'HEAD',n),'exact frozen input '+n);return data
def input_guard(repo):
 repo=Path(repo).resolve()
 for ref,t in ((FREEZE,TREE),(V2,V2_TREE),(SOURCE_FREEZE,SOURCE_TREE),(ACT,ACT_TREE)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==t,'exact frozen tree');git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 need(git(repo,'ls-tree','-r','HEAD','--',DIR)==git(repo,'ls-tree','-r',FREEZE,'--',DIR),'exact host fixture inventory')
 for n,h in PINS.items():exact(repo,FREEZE,DIR+'/'+n,h)
 raw=exact(repo,V2,V2_INVOKE,V2_SHA);exact(repo,'HEAD',COLLECT,COLLECT_SHA)
 module=types.ModuleType('f04_v2_toolchain');module.__file__=str(repo/V2_INVOKE);exec(compile(raw,module.__file__,'exec'),module.__dict__)
 need((DEVELOPER,DEVELOPER_RC,SDK_VERSION,SDK_SUFFIX,RESOLVE_DEVELOPER,XCODE)==(module.DEVELOPER,module.DEVELOPER_RC,module.SDK_VERSION,module.SDK_SUFFIX,module.RESOLVE_DEVELOPER,module.XCODE),'exact prior proven toolchain values')
 return module
def provenance():
 return dict(sourceFreeze=SOURCE_FREEZE,actual36=ACT,sourceMap='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f',preimage='11c9cfb6dff53c16a62981b03a648d1997d56fea3b4ffb11705efc0a861b918c',postimage='b8f2d7dcd59d0d16139b9413a0bbb72f81f752cbc4de4e4795885ccfbbd742d5',fixtures=PINS,generated=GENERATED)
def prepared(root):
 need(root.is_dir() and root.resolve()==root,'exact staged root')
 paths={str(x.relative_to(root)):x for x in root.rglob('*') if x.is_file() or x.is_symlink()}
 need(set(paths)==set(GENERATED) and {n:sha(regular(p)) for n,p in paths.items()}==GENERATED,'exact full source inventory')
def compiler_args(root,binary,sdk,v):
 need(v in VARIANTS,'exact variant')
 args=['xcrun','--sdk','macosx','swiftc','-swift-version','5','-Onone','-parse-as-library','-sdk',sdk]
 if v=='old':args+=['-D','F04_LEGACY']
 return args+[str(root/n) for n in sorted(GENERATED) if n.startswith('common/') or n.startswith(v+'/')]+['-o',str(binary)]
def result_for(hashes):
 return dict(scope=SCOPE,source=provenance(),binarySHA256=hashes,markers=MARKERS,legacyCounterexample=True,candidateLateEndpointRecheck=True,healthyPairRetained=True,candidateCancellation=True,actualAppleSwift=True,actualApp=False,syntheticParser=True,privateTempRootEmpty=True)
def stream(raw):
 need(type(raw) is bytes and len(raw)<=STREAM_LIMIT,'bounded private command stream')
 tail=raw[-TAIL:];return dict(bytes=len(raw),sha256=sha(raw),tail=base64.b64encode(tail).decode(),tailSHA256=sha(tail),tailBytes=len(tail))
class Ledger:
 def __init__(self):self.rows=[]
 def phase(self,n):
  need(tuple(r['phase'] for r in self.rows)==PHASES[:len(self.rows)] and n==PHASES[len(self.rows)] and (not self.rows or self.rows[-1]['status']=='ok'),'ordered phase')
  self.rows.append(dict(phase=n,start=time.monotonic(),commands=[]))
 def finish(self,exc=None):
  if not self.rows or 'end' in self.rows[-1]:return
  r=self.rows[-1];r.update(end=time.monotonic(),status='error' if exc else 'ok')
  if exc:r['error']=dict(type=type(exc).__name__,detail=str(exc)[:1000])
 def record(self,label,args,p):
  row=self.rows[-1];prefix=tuple(c['label'] for c in row['commands'])
  need(prefix==COMMANDS[row['phase']][:len(prefix)] and label==COMMANDS[row['phase']][len(prefix)],'ordered actual command')
  need(type(p.returncode) is int,'actual exit status')
  row['commands'].append(dict(label=label,argv=args,returnCode=p.returncode,stdout=stream(p.stdout),stderr=stream(p.stderr)))
def developer_valid(s):
 return type(s) is str and s in (DEVELOPER,DEVELOPER_RC)
def sdk_valid(s,developer):
 return developer_valid(developer) and type(s) is str and s==developer+SDK_SUFFIX
def swift_valid(s):
 return type(s) is str and s.startswith('Apple Swift version ') and any(re.fullmatch(r'Target: arm64-apple-macosx[0-9.]+',l) for l in s.splitlines())
def run(repo,scratch,out,run_id,commit):
 repo,scratch,out=map(lambda p:Path(p).resolve(),(repo,scratch,out))
 need(Path.cwd().resolve()==repo and scratch.is_dir() and not scratch.is_relative_to(repo) and not repo.is_relative_to(scratch) and not out.exists() and out.parent==scratch,'fresh private paths')
 need(re.fullmatch(r'[1-9][0-9]{0,19}',run_id) and re.fullmatch(r'[a-f0-9]{40}',commit) and os.environ.get('GITHUB_RUN_ID')==run_id and os.environ.get('GITHUB_SHA')==commit and git(repo,'rev-parse','HEAD').decode().strip()==commit,'actual run/commit identity')
 oldmask=os.umask(0o077);ledger=Ledger();report=dict(schema=SCHEMA,run=run_id,commit=commit,status='blocked',phaseLedger=ledger.rows)
 start=time.monotonic();deadline=start+TOTAL
 try:
  try:
   ledger.phase('toolchain')
   input_guard(repo);need(platform.system()=='Darwin' and platform.machine()=='arm64' and os.environ.get('DEVELOPER_DIR')==DEVELOPER,'exact Apple Silicon and developer selection')
   raw=exact(repo,'HEAD',COLLECT,COLLECT_SHA);m=types.ModuleType('f02_f03_bounded');m.__file__=str(repo/COLLECT);exec(compile(raw,m.__file__,'exec'),m.__dict__)
   def command(label,args,seconds):
    left=deadline-time.monotonic();need(left>0,'host deadline')
    p=m.bounded_run(args,timeout=min(seconds,left),check=False,capture_output=True,text=True)
    ledger.record(label,args,p);need(p.returncode==0,'actual '+label+' command failed')
    return p.stdout.decode('utf-8','strict')
   need(command('xcode',['xcodebuild','-version'],30).strip()==XCODE,'exact Xcode27.3/27C47')
   developer=command('developer-realpath',[sys.executable,'-I','-B','-c',RESOLVE_DEVELOPER,DEVELOPER],30).removesuffix('\n');need(developer_valid(developer),'exact selected developer realpath')
   sdk=command('sdk-path',['xcrun','--sdk','macosx','--show-sdk-path'],30).removesuffix('\n');need(sdk_valid(sdk,developer),'exact selected macOS SDK path and developer realpath')
   version=command('sdk-version',['xcrun','--sdk','macosx','--show-sdk-version'],30).removesuffix('\n');need(version==SDK_VERSION,'exact macOS SDK version')
   swift=command('swift-version',['xcrun','--sdk','macosx','swiftc','--version'],30).strip();need(swift_valid(swift),'actual Apple arm64 Swift version')
   ledger.finish()
   ledger.phase('source');src=scratch/'sources'
   data=command('prepare',[sys.executable,'-I','-B',str(repo/DIR/'prepare.py'),'--repo',str(repo),'--out',str(src)],180)
   need(data==json.dumps(GENERATED,sort_keys=True)+'\n','exact actual source preparation');prepared(src);ledger.finish()
   hashes={}
   for v in VARIANTS:
    folder=src;binary=scratch/(v+'-host')
    ledger.phase('compile-'+v);prepared(folder);need(not binary.exists(),'fresh binary')
    command('compile',compiler_args(folder,binary,sdk,v),300)
    need(command('arch',['xcrun','lipo','-archs',str(binary)],30).strip()=='arm64','actual binary architecture')
    data=regular(binary,128<<20);need(os.access(binary,os.X_OK),'actual executable');hashes[v]=sha(data);prepared(folder)
    ledger.rows[-1]['binarySHA256']=hashes[v];ledger.finish()
    ledger.phase('run-'+v);need(sha(regular(binary,128<<20))==hashes[v],'actual binary before run')
    tmp=scratch/(v+'-fixture-tmp');tmp.mkdir(mode=0o700);need(tmp.resolve()==tmp and not list(tmp.iterdir()),'fresh private fixture temp')
    saved=os.environ.get('TMPDIR');os.environ['TMPDIR']=str(tmp)
    try:output=command('execute',[str(binary)],120)
    finally:
     if saved is None:os.environ.pop('TMPDIR',None)
     else:os.environ['TMPDIR']=saved
    need(tmp.is_dir() and tmp.resolve()==tmp and not list(tmp.iterdir()),'actual fixture temp empty after run')
    need(output==MARKERS[v]+'\n','exact actual host marker')
    need(sha(regular(binary,128<<20))==hashes[v],'actual binary after run');prepared(folder)
    ledger.rows[-1].update(binarySHA256=hashes[v],privateTempRootEmpty=True);ledger.finish()
   ledger.phase('validate-result');need(len(set(hashes.values()))==len(VARIANTS) and time.monotonic()<deadline,'distinct actual binaries and host deadline')
   result=result_for(hashes)
   ledger.finish();report.update(status='complete',result=result)
  except Exception as e:
   ledger.finish(e);report.update(blocker=type(e).__name__)
  data=canon(report);need(len(data)<=STREAM_LIMIT,'bounded private envelope')
  with out.open('xb') as f:f.write(data)
  return 0 if report['status']=='complete' else 1
 finally:os.umask(oldmask)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--scratch',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);a=p.parse_args()
 raise SystemExit(run(a.repo,a.scratch,a.out,a.run,a.commit))
