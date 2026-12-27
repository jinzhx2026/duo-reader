"""Exact new F02/F03 Apple-host regressions; no simulator, app, or benchmark."""
import argparse,base64,hashlib,json,os,platform,re,stat,subprocess as sp,sys,time,types
from pathlib import Path
SCHEMA='F02-F03-EXACT-HOST-REGRESSION-2'
SCOPE='Apple-host-synthetic-TXT-regressions-not-device-or-performance'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
ACT='78e94919ff2500b96f36e271248faf99b0763621'
COUNT='226cae75d6d1144993e5d08d6ae1812d5e6ab1ea'
FIXES='953fba5e9af4a768ce534b425882782e0fc56a31'
FIXTURE='4d5bac7f6c75ddf61701675e82fcaa239083fc8f'
TREES={BASE:'bee549ee1df1ceaa7c6ca7d27088e8b2815ab907',ACT:'6d0a2ebc1246d6cae466db487b587b5fe17bb7c0',COUNT:'8d56ac14549d661157cc9c097b18ba10463f800d',FIXES:'c6c9c48d16f0ab8a8ab8d49e3510599ad6a2b0ac',FIXTURE:'796853680072cd3f6e0c52d3cfd2c5c3a736424c'}
WORKER='DuoReader/CollectionPassages.swift';INDEX='DuoReader/PassageIndex.swift'
PATHS=(WORKER,INDEX)
FORMAL={WORKER:'766d0d15a708c68fa046060d8f059cabae3c05aae7839dbe0f306158c6c6b8b9',INDEX:'5db1ed90890aca47a31d685c53af933d2388a45a4fd6483c955602ac3ca3c653'}
ACTUAL={WORKER:'6df6cc1f17643bb267c7ae6a97af240bb0fcfcb95b8abed325df3e850e99e3c0',INDEX:'96bb584a44f0559ed1a71ba9458a7aee437e261c13b4eb59c48d45ee717b452e'}
LEGACY={WORKER:'37688dbd42b91c09c7a8f405fcb760badcbdb0bb7471ace3219bc28f2f2f3e68',INDEX:'8ecb9882b44ecec8c7380e7820c614e1a8e4c5ff2323f44433c1c957a1f9813d'}
COMBINED={WORKER:'b0496c3738da43ef1ed21cc7a69a6ebe65acabce2f2f7f8e52d9ad3b24d5f174',INDEX:'1a34d8967f8e4a1ad919a83c6eb51fe0e9f679dc2b16eeaaaa3618bf87f7230a'}
PATCHES=(
 (ACT,'ci/index-lifecycle-draft/index-lifecycle.patch','25c99913dc8b7f0b3ec9ea2a1e19346da97e5e844431e17ba2d9f88ce2831138'),
 (ACT,'ci/index-terms-integrity-draft/terms-integrity.patch','3686844a9e22e88659c2b2b496b35430ac2e3575b3ea35b1ce1e4d30aba1a1e1'),
 (COUNT,'ci/f03-cold-count-draft/cold-count.patch','4eda8ff6d7a704abb31b477ca33cc7607bb87dc287b0d4c039cc313f37eb07c2'),
 (FIXES,'ci/f02-same-byte-snapshot-draft/same-byte-after-f03.patch','601d7abb9a322cdd29c0428116813364a689b6369d3987aed5c258ad76f603f2'),
 (FIXES,'ci/f03-admitted-hit-cap-draft/admitted-hit-cap.patch','9634f0bdab26f379b98ac2041f9c424fde90665c12da259b0ebaf02ca88f035a'))
ADAPTER='ci/f02-f03-host-fixture-draft/SyntheticImportedBook.swift'
F02='ci/f02-snapshot-swap-host-draft/F02SnapshotSwapCheck.swift'
F03='ci/f02-f03-host-fixture-draft/AdmittedHitCapCheck.swift'
FIXTURE_PINS={ADAPTER:'9efd1df768e1e3ef359f5f0240abad212726a66f003a1682d77fa0e1d39618bb',F02:'6391bbc10188e37d05d9d2193e42814adafdc86d9ba0f0c27463e56757647dbd',F03:'deb28a2bd88fd8e7086bb4f569a202f6f9eb5f5297028c2b27d62347a7e955b3'}
OLD_ADAPTER='ci/f03-cold-count-draft/ColdCountCheck.swift'
OLD_ADAPTER_SHA='56a3515d9c7fa1e729d720a6ba358efaea85d9a1ed70dc237dcab22ed3cdbf03';PREFIX_SHA='9dafc2cfb47379d1656bac2658db4869231568629433f6c21ce33e84248a3972'
COLLECT='ci/exact-uuid-cleanup-v2-draft/cleanup.py';COLLECT_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
DEVELOPER='/Applications/Xcode_27.3.app/Contents/Developer'
DEVELOPER_RC='/Applications/Xcode_27.3_Release_Candidate.app/Contents/Developer'
SDK_VERSION='27.3'
SDK_SUFFIX='/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk'
RESOLVE_DEVELOPER='import sys; from pathlib import Path; p=Path(sys.argv[1]).resolve(strict=True); assert p.is_dir(); print(p)'
XCODE='Xcode 27.3\nBuild version 27C47'
VARIANTS=('legacy','f02','f03')
MARKERS={'legacy':'F02_EXACT_LEGACY_WORKER_WRONG_CONTEXT_OBSERVED','f02':'F02_ACTUAL_WORKER_VERIFIED_SNAPSHOT_SWAP_OK','f03':'F02_F03_ADMITTED_CAP_RANK1_SAME_BYTES_OK'}
PHASES=('toolchain','source','compile-legacy','run-legacy','compile-f02','run-f02','compile-f03','run-f03','validate-result')
COMMANDS={'toolchain':('xcode','developer-realpath','sdk-path','sdk-version','swift-version'),'source':('prepare',),'validate-result':()}
for v in VARIANTS:COMMANDS['compile-'+v]=('compile','arch');COMMANDS['run-'+v]=('execute',)
TOTAL=1500;STREAM_LIMIT=1<<20;TAIL=16<<10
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
 for ref,t in TREES.items():
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==t,'exact historical tree');git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 for n,h in FORMAL.items():exact(repo,BASE,n,h)
 for ref,n,h in PATCHES:exact(repo,ref,n,h)
 for n,h in FIXTURE_PINS.items():exact(repo,FIXTURE,n,h)
 prefix=exact(repo,COUNT,OLD_ADAPTER,OLD_ADAPTER_SHA).split(b'@main',1)[0]
 need(len(prefix)==770 and sha(prefix)==PREFIX_SHA,'existing synthetic parser origin')
 exact(repo,'HEAD',COLLECT,COLLECT_SHA)
def provenance():
 return dict(actual36=ACTUAL,legacyColdCount=LEGACY,combined=COMBINED,fixtures=FIXTURE_PINS,oldParserPrefixSHA256=PREFIX_SHA)
def expected_inputs(v):
 product=LEGACY if v=='legacy' else COMBINED
 return {**{Path(n).name:h for n,h in product.items()},Path(ADAPTER).name:FIXTURE_PINS[ADAPTER],Path(F03 if v=='f03' else F02).name:FIXTURE_PINS[F03 if v=='f03' else F02]}
def prepared(folder,v):
 wanted=expected_inputs(v)
 need(folder.is_dir() and folder.resolve()==folder and {p.name for p in folder.iterdir()}==set(wanted),'exact staged fixture inventory')
 need({n:sha(regular(folder/n)) for n in wanted}==wanted,'exact staged actual source bytes')
def source(repo,out):
 repo,out=Path(repo).resolve(),Path(out).resolve()
 need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out) and out.parent.is_dir(),'fresh disjoint stage')
 input_guard(repo);out.mkdir(mode=0o700);work=out/'patch';work.mkdir(mode=0o700)
 def read():return {n:regular(work/n) for n in PATHS}
 def hashes():return {n:sha(b) for n,b in read().items()}
 for n,h in FORMAL.items():
  p=work/n;p.parent.mkdir(exist_ok=True);p.write_bytes(blob(repo,BASE,n));p.chmod(0o644)
 def apply(i,reverse=False):
  ref,p,h=PATCHES[i];raw=exact(repo,ref,p,h)
  affected={r.split(b'\t',2)[2].decode() for r in git(work,'apply','--numstat','-z','-',input=raw).split(b'\0') if r}
  need(affected==({WORKER} if i==3 else set(PATHS)),'exact patch scope')
  args=['apply','--whitespace=error',*(['--reverse'] if reverse else [])]
  git(work,*args,'--check','-',input=raw);git(work,*args,'-',input=raw)
  need({str(p.relative_to(work)) for p in work.rglob('*') if p.is_file() or p.is_symlink()}==set(PATHS),'staging scope')
 apply(0);apply(1);need(hashes()==ACTUAL,'actual36 old exact paths');apply(2);need(hashes()==LEGACY,'actual legacy cold-count paths');old=read()
 apply(3);apply(4);need(hashes()==COMBINED,'exact combined paths');new=read()
 apply(4,True);apply(3,True);need(read()==old,'exact reverse')
 apply(4);apply(3);need(read()==new,'exact opposite order')
 apply(3,True);apply(4,True);need(read()==old,'exact opposite reverse')
 for v in VARIANTS:
  folder=out/v;folder.mkdir(mode=0o700)
  for n,b in (old if v=='legacy' else new).items():(folder/Path(n).name).write_bytes(b)
  for n in (ADAPTER,F03 if v=='f03' else F02):(folder/Path(n).name).write_bytes(exact(repo,FIXTURE,n,FIXTURE_PINS[n]))
  prepared(folder,v)
 # Remove only the known two isolated patch files and their directory.
 for n in PATHS:(work/n).unlink()
 (work/'DuoReader').rmdir();work.rmdir()
 need({p.name for p in out.iterdir()}==set(VARIANTS),'exact stage root')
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
 args=['xcrun','--sdk','macosx','swiftc','-swift-version','5','-sdk',sdk,'-parse-as-library']
 if v!='f03':args+=['-O','-D','F02_SNAPSHOT_MAIN']
 else:args+=['-Onone']
 return args+[str(folder/n) for n in ('CollectionPassages.swift','PassageIndex.swift',Path(ADAPTER).name,Path(F03 if v=='f03' else F02).name)]+['-lsqlite3','-o',str(binary)]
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
   need(platform.system()=='Darwin' and platform.machine()=='arm64' and os.environ.get('DEVELOPER_DIR')==DEVELOPER,'exact Apple Silicon and developer selection')
   raw=exact(repo,'HEAD',COLLECT,COLLECT_SHA);m=types.ModuleType('f02_f03_bounded');m.__file__=str(repo/COLLECT);exec(compile(raw,m.__file__,'exec'),m.__dict__)
   def command(label,args,seconds):
    left=deadline-time.monotonic();need(left>0,'host deadline')
    p=m.bounded_run(args,timeout=min(seconds,left),check=False,capture_output=True,text=True)
    ledger.record(label,p);need(p.returncode==0,'actual '+label+' command failed')
    return p.stdout.decode('utf-8','strict')
   need(command('xcode',['xcodebuild','-version'],30).strip()==XCODE,'exact Xcode27.3/27C47')
   developer=command('developer-realpath',[sys.executable,'-I','-B','-c',RESOLVE_DEVELOPER,DEVELOPER],30).removesuffix('\n');need(developer_valid(developer),'exact selected developer realpath')
   sdk=command('sdk-path',['xcrun','--sdk','macosx','--show-sdk-path'],30).removesuffix('\n');need(sdk_valid(sdk,developer),'exact selected macOS SDK path and developer realpath')
   version=command('sdk-version',['xcrun','--sdk','macosx','--show-sdk-version'],30).removesuffix('\n');need(version==SDK_VERSION,'exact macOS SDK version')
   swift=command('swift-version',['xcrun','--sdk','macosx','swiftc','--version'],30).strip();need(swift_valid(swift),'actual Apple arm64 Swift version')
   ledger.finish()
   ledger.phase('source');src=scratch/'sources'
   data=command('prepare',[sys.executable,'-I','-B',str(Path(__file__).resolve()),'prepare','--repo',str(repo),'--out',str(src)],180)
   need(data==canon(provenance()).decode()+'\n','exact actual source preparation');ledger.finish()
   hashes={}
   for v in VARIANTS:
    folder=src/v;binary=scratch/(v+'-host')
    ledger.phase('compile-'+v);prepared(folder,v);need(not binary.exists(),'fresh binary')
    command('compile',compiler_args(folder,binary,sdk,v),300)
    need(command('arch',['xcrun','lipo','-archs',str(binary)],30).strip()=='arm64','actual binary architecture')
    data=regular(binary,128<<20);need(os.access(binary,os.X_OK),'actual executable');hashes[v]=sha(data);prepared(folder,v)
    ledger.rows[-1]['binarySHA256']=hashes[v];ledger.finish()
    ledger.phase('run-'+v);need(sha(regular(binary,128<<20))==hashes[v],'actual binary before run')
    output=command('execute',[str(binary)]+(['--legacy-counterexample'] if v=='legacy' else []),120)
    need(output==MARKERS[v]+'\n','exact actual host marker')
    need(sha(regular(binary,128<<20))==hashes[v],'actual binary after run');prepared(folder,v)
    ledger.rows[-1]['binarySHA256']=hashes[v];ledger.finish()
   ledger.phase('validate-result');need(len(set(hashes.values()))==len(VARIANTS) and time.monotonic()<deadline,'distinct actual binaries and host deadline')
   result=dict(scope=SCOPE,source=provenance(),binarySHA256=hashes,markers=MARKERS,legacyCounterexample=True,f02VerifiedSnapshot=True,f03AdmittedCap=True,actualAppleSwift=True)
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
