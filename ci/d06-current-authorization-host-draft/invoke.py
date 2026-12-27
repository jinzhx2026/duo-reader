"""Exact D06 old/new extracted Apple-host scope regressions; no OS or app."""
import argparse,base64,hashlib,json,os,platform,re,stat,subprocess as sp,sys,time,types
from pathlib import Path
SCHEMA='D06-EXTRACTED-CURRENT-AUTHORIZATION-HOST-1'
SCOPE='actual-extracted-Swift-source-scope-permit-synthetic-authorization-not-OS-or-app'
DIR='ci/d06-current-authorization-host-draft'
SOURCE='ci/d06-current-authorization-draft';FREEZE='fdafc078fed6e1336721f932617e8aae893d29aa';TREE='72cc7da65006e3f11b05d238b624172be4426e32'
PINS={'README.md':'e886a9822fc3751af03f24eb9ece09ba707edd039376541da4401fce5723b272','authorization-projection.patch':'819d79e860f93ea61e10bf7c5ede3dc59c37d6e2539b89d40a1cdb41a7b0c631','test_source.py':'0d8aea43a67222246cf211b89f4cfe08090155a7727590461bce857fa33cd1fa','AuthorizationProjectionChecks.swift':'1f075d77bdbb176a92bebac9f814b1ade84a2b7efb65c80dc5ccb5375a95a42a'}
V2='768fd688631335f88d94c93edb14aa2e116ff529';V2_TREE='f8fc51bbe168398ff8458357111fd77a73e197ee'
V2_INVOKE='ci/f02-f03-host-execution-v2-draft/invoke.py';V2_SHA='e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d'
HARNESS='AuthorizationHostCheck.swift';HARNESS_SHA='dda4e7e41120245f8e64eff3016da87981d73d9412610e7bd0235da175006d78'
OLD='e981c99667f4945fb9ddca412e7e9672f5bae62579072ee56ec86f4fa640a3ae';NEW='f7d0598062cb8e100f6cf493355d91496e4b8308bc835162abe41a39fbfc522d'
EXTRACTED={'legacy':'587790047c90198e0966a846dad07c080941c4f38c1a48eeea2cd13848d852b5','candidate':'448f11235f2eb772caadbf996ed9f309dbe555ad0c3914117d987ecdedcb7de0'}
COLLECT='ci/exact-uuid-cleanup-v2-draft/cleanup.py';COLLECT_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
DEVELOPER='/Applications/Xcode_27.3.app/Contents/Developer'
DEVELOPER_RC='/Applications/Xcode_27.3_Release_Candidate.app/Contents/Developer'
SDK_VERSION='27.3'
SDK_SUFFIX='/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk'
RESOLVE_DEVELOPER='import sys; from pathlib import Path; p=Path(sys.argv[1]).resolve(strict=True); assert p.is_dir(); print(p)'
XCODE='Xcode 27.3\nBuild version 27C47'
VARIANTS=('legacy','candidate')
MARKERS={'legacy':'D06_EXTRACTED_LEGACY_STALE_AUTHORIZATION_ALLOWED_OBSERVED','candidate':'D06_EXTRACTED_CURRENT_AUTHORIZATION_SCOPE_GUARD_OK','injection':'D06_EXTRACTED_EXPLICIT_REGION_INJECTION_BRANCH_MODEL_OK'}
PHASES=('toolchain','source','compile-legacy','run-legacy','compile-candidate','run-candidate','validate-result')
COMMANDS={'toolchain':('xcode','developer-realpath','sdk-path','sdk-version','swift-version'),'source':('prepare',),'validate-result':(),'compile-legacy':('compile','arch'),'run-legacy':('execute',),'compile-candidate':('compile','arch'),'run-candidate':('execute','injection')}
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
 for ref,t in ((FREEZE,TREE),(V2,V2_TREE)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==t,'exact source freeze');git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 need(git(repo,'ls-tree','-r','HEAD','--',SOURCE)==git(repo,'ls-tree','-r',FREEZE,'--',SOURCE),'exact D06 source package')
 for n,h in PINS.items():exact(repo,FREEZE,SOURCE+'/'+n,h)
 exact(repo,V2,V2_INVOKE,V2_SHA);exact(repo,'HEAD',COLLECT,COLLECT_SHA)
 exact(repo,'HEAD',DIR+'/'+HARNESS,HARNESS_SHA)
def provenance():
 return dict(actualOld=OLD,candidate=NEW,extracts=EXTRACTED,harnessSHA256=HARNESS_SHA,sourceFreeze=FREEZE,scope='exact-old-new-SourcePolicy-permit-and-scope-methods-synthetic-status-fields')
def expected_inputs(v):
 return {'RegionHarness.swift':EXTRACTED[v],HARNESS:HARNESS_SHA}
def prepared(folder,v):
 wanted=expected_inputs(v)
 need(folder.is_dir() and folder.resolve()==folder and {p.name for p in folder.iterdir()}==set(wanted),'exact staged fixture inventory')
 need({n:sha(regular(folder/n)) for n in wanted}==wanted,'exact staged actual source bytes')
def extracted(raw,variant,source_module):
 text=raw.decode();need(variant in VARIANTS,'exact variant')
 rules=source_module.extract(raw)
 auth=text[text.index('    private var authorized: Bool {'):text.index('    #if targetEnvironment(simulator)\n    let testingChanges')]
 methods=text[text.index('    private func downloadScope(system: String?)'):text.index('    private func applyPath(')]
 display=text[text.index('    private var scope: CatalogScope {'):text.index('    private var directSources: [BookSource] {')]
 need(auth.count('manager.authorizationStatus')==2 and 'downloadEligibility' in methods and 'locator.shopReady' in display,'exact actual source extraction')
 stubs='''\n// Synthetic host-only state carrier, not CLLocationManager or SwiftUI.
enum SyntheticAuthorizationStatus: Equatable { case notDetermined, denied, restricted, authorizedWhenInUse, authorizedAlways, unknown }
struct SyntheticManager { let authorizationStatus: SyntheticAuthorizationStatus }
enum SyntheticPhase: Equatable { case active, inactive }
struct SyntheticLocator {
    let manager: SyntheticManager
    let country: String?
    let checking: Bool
    let shop: String?
    let online: Bool?
    let shopReady: Bool
    let generation: Int
    let session: Int
    let testingChanges: Bool
'''
 tail='''}
struct SyntheticSourceLibrary {
    let locator: SyntheticLocator
    let phase: SyntheticPhase
    let fallbackRegion: String?
'''+display+'''    var observedScope: CatalogScope { scope }
}
'''
 if variant=='candidate':
  marker='    var authorizedSourceCountry: String? {\n';start=auth.index(marker);body=auth[start:]
  # Preserve the actual production getter with its original inactive Mac
  # conditional. Separately model only its explicit branch body for tests.
  begin=body.index('        #if targetEnvironment(simulator)\n')
  end=body.index('        #endif\n',begin)
  injected=body[:begin]+body[begin+len('        #if targetEnvironment(simulator)\n'):end]+body[end+len('        #endif\n'):]
  tail+='''// Explicit simulator branch-body synthetic model only, no simulator.
struct SyntheticExplicitInjectionProjection {
    let country: String?
    let testingChanges: Bool
    let authorized: Bool
'''+injected+'}\n'
 else:need('authorizedSourceCountry' not in auth+methods+display,'actual old source gap')
 return rules+(stubs+auth+methods+tail).encode()
def source(repo,out):
 repo,out=map(lambda p:Path(p).resolve(),(repo,out))
 need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out) and out.parent.is_dir(),'fresh disjoint stage')
 input_guard(repo);raw=exact(repo,FREEZE,SOURCE+'/test_source.py',PINS['test_source.py'])
 m=types.ModuleType('d06_projection_exact_source');m.__file__=str(repo/SOURCE/'test_source.py');exec(compile(raw,m.__file__,'exec'),m.__dict__)
 ref=git(repo,'rev-parse','HEAD').decode().strip()
 old,new=m.fixture(repo,ref,exact(repo,FREEZE,SOURCE+'/authorization-projection.patch',PINS['authorization-projection.patch']))
 need(sha(old)==OLD and sha(new)==NEW,'exact actual old/new SourcePolicy')
 harness=exact(repo,'HEAD',DIR+'/'+HARNESS,HARNESS_SHA);out.mkdir(mode=0o700)
 for variant,data in zip(VARIANTS,(old,new)):
  folder=out/variant;folder.mkdir(mode=0o700);generated=extracted(data,variant,m)
  need(sha(generated)==EXTRACTED[variant],'exact generated region adapter')
  (folder/'RegionHarness.swift').write_bytes(generated);(folder/HARNESS).write_bytes(harness);prepared(folder,variant)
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
 args=['xcrun','--sdk','macosx','swiftc','-swift-version','5','-Onone','-sdk',sdk,'-parse-as-library']
 if v=='candidate':args+=['-D','D06_CANDIDATE']
 return args+[str(folder/n) for n in ('RegionHarness.swift',HARNESS)]+['-o',str(binary)]
def result_for(hashes):
 return dict(scope=SCOPE,source=provenance(),binarySHA256=hashes,markers=MARKERS,legacyStaleAuthorizationCounterexample=True,currentAuthorizationGuard=True,explicitInjectionBranchModel=True,actualAppleSwift=True,actualOSPermission=False,actualSimulator=False,actualApp=False)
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
   ledger.phase('toolchain');input_guard(repo)
   need(platform.system()=='Darwin' and platform.machine()=='arm64' and os.environ.get('DEVELOPER_DIR')==DEVELOPER,'exact Apple Silicon and developer selection')
   raw=exact(repo,'HEAD',COLLECT,COLLECT_SHA);m=types.ModuleType('d06_authorization_bounded');m.__file__=str(repo/COLLECT);exec(compile(raw,m.__file__,'exec'),m.__dict__)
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
    output=command('execute',[str(binary)]+(['-d06PermissionAudit'] if v=='candidate' else []),120)
    need(output==MARKERS[v]+'\n','exact actual host marker')
    if v=='candidate':
     need(sha(regular(binary,128<<20))==hashes[v],'actual binary before explicit injection model');prepared(folder,v)
     output=command('injection',[str(binary),'-regionProof'],120)
     need(output==MARKERS['injection']+'\n','exact actual explicit injection branch model marker')
    need(sha(regular(binary,128<<20))==hashes[v],'actual binary after run');prepared(folder,v)
    ledger.rows[-1]['binarySHA256']=hashes[v];ledger.finish()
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
 p=argparse.ArgumentParser();p.add_argument('mode',nargs='?',choices=('prepare',));p.add_argument('--repo',type=Path,required=True);p.add_argument('--scratch',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args()
 if a.mode=='prepare':
  os.umask(0o077);print(canon(source(a.repo,a.out)).decode())
 else:
  need(a.scratch is not None and a.run and a.commit,'actual runner identity');raise SystemExit(run(a.repo,a.scratch,a.out,a.run,a.commit))
