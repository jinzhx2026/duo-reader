"""Dormant same-host effective XCTest Swift import-path discovery, no app/build/upload."""
import argparse,hashlib,json,os,re,shlex,subprocess as sp,tempfile,types
from pathlib import Path
ACT='58ea9b8f2f5b8d9340d68fe45a81f6f86f12c0e6';ACT_TREE='0ffba2b03510722d0b2aa783673969c9aca0f920';PARENT='986c4868a70b2c26a0300234baf1a434f9b3ccbe'
WORKFLOW='.github/workflows/duo-docx-formal-xctest-assertions-v1.yml';WF_SHA='7db53db7e94f7829123d8bf5d07981328498e0512a3129ca278471a7cc6a84c7'
SOURCE='ci/docx-formal-xctest-assertions-draft/probe.py';SOURCE_REF='fb56b901737e46cb025fb8991ad2921340a34fd8';SOURCE_TREE='0d6d90f22a5405b5d7efbbda281a337b0e495c6b';SOURCE_SHA='1a5d9acffb92b715db59dfd9296554aae42f966495114ff090e1848f5e7f8110'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';FORMAL_PROJECT_SHA='2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82'
TARGET='AssertionSearchContext';PRODUCT='com.apple.product-type.bundle.ui-testing'
PHASES=('swift-frontend','xctest-import','xcui-types');CAPS=(30,45,45);SETTINGS_CAP=45;ASSERTION_CAP=45
PATH_STATUSES=('settings-command-failed','settings-invalid','testing-setting-not-enabled','no-reported-swift-include','unresolved-reported-include','foreign-or-aliased-include','no-compatible-xctest-module','module-metadata-unconfirmed','ambiguous-compatible-xctest-module','unique-compatible-xctest-module')
# Synthetic one target, no source files, build phases, dependencies, app,
# package references or signing. Effective testing search paths are observed,
# not explicitly overridden (Apple documents default for test targets).
PROJECT=b'''// !$*UTF8*$!
{
 archiveVersion = 1;
 classes = {};
 objectVersion = 56;
 objects = {
  A00000000000000000000001 = {isa = PBXProject; buildConfigurationList = A00000000000000000000002; compatibilityVersion = "Xcode 14.0"; developmentRegion = en; hasScannedForEncodings = 0; knownRegions = (en, Base); mainGroup = A00000000000000000000003; productRefGroup = A00000000000000000000004; projectDirPath = ""; projectRoot = ""; targets = (A00000000000000000000005); };
  A00000000000000000000002 = {isa = XCConfigurationList; buildConfigurations = (A00000000000000000000008); defaultConfigurationIsVisible = 0; defaultConfigurationName = Debug; };
  A00000000000000000000003 = {isa = PBXGroup; children = (A00000000000000000000004); sourceTree = "<group>"; };
  A00000000000000000000004 = {isa = PBXGroup; children = (A00000000000000000000006); name = Products; sourceTree = "<group>"; };
  A00000000000000000000005 = {isa = PBXNativeTarget; buildConfigurationList = A00000000000000000000007; buildPhases = (); buildRules = (); dependencies = (); name = AssertionSearchContext; productName = AssertionSearchContext; productReference = A00000000000000000000006; productType = "com.apple.product-type.bundle.ui-testing"; };
  A00000000000000000000006 = {isa = PBXFileReference; explicitFileType = wrapper.cfbundle; includeInIndex = 0; path = AssertionSearchContext.xctest; sourceTree = BUILT_PRODUCTS_DIR; };
  A00000000000000000000007 = {isa = XCConfigurationList; buildConfigurations = (A00000000000000000000009); defaultConfigurationIsVisible = 0; defaultConfigurationName = Debug; };
  A00000000000000000000008 = {isa = XCBuildConfiguration; buildSettings = { SDKROOT = iphonesimulator; }; name = Debug; };
  A00000000000000000000009 = {isa = XCBuildConfiguration; buildSettings = { SDKROOT = iphonesimulator; SUPPORTED_PLATFORMS = iphonesimulator; IPHONEOS_DEPLOYMENT_TARGET = 27.3; SWIFT_VERSION = 5.0; PRODUCT_NAME = "$(TARGET_NAME)"; PRODUCT_BUNDLE_IDENTIFIER = org.example.AssertionSearchContext; CODE_SIGNING_ALLOWED = NO; CODE_SIGNING_REQUIRED = NO; GENERATE_INFOPLIST_FILE = YES; ARCHS = arm64; }; name = Debug; };
 };
 rootObject = A00000000000000000000001;
}
'''
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120,stderr=sp.DEVNULL)
def preflight(repo):
 repo=Path(repo).resolve()
 for ref in (ACT,PARENT,SOURCE_REF,BASE):git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 need(git(repo,'rev-parse',ACT+'^{tree}').decode().strip()==ACT_TREE and git(repo,'show','-s','--format=%P',ACT).decode().strip()==PARENT and git(repo,'diff-tree','--no-commit-id','--name-status','-r',ACT).decode().strip()=='A\t'+WORKFLOW,'exact prior actual assertion activation')
 wf=git(repo,'show',ACT+':'+WORKFLOW);need(sha(wf)==WF_SHA and wf==git(repo,'show','HEAD:'+WORKFLOW),'exact previous workflow unchanged')
 formal=git(repo,'show',BASE+':project.yml');need(sha(formal)==FORMAL_PROJECT_SHA and formal==git(repo,'show','HEAD:project.yml') and b'type: bundle.ui-testing' in formal and b'SWIFT_VERSION: "5.0"' in formal,'exact original hosted target type/Swift')
 p=repo/SOURCE;raw=p.read_bytes()
 need(git(repo,'rev-parse',SOURCE_REF+'^{tree}').decode().strip()==SOURCE_TREE and p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and sha(raw)==SOURCE_SHA and raw==git(repo,'show',SOURCE_REF+':'+SOURCE)==git(repo,'show','HEAD:'+SOURCE),'exact previous assertion source')
 prior=types.ModuleType('docx_assertions_exact_searchpath');prior.__file__=str(p);exec(compile(raw,str(p),'exec'),prior.__dict__)
 lines,old,sources,runner=prior.preflight(repo)
 need(tuple(sources[:3])==old.PROBES and sources[3]==prior.make(False) and old.TIMEOUTS[:3]==CAPS,'exact minimum probes and unqualified six')
 return prior,lines,old,sources[:4],runner
def pairs(items):
 m={}
 for k,v in items:
  need(k not in m,'duplicate settings key');m[k]=v
 return m
def setting_paths(v):
 if v is None:return []
 if type(v) is str:return shlex.split(v,posix=True)
 need(type(v) is list and all(type(x) is str for x in v),'effective path shape')
 return v
def outcome(status,reported=0,compatible=0):
 need(status in PATH_STATUSES and type(reported) is type(compatible) is int and 0<=compatible<=reported<=32,'fixed bounded path outcome')
 return dict(status=status,reported=reported,compatible=compatible)
def discover(raw,sdk,frameworks):
 # No raw path ever emitted. Only direct children of returned effective
 # Swift module search directories are inspected, not broad filesystem walk.
 try:
  need(type(raw) is bytes and 0<len(raw)<=1<<20,'bounded settings JSON')
  rows=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite settings')))
  need(type(rows) is list and len(rows)==1 and rows[0]['target']==TARGET and type(rows[0]['buildSettings']) is dict,'one exact synthetic read-only target')
  x=rows[0]['buildSettings']
  sdk=Path(sdk);platform=sdk.parents[2];developer=platform.parents[1];platform_dev=platform/'Developer'
  need(sdk.is_dir() and sdk.resolve(strict=True)==sdk and platform.name=='iPhoneSimulator.platform' and platform_dev.is_dir() and platform_dev.resolve(strict=True)==platform_dev and developer.is_dir() and developer.resolve(strict=True)==developer,'canonical actual selected platform')
  need(Path(frameworks)==platform_dev/'Library/Frameworks','same prior canonical framework root')
  need(x.get('TARGET_NAME')==TARGET and x.get('PRODUCT_TYPE')==PRODUCT and x.get('PLATFORM_NAME')=='iphonesimulator' and x.get('IPHONEOS_DEPLOYMENT_TARGET')=='27.3' and x.get('SWIFT_VERSION') in ('5','5.0') and x.get('CODE_SIGNING_ALLOWED')=='NO','exact effective synthetic target context')
  need(Path(x['SDKROOT']).is_absolute() and Path(x['SDKROOT']).resolve(strict=True)==sdk and Path(x['PLATFORM_DIR']).is_absolute() and Path(x['PLATFORM_DIR']).resolve(strict=True)==platform,'exact effective SDK/platform')
  if 'DEVELOPER_DIR' in x:need(Path(x['DEVELOPER_DIR']).resolve(strict=True)==developer,'same selected developer')
  if x.get('ENABLE_TESTING_SEARCH_PATHS')!='YES':return outcome('testing-setting-not-enabled'),None
  included=setting_paths(x.get('SWIFT_INCLUDE_PATHS'))+setting_paths(x.get('SWIFT_SYSTEM_INCLUDE_PATHS'))
  need(len(included)<=32 and all(type(v) is str and 0<len(v)<=4096 for v in included),'bounded reported settings')
 except (ValueError,KeyError,IndexError,TypeError,OSError,RuntimeError):return outcome('settings-invalid'),None
 if not included:return outcome('no-reported-swift-include'),None
 count=len(set(included));unique=set();compatible=[]
 for text in included:
  p=Path(text)
  if not p.is_absolute() or any(ch in text for ch in ('$','~','*','?','[')) or '..' in p.parts:return outcome('unresolved-reported-include',count),None
  try:physical=p.resolve(strict=True)
  except (OSError,RuntimeError):return outcome('unresolved-reported-include',count),None
  # No foreign or aliased directories; require physically canonical exact
  # platform-owned location and exclude the already provided -F location.
  if p!=physical or not p.is_relative_to(platform_dev) or p==Path(frameworks):return outcome('foreign-or-aliased-include',count),None
  if not p.is_dir():return outcome('unresolved-reported-include',count),None
  if p in unique:continue
  unique.add(p)
  module=p/'XCTest.swiftmodule'
  if module.is_symlink():return outcome('foreign-or-aliased-include',count),None
  if not module.exists():continue
  try:
   if not module.is_dir() or module.resolve(strict=True)!=module:return outcome('foreign-or-aliased-include',count),None
   # Only exact arm64 iOS Simulator public Swift module/interface files,
   # not device, macOS, private interface or a mere dylib.
   valid=[]
   for name in ('arm64-apple-ios-simulator.swiftmodule','arm64-apple-ios-simulator.swiftinterface'):
    q=module/name
    if q.is_symlink():return outcome('foreign-or-aliased-include',count),None
    if q.exists():
     if q.resolve(strict=True)!=q or not q.is_file() or q.stat().st_size<=0:return outcome('foreign-or-aliased-include',count),None
     if name.endswith('.swiftinterface'):
      if q.stat().st_size>1<<20:return outcome('module-metadata-unconfirmed',count),None
      with q.open('rb') as f:prefix=f.read(16384)
      flags=[line for line in prefix.decode('utf8','replace').splitlines() if line.startswith('// swift-module-flags:')]
      if len(flags)!=1 or not re.search(r'(?:^| )-module-name XCTest(?: |$)',flags[0]) or not re.search(r'(?:^| )-target arm64-apple-ios(?:[0-9.]+)?-simulator(?: |$)',flags[0]):return outcome('module-metadata-unconfirmed',count),None
     valid.append(q)
   if valid:compatible.append(p)
  except (OSError,RuntimeError):return outcome('unresolved-reported-include',count),None
 if not compatible:return outcome('no-compatible-xctest-module',count),None
 if len(compatible)!=1:return outcome('ambiguous-compatible-xctest-module',count,len(compatible)),None
 return outcome('unique-compatible-xctest-module',count,1),compatible[0]
def typed(old,runner,argv,path,seconds):
 try:
  result=runner(argv,timeout=seconds,check=False,capture_output=True,text=True);return old.classify(result,path),result
 except sp.TimeoutExpired as exc:return ('timeout-owned-child-exited' if exc.cmd==argv and exc.timeout==seconds else 'command-error'),None
 except Exception as exc:return ('output-limit' if type(exc).__name__=='OutputLimit' else 'owned-child-exit-unconfirmed' if str(exc)=='owned inventory child exit unconfirmed' else 'command-error'),None
def settings_command(project):
 return ['xcodebuild','-project',str(project),'-target',TARGET,'-configuration','Debug','-sdk','iphonesimulator','-showBuildSettings','-json','-disableAutomaticPackageResolution','-skipPackageUpdates','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=NO','CODE_SIGNING_REQUIRED=NO','ARCHS=arm64','ONLY_ACTIVE_ARCH=NO']
def run(prior,lines,old,sources,runner,sdk,frameworks,root):
 need(tuple(sources[:3])==old.PROBES and sources[3]==prior.make(False),'exact prior minimal and unqualified six')
 root=Path(root).resolve();need(root.is_dir() and not any(root.iterdir()),'fresh retained public scratch')
 rows=[]
 def phase(label,source,seconds,include=None):
  layer=root/label;layer.mkdir(mode=0o700);cache=layer/'modcache';cache.mkdir(mode=0o700);p=layer/'Admission.swift'
  with p.open('xb') as f:f.write(source)
  argv=old.FLAGS+['-sdk',sdk,'-F',frameworks]
  if include is not None:argv+=['-I',str(include)]
  argv+=['-module-cache-path',str(cache),'-typecheck',str(p)]
  category,result=typed(old,runner,argv,p,seconds);need(category in old.CATEGORIES and p.read_bytes()==source,'exact diagnostic source and category')
  row=dict(phase=label,category=category)
  if include is not None and result is not None:
   try:
    z=prior.validate_summary(lines,prior.summarize(lines,result,p,source));need(category!='source-diagnostic' or z['assertionSiteErrors']+z['contextErrors']>0,'actual public assertion line metadata');row['localization']=dict(status='localized',summary=z)
   except ValueError:row['localization']=dict(status='bounded-summary-rejected')
  rows.append(row)
 for label,source,seconds in zip(PHASES,sources[:3],CAPS):
  phase(label,source,seconds)
  if rows[-1]['category']!='pass':return rows,None
 project=root/'SettingsOnly.xcodeproj';project.mkdir(mode=0o700);pbx=project/'project.pbxproj'
 with pbx.open('xb') as f:f.write(PROJECT)
 try:
  result=runner(settings_command(project),timeout=SETTINGS_CAP,check=False,capture_output=True,text=True)
  if type(result.returncode) is not int or result.returncode!=0 or type(result.stdout) is not bytes or type(result.stderr) is not bytes or max(len(result.stdout),len(result.stderr))>1<<20:discovery,include=outcome('settings-command-failed'),None
  else:discovery,include=discover(result.stdout,sdk,frameworks)
 except Exception:discovery,include=outcome('settings-command-failed'),None
 need(pbx.read_bytes()==PROJECT,'unchanged synthetic project')
 if include is not None:phase('unqualified-with-verified-include',sources[3],ASSERTION_CAP,include)
 return rows,discovery
def validate(prior,lines,old,rows,discovery):
 need(type(rows) is list and 1<=len(rows)<=4,'bounded admitted rows')
 for i,row in enumerate(rows):
  expected=PHASES[i] if i<3 else 'unqualified-with-verified-include'
  need(type(row) is dict and set(row) in ({'phase','category'},{'phase','category','localization'}) and row['phase']==expected and row['category'] in old.CATEGORIES,'fixed phase/category')
  if i:need(rows[i-1]['category']=='pass','same-host strict minimum prefix')
  if 'localization' in row:
   z=row['localization'];need(i==3 and type(z) is dict and (set(z)=={'status'} and z['status']=='bounded-summary-rejected' or set(z)=={'status','summary'} and z['status']=='localized'),'fixed actual assertion detail')
   if z['status']=='localized':prior.validate_summary(lines,z['summary'])
  elif i==3:need(row['category'] in ('timeout-owned-child-exited','owned-child-exit-unconfirmed','output-limit','command-error'),'actual compiler result requires localization disposition')
 if discovery is not None:
  need(len(rows)>=3 and all(x['category']=='pass' for x in rows[:3]) and type(discovery) is dict and set(discovery)=={'status','reported','compatible'} and discovery==outcome(discovery['status'],discovery['reported'],discovery['compatible']),'actual fixed discovery after minimum')
  ready=discovery['status']=='unique-compatible-xctest-module';need((len(rows)==4)==ready and (not ready or discovery['compatible']==1),'only unique verified directory can admit comparison')
 else:need(len(rows)<=3 and rows[-1]['category']!='pass','blocked prefix without discovery')
 return len(rows)==4 and rows[-1]['category']=='pass'
def emit(prior,lines,old,rows,discovery):
 complete=validate(prior,lines,old,rows,discovery)
 for row in rows[:3]:print('DOCX SEARCHPATH '+json.dumps(row,sort_keys=True,separators=(',',':')))
 if discovery is not None:print('DOCX SEARCHPATH '+json.dumps(discovery,sort_keys=True,separators=(',',':')))
 if len(rows)==4:print('DOCX SEARCHPATH '+json.dumps(rows[3],sort_keys=True,separators=(',',':')))
 print('DOCX SEARCHPATH NO APP OR SIMULATOR; EPHEMERAL SCRATCH RETAINED')
 return 0 if complete else 2
class RetainedTemporaryDirectory:
 def __init__(self,suffix=None,prefix=None,dir=None):self.name=tempfile.mkdtemp(suffix=suffix,prefix=prefix,dir=dir)
 def __enter__(self):return self.name
 def __exit__(self,*_):return False
 def cleanup(self):pass
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--execute',action='store_true');a=p.parse_args()
 try:
  if a.execute:tempfile.TemporaryDirectory=RetainedTemporaryDirectory
  prior,lines,old,sources,runner=preflight(a.repo)
  if not a.execute:print('DOCX SEARCHPATH EXACT SOURCE ONLY OK')
  else:
   sdk,frameworks=old.admit(runner);work=tempfile.mkdtemp(prefix='docx-searchpath-')
   rows,discovery=run(prior,lines,old,sources,runner,sdk,frameworks,work);raise SystemExit(emit(prior,lines,old,rows,discovery))
 except Exception:print('DOCX SEARCHPATH PREFLIGHT OR EVIDENCE BLOCKED; EPHEMERAL SCRATCH RETAINED');raise SystemExit(1)
