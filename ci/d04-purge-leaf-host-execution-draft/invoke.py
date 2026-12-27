"""Single exact extracted D04 Apple-host regression, no app or simulator."""
import argparse,base64,hashlib,json,os,platform,re,stat,subprocess as sp,sys,time,types
from pathlib import Path
SCHEMA='D04-EXTRACTED-PURGE-HOST-1'
SCOPE='actual-extracted-Swift-purge-synthetic-manifest-and-keys-not-app-durability'
DIR='ci/d04-purge-leaf-host-draft'
FREEZE='450ee51a9513b314f5f258800f0358cf60280361';TREE='239cb636f9f2a19ff8f0fb4e44faec27d2b7fb37'
PINS={'PurgeHarness.swift.in':'f97dfb3eb3d26f6bc7ae29c36f336c1a8c4a8283dd74a65e1b9a052bdd4758ec','README.md':'a2ceeeaa0f1f74b8ac0023e0181cd6002b2a8c9dcd5d47400b844d0092e5d5ed','prepare.py':'0b88fd53e5ecf8bdd6a9ea28fc8607dea4baaefd245f93161358734d168427a6','test_contract.py':'0296f02057ab2e915c875b26e79b2842fe0b315ee4ce0b5e3cd748d54803d76c'}
V2='768fd688631335f88d94c93edb14aa2e116ff529';V2_TREE='f8fc51bbe168398ff8458357111fd77a73e197ee'
V2_INVOKE='ci/f02-f03-host-execution-v2-draft/invoke.py';V2_SHA='e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d'
COLLECT='ci/exact-uuid-cleanup-v2-draft/cleanup.py';COLLECT_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
GENERATED='ae38e2d52f017c70cff3d432e58c4557f5a463d33ffd614b938954d638e94eda'
MARKER='D04_EXTRACTED_PURGE_REAL_LEAF_SYNTHETIC_ROLLBACK_OK'
PHASES=('toolchain','source','compile','run','validate-result')
COMMANDS={'toolchain':('xcode','developer-realpath','sdk-path','sdk-version','swift-version','uid'),'source':('prepare',),'compile':('compile','arch'),'run':('execute',),'validate-result':()}
TOTAL=900;STREAM_LIMIT=1<<20;TAIL=16<<10
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def unique(rows):
 d={}
 for k,v in rows:need(k not in d,'duplicate JSON key');d[k]=v
 return d
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],stderr=sp.PIPE,timeout=30)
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
 for ref,t in ((FREEZE,TREE),(V2,V2_TREE)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==t,'exact freeze');git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 need(git(repo,'ls-tree','-r','HEAD','--',DIR)==git(repo,'ls-tree','-r',FREEZE,'--',DIR),'exact D04 fixture inventory')
 for n,h in PINS.items():exact(repo,FREEZE,DIR+'/'+n,h)
 raw=exact(repo,V2,V2_INVOKE,V2_SHA)
 exact(repo,'HEAD',COLLECT,COLLECT_SHA)
 # Import only exact V2 toolchain predicates/command constants; do not invoke
 # its source, fixture, compiler, benchmark, tests, or native routes.
 m=types.ModuleType('d04_exact_v2_toolchain');m.__file__=str(repo/V2_INVOKE)
 exec(compile(raw,m.__file__,'exec'),m.__dict__)
 return m
def provenance():
 return dict(actual36='9a1a747bd1221735fb979834fd43e5b08413cf274d51c97cf18adf8d99d89b2e',d10Combined='9caf56af6ea4dac07f654e0e74419ce34a11d8630ca36562ba8ef17fd71ebaba',regionSHA256='d24849fcfe65fe859a1f9536d5959c952e70cf711d8b3ead2a20e82046c88d89',templateSHA256=PINS['PurgeHarness.swift.in'],generatedSHA256=GENERATED,scope='exact-extracted-Swift-helper-and-purge-synthetic-index-and-key-probe')
def prepared(folder):
 need(folder.is_dir() and folder.resolve()==folder and {p.name for p in folder.iterdir()}=={'PurgeHarness.swift'},'one exact generated source')
 need(sha(regular(folder/'PurgeHarness.swift'))==GENERATED,'exact generated source bytes')
def compiler_args(folder,binary,sdk):
 return ['xcrun','--sdk','macosx','swiftc','-swift-version','5','-Onone','-parse-as-library','-sdk',sdk,str(folder/'PurgeHarness.swift'),'-o',str(binary)]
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
 def record(self,label,p):
  row=self.rows[-1];prefix=tuple(c['label'] for c in row['commands'])
  need(prefix==COMMANDS[row['phase']][:len(prefix)] and label==COMMANDS[row['phase']][len(prefix)],'ordered actual command')
  need(type(p.returncode) is int,'actual exit status')
  row['commands'].append(dict(label=label,returnCode=p.returncode,stdout=stream(p.stdout),stderr=stream(p.stderr)))
def uid_valid(s):return type(s) is str and re.fullmatch(r'[1-9][0-9]{0,9}',s) is not None and int(s)<=4294967294
def result_for(binary):
 return dict(scope=SCOPE,source=provenance(),binarySHA256=binary,marker=MARKER,actualAppleSwift=True,actualExtractedPurgeLeaf=True,syntheticManifestAndKeys=True,actualProductDurability=False,nonrootHost=True,privateTempRootEmpty=True)
def run(repo,scratch,out,run_id,commit):
 repo,scratch,out=map(lambda p:Path(p).resolve(),(repo,scratch,out))
 need(Path.cwd().resolve()==repo and scratch.is_dir() and not scratch.is_relative_to(repo) and not repo.is_relative_to(scratch) and not out.exists() and out.parent==scratch,'fresh private paths')
 need(re.fullmatch(r'[1-9][0-9]{0,19}',run_id) and re.fullmatch(r'[a-f0-9]{40}',commit) and os.environ.get('GITHUB_RUN_ID')==run_id and os.environ.get('GITHUB_SHA')==commit and git(repo,'rev-parse','HEAD').decode().strip()==commit,'actual run/commit identity')
 oldmask=os.umask(0o077);ledger=Ledger();report=dict(schema=SCHEMA,run=run_id,commit=commit,status='blocked',phaseLedger=ledger.rows)
 start=time.monotonic();deadline=start+TOTAL
 try:
  try:
   ledger.phase('toolchain')
   v=input_guard(repo)
   need(platform.system()=='Darwin' and platform.machine()=='arm64' and os.environ.get('DEVELOPER_DIR')==v.DEVELOPER and os.geteuid()!=0,'exact nonroot Apple Silicon and developer selection')
   raw=exact(repo,'HEAD',COLLECT,COLLECT_SHA);m=types.ModuleType('d04_bounded');m.__file__=str(repo/COLLECT);exec(compile(raw,m.__file__,'exec'),m.__dict__)
   def command(label,args,seconds):
    left=deadline-time.monotonic();need(left>0,'host deadline')
    p=m.bounded_run(args,timeout=min(seconds,left),check=False,capture_output=True,text=True)
    ledger.record(label,p);need(p.returncode==0,'actual '+label+' command failed')
    return p.stdout.decode('utf-8','strict')
   need(command('xcode',['xcodebuild','-version'],30).strip()==v.XCODE,'exact Xcode27.3/27C47')
   developer=command('developer-realpath',[sys.executable,'-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER],30).removesuffix('\n');need(v.developer_valid(developer),'exact selected developer realpath')
   sdk=command('sdk-path',['xcrun','--sdk','macosx','--show-sdk-path'],30).removesuffix('\n');need(v.sdk_valid(sdk,developer),'exact selected macOS SDK path and developer realpath')
   version=command('sdk-version',['xcrun','--sdk','macosx','--show-sdk-version'],30).removesuffix('\n');need(version==v.SDK_VERSION,'exact macOS SDK version')
   swift=command('swift-version',['xcrun','--sdk','macosx','swiftc','--version'],30).strip();need(v.swift_valid(swift),'actual Apple arm64 Swift version')
   uid=command('uid',['/usr/bin/id','-u'],30).removesuffix('\n');need(uid_valid(uid) and int(uid)==os.geteuid(),'actual nonroot execution identity')
   ledger.finish();ledger.phase('source');src=scratch/'sources'
   data=command('prepare',[sys.executable,'-I','-B',str(repo/DIR/'prepare.py'),'--repo',str(repo),'--out',str(src)],180)
   need(data==canon(provenance()).decode()+'\n','exact source extraction receipt');prepared(src);ledger.finish()
   ledger.phase('compile');binary=scratch/'purge-leaf-host';need(not binary.exists(),'fresh binary')
   prepared(src);command('compile',compiler_args(src,binary,sdk),300)
   need(command('arch',['xcrun','lipo','-archs',str(binary)],30).strip()=='arm64','actual binary architecture')
   data=regular(binary,128<<20);need(os.access(binary,os.X_OK),'actual executable');h=sha(data);prepared(src)
   ledger.rows[-1]['binarySHA256']=h;ledger.finish()
   ledger.phase('run');prepared(src);need(sha(regular(binary,128<<20))==h,'actual binary before run')
   tmp=scratch/'fixture-tmp';tmp.mkdir(mode=0o700);need(tmp.resolve()==tmp and not list(tmp.iterdir()),'fresh private fixture temp')
   saved=os.environ.get('TMPDIR');os.environ['TMPDIR']=str(tmp)
   try:output=command('execute',[str(binary)],120)
   finally:
    if saved is None:os.environ.pop('TMPDIR',None)
    else:os.environ['TMPDIR']=saved
   need(output==MARKER+'\n','exact actual extracted host marker')
   need(tmp.resolve()==tmp and tmp.is_dir() and not list(tmp.iterdir()),'private fixture temp empty after run')
   need(sha(regular(binary,128<<20))==h,'actual binary after run');prepared(src)
   ledger.rows[-1].update(binarySHA256=h,privateTempRootEmpty=True);ledger.finish()
   ledger.phase('validate-result');need(time.monotonic()<deadline,'host deadline')
   result=result_for(h);ledger.finish();report.update(status='complete',result=result)
  except Exception as e:
   ledger.finish(e);report.update(blocker=type(e).__name__)
  data=canon(report);need(len(data)<=STREAM_LIMIT,'bounded private envelope')
  with out.open('xb') as f:f.write(data)
  return 0 if report['status']=='complete' else 1
 finally:os.umask(oldmask)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--scratch',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);a=p.parse_args()
 raise SystemExit(run(a.repo,a.scratch,a.out,a.run,a.commit))
