"""Exact E06 old/new pure Apple-host identity contrast; no simulator or product."""
import argparse,base64,hashlib,json,os,platform,re,stat,subprocess as sp,sys,time,types
from pathlib import Path
SCHEMA='E06-CHAPTER-EXACT-IDENTITY-HOST-1'
SCOPE='Apple-host-synthetic-exact-chapter-identity-not-renderer-or-model'

DIR='ci/e06-chapter-exact-identity-execution-draft'
CANDIDATE='ci/e06-chapter-exact-identity-draft'
FREEZE='5cc7b57286f74135ba33aef0ff781da502c9c5c3';TREE='966b6848b4309bafc808a0318039529df475ab1d'
TOOL_FREEZE='768fd688631335f88d94c93edb14aa2e116ff529';TOOL_TREE='f8fc51bbe168398ff8458357111fd77a73e197ee'
TOOL='ci/f02-f03-host-execution-v2-draft/invoke.py';TOOL_SHA='e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d'
OLD_HELPER='ci/chapter-suggestions-draft/ChapterSuggestions.swift'
PRESENT='ci/chapter-suggestions-utf16-boundaries-draft/ChapterSuggestionPresentation.swift'
OLD_FIXTURE='OldAliasObservation.swift'
OLD_FIXTURE_SHA='9216aa250e72d27ca0dd7a0937e6ea4ecf48629b7effeb7c25779b02e9ff61c0'
PINS={
 OLD_HELPER:'6e72849c5d8dd0e43623c5fe0d159c261a73b3be10f1c7ac01e7678a64e19715',
 PRESENT:'555f32e4ee340c90933e6146c8f86c7acd7f596667a041bdd1a33f4b8e860db8',
 CANDIDATE+'/ChapterSuggestions.swift':'c49ed4d936732165563b6626e86f25c4b23e0f68139a5d2213753316b17be054',
 CANDIDATE+'/ExactIdentityChecks.swift':'b8b517f7b3c08332eaa9d15c1f120f62339a7effa9d7da7a9204eee3cdce4cfe',
 CANDIDATE+'/README.md':'594cbcec321d332ada026c2e99408bbe55d53a47171e3a2c8c276eb007d6d7c3',
 CANDIDATE+'/test_source.py':'d55594bbd27eb4ce7909d73668e605df062695c0fb7ee599aa8df67d7c344960',
}
COLLECT='ci/exact-uuid-cleanup-v2-draft/cleanup.py';COLLECT_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
DEVELOPER='/Applications/Xcode_27.3.app/Contents/Developer'
DEVELOPER_RC='/Applications/Xcode_27.3_Release_Candidate.app/Contents/Developer'
SDK_VERSION='27.3'
SDK_SUFFIX='/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk'
RESOLVE_DEVELOPER='import sys; from pathlib import Path; p=Path(sys.argv[1]).resolve(strict=True); assert p.is_dir(); print(p)'
XCODE='Xcode 27.3\nBuild version 27C47'

VARIANTS=('legacy','exact')
MARKERS={'legacy':'E06_OLD_CANONICAL_IDENTITY_ALIAS_OBSERVED','exact':'E06_CHAPTER_EXACT_IDENTITY_HOST_OK'}
PHASES=('toolchain','source','compile-legacy','run-legacy','compile-exact','run-exact','validate-result')
COMMANDS={'toolchain':('xcode','developer-realpath','sdk-path','sdk-version','swift-version'),'source':('prepare',),'validate-result':()}
for v in VARIANTS:COMMANDS['compile-'+v]=('compile','arch');COMMANDS['run-'+v]=('execute',)
TOTAL=900;STREAM_LIMIT=1<<20;TAIL=16<<10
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
 for ref,t in ((FREEZE,TREE),(TOOL_FREEZE,TOOL_TREE)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==t,'exact source freeze');git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 need(git(repo,'ls-tree','-r','HEAD','--',CANDIDATE)==git(repo,'ls-tree','-r',FREEZE,'--',CANDIDATE),'exact frozen candidate inventory')
 for n,h in PINS.items():exact(repo,FREEZE,n,h)
 raw=exact(repo,TOOL_FREEZE,TOOL,TOOL_SHA)
 exact(repo,'HEAD',COLLECT,COLLECT_SHA)
 exact(repo,'HEAD',DIR+'/'+OLD_FIXTURE,OLD_FIXTURE_SHA)
 # Reuse exact selected RC toolchain predicate; not old fixture execution.
 m=types.ModuleType('e06_frozen_rc_toolchain');m.__file__=str(repo/TOOL);exec(compile(raw,m.__file__,'exec'),m.__dict__)
 for n in ('DEVELOPER','DEVELOPER_RC','SDK_VERSION','SDK_SUFFIX','XCODE','RESOLVE_DEVELOPER'):need(globals()[n]==getattr(m,n),'exact RC constant')
 return m
def provenance():
 return dict(candidateFreeze=FREEZE,sourcePins=PINS,oldFixtureSHA256=OLD_FIXTURE_SHA,scope='actual-old-helper-and-exact-new-helper-same-frozen-grapheme-adapter')
def expected_inputs(v):
 need(v in VARIANTS,'exact variant')
 helper=OLD_HELPER if v=='legacy' else CANDIDATE+'/ChapterSuggestions.swift'
 f=DIR+'/'+OLD_FIXTURE if v=='legacy' else CANDIDATE+'/ExactIdentityChecks.swift'
 return {'ChapterSuggestions.swift':(helper,PINS[helper]),'ChapterSuggestionPresentation.swift':(PRESENT,PINS[PRESENT]),'Fixture.swift':(f,OLD_FIXTURE_SHA if v=='legacy' else PINS[f])}
def prepared(folder,v):
 want=expected_inputs(v)
 need(folder.is_dir() and folder.resolve()==folder and {p.name for p in folder.iterdir()}==set(want),'exact three staged sources')
 need(all(sha(regular(folder/n))==h for n,(_,h) in want.items()),'exact staged bytes')
def source(repo,out):
 repo,out=Path(repo).resolve(),Path(out).resolve()
 need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out) and out.parent.is_dir(),'fresh disjoint stage')
 input_guard(repo);out.mkdir(mode=0o700)
 for v in VARIANTS:
  folder=out/v;folder.mkdir(mode=0o700)
  for n,(p,h) in expected_inputs(v).items():
   with (folder/n).open('xb') as f:f.write(exact(repo,'HEAD',p,h))
  prepared(folder,v)
 return provenance()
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

def compiler_args(folder,binary,sdk,v):
 need(v in VARIANTS,'exact variant')
 return ['xcrun','--sdk','macosx','swiftc','-swift-version','5','-Onone','-sdk',sdk,'-parse-as-library',*[str(folder/n) for n in ('ChapterSuggestions.swift','ChapterSuggestionPresentation.swift','Fixture.swift')],'-o',str(binary)]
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
   tool=input_guard(repo)
   need(platform.system()=='Darwin' and platform.machine()=='arm64' and os.environ.get('DEVELOPER_DIR')==DEVELOPER,'exact Apple Silicon and developer selection')
   raw=exact(repo,'HEAD',COLLECT,COLLECT_SHA);m=types.ModuleType('e06_identity_bounded');m.__file__=str(repo/COLLECT);exec(compile(raw,m.__file__,'exec'),m.__dict__)
   def command(label,args,seconds):
    left=deadline-time.monotonic();need(left>0,'host deadline')
    p=m.bounded_run(args,timeout=min(seconds,left),check=False,capture_output=True,text=True)
    ledger.record(label,p);need(p.returncode==0,'actual '+label+' command failed')
    return p.stdout.decode('utf-8','strict')
   need(command('xcode',['xcodebuild','-version'],30).strip()==XCODE,'exact Xcode27.3/27C47')
   developer=command('developer-realpath',[sys.executable,'-I','-B','-c',RESOLVE_DEVELOPER,DEVELOPER],30).removesuffix('\n');need(tool.developer_valid(developer),'exact selected developer realpath')
   sdk=command('sdk-path',['xcrun','--sdk','macosx','--show-sdk-path'],30).removesuffix('\n');need(tool.sdk_valid(sdk,developer),'exact selected macOS SDK path and developer realpath')
   version=command('sdk-version',['xcrun','--sdk','macosx','--show-sdk-version'],30).removesuffix('\n');need(version==SDK_VERSION,'exact macOS SDK version')
   swift=command('swift-version',['xcrun','--sdk','macosx','swiftc','--version'],30).strip();need(tool.swift_valid(swift),'actual Apple arm64 Swift version')
   ledger.finish()
   ledger.phase('source');src=scratch/'sources'
   data=command('prepare',[sys.executable,'-I','-B',str(Path(__file__).resolve()),'prepare','--repo',str(repo),'--out',str(src)],180)
   need(data==canon(provenance()).decode()+'\n','exact actual source preparation');ledger.finish()
   hashes={}
   for v in VARIANTS:
    folder=src/v;binary=scratch/(v+'-host')
    ledger.phase('compile-'+v);prepared(folder,v);need(not binary.exists(),'fresh binary')
    command('compile',compiler_args(folder,binary,sdk,v),180)
    need(command('arch',['xcrun','lipo','-archs',str(binary)],30).strip()=='arm64','actual binary architecture')
    data=regular(binary,128<<20);need(os.access(binary,os.X_OK),'actual executable');hashes[v]=sha(data);prepared(folder,v)
    ledger.rows[-1]['binarySHA256']=hashes[v];ledger.finish()
    ledger.phase('run-'+v);need(sha(regular(binary,128<<20))==hashes[v],'actual binary before run')
    output=command('execute',[str(binary)],60)
    need(output==MARKERS[v]+'\n','exact actual host marker')
    need(sha(regular(binary,128<<20))==hashes[v],'actual binary after run');prepared(folder,v)
    ledger.rows[-1]['binarySHA256']=hashes[v];ledger.finish()
   ledger.phase('validate-result');need(len(set(hashes.values()))==len(VARIANTS) and time.monotonic()<deadline,'distinct actual binaries and host deadline')
   result=dict(scope=SCOPE,source=provenance(),binarySHA256=hashes,markers=MARKERS,legacyCanonicalAliasObserved=True,exactIdentityIsolation=True,actualAppleSwift=True,actualRenderer=False)
   ledger.finish();report.update(status='complete',result=result)
  except Exception as e:
   ledger.finish(e);report.update(blocker=type(e).__name__)
  data=canon(report);need(len(data)<=STREAM_LIMIT,'bounded private envelope')
  with out.open('xb') as f:f.write(data)
  return 0 if report['status']=='complete' else 1
 finally:os.umask(oldmask)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',nargs='?',choices=('prepare',));p.add_argument('--repo',type=Path,required=True);p.add_argument('--scratch',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args()
 if a.mode=='prepare':
  os.umask(0o077);print(canon(source(a.repo,a.out)).decode())
 else:
  need(a.scratch is not None and a.run and a.commit,'actual runner identity');raise SystemExit(run(a.repo,a.scratch,a.out,a.run,a.commit))
