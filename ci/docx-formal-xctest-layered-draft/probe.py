"""Dormant layered standalone XCTest frontend diagnostic; no product/simulator/upload."""
import argparse,hashlib,json,os,platform,re,subprocess as sp,sys,tempfile,types
from pathlib import Path
ACT='fd7b53177203bb41444d5c0438a93a1f247d69e1';ACT_TREE='ae56f5cce273b97fe30d1e663f2ca442ace526a7'
ACT_PARENT='35067e60c03c5f4ccfb4131a9ea16894f969ff87';WORKFLOW='.github/workflows/duo-docx-formal-sdk-typecheck-v5.yml';WORKFLOW_SHA='34d5bd6a91fdba6c5e9c9bed201edc35c76adbaeac0413a11bb07d961592daf4'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60';BASE_TREE='bee549ee1df1ceaa7c6ca7d27088e8b2815ab907'
FORMAL='acb5fff4ac4aec6ff55da442046690c7e52bf599';FORMAL_TREE='e9da0a5b822f50a66760c8b003569006af2b56e8';HELPER='ci/docx-formal-baseline-verification-draft/hosted_scope.py';HELPER_SHA='5c3ab7f5f2bb8bec8bc41b70a9281c61541562c96f8a1e65b67b71c6e1e40c73'
HIST='8fe7590adc0fdedff1262916dce9e0383658c656';HIST_TREE='6347e90362c23739736b94400430a459b7a144ba';HIST_WF='.github/workflows/duo-docx-anchor-joint-restore-d09.yml';HIST_WF_SHA='28b0dfdf472a04954ced300f52ad132740ad60cba4f411d2970b50c819e8fc92'
OLD_ACT='4aa692301e70d4169c569963324a4852dd2e34fd';OLD_TREE='95c464d567cd9917415ed23f172c9fe2fd125be4'
OLD_SHA='e39982fb4b8e7dee3f06fc69df601c95a07c9b9cd1e2d6082c2c06b63d22e96f';NEW_SHA='419fe20bf1651dc3f2d8ff022109ba6f9f516a1b41c9c73a6534078376ac79d1'
STRICT='ci/duo-pose-afterboot-retry-draft/run.py';STRICT_SHA='9adc991d3d3691675c7815f69a936ec899c5d732b556507b3ebb4730c42e311b';STRICT_REF='9fa185f46f262776da22faec6cbe62d9a0375069';STRICT_TREE='c43b62f38400ceef5674100239debd16bee65011'
CLEAN='ci/exact-uuid-cleanup-v2-draft/cleanup.py';CLEAN_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f';CLEAN_REF='4f61b74c1a2007704b92fcc0c60e0e29fc97619a';CLEAN_TREE='2a32ec7392d53eedaabf1041d0f5aa0e8e380ff5'
DEVELOPER='/Applications/Xcode_27.3.app/Contents/Developer'
FLAGS=['xcrun','--sdk','iphonesimulator','swiftc','-swift-version','5','-target','arm64-apple-ios27.3-simulator']
PHASES=('swift-frontend','xctest-import','xcui-types','historical-driver','renamed-driver')
TIMEOUTS=(30,45,45,75,75)
PROBES=(b'struct FrontendAdmission { let value: Int }\n',b'import XCTest\nprivate let testType: XCTestCase.Type = XCTestCase.self\n',b'import XCTest\nprivate func uiTypes(_ app: XCUIApplication, _ element: XCUIElement, _ vector: CGVector) { _ = (app, element, vector) }\n')
CATEGORIES=('pass','module-not-found','module-load-or-dependency','source-diagnostic','compiler-crash','timeout-owned-child-exited','owned-child-exit-unconfirmed','output-limit','command-error','unknown-diagnostic')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120,stderr=sp.DEVNULL)
def ref(repo,commit,tree):
 need(git(repo,'rev-parse',commit+'^{tree}').decode().strip()==tree,'exact historical tree');git(repo,'merge-base','--is-ancestor',commit,'HEAD')
def exact(repo,commit,tree,path,digest):
 ref(repo,commit,tree);p=repo/path;raw=p.read_bytes()
 need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and sha(raw)==digest and raw==git(repo,'show',commit+':'+path)==git(repo,'show','HEAD:'+path),'exact tracked public input')
 return raw
def load(raw,path):
 m=types.ModuleType('isolated_docx_layered_'+path.stem);m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);return m
def preflight(repo):
 repo=Path(repo).resolve()
 wf=exact(repo,ACT,ACT_TREE,WORKFLOW,WORKFLOW_SHA)
 need(git(repo,'show','-s','--format=%P',ACT).decode().strip()==ACT_PARENT and git(repo,'diff-tree','--no-commit-id','--name-status','-r',ACT).decode().strip()=='A\t'+WORKFLOW,'exact owner previous activation')
 need(b'DOCX SDK TYPECHECK EXACT SDK VERIFIED' in wf and b'phase=XCTEST' in wf and b' -typecheck "$work/DOCXFormalBaselineRestoreTests.swift"' in wf,'exact previous standalone command')
 ref(repo,BASE,BASE_TREE);ref(repo,OLD_ACT,OLD_TREE);exact(repo,HIST,HIST_TREE,HIST_WF,HIST_WF_SHA)
 need(not git(repo,'diff','--name-status',BASE,'HEAD','--','DuoReader','Config','Share','DuoReaderUITests','project.yml'),'formal product unchanged')
 helper=exact(repo,FORMAL,FORMAL_TREE,HELPER,HELPER_SHA);need(helper.count(b'import yaml\n')==1,'exact pure generator')
 m=load(helper.replace(b'import yaml\n',b'',1),repo/HELPER);new=m.candidate(repo)
 a=b'final class DOCXRootTests:';b=b'final class DOCXFormalBaselineRestoreTests:'
 need(new.count(b)==1 and new.count(a)==0 and sha(new)==NEW_SHA,'exact renamed test source')
 old=new.replace(b,a,1)
 need(sha(old)==OLD_SHA and old.replace(a,b,1)==new and [x for x in new.splitlines() if x.startswith(b'import ')]==[b'import XCTest'],'exact historical class-only transform')
 strict=load(exact(repo,STRICT_REF,STRICT_TREE,STRICT,STRICT_SHA),repo/STRICT)
 runner=strict.strict_bounded(exact(repo,CLEAN_REF,CLEAN_TREE,CLEAN,CLEAN_SHA))
 # All filenames fixed; all code is public synthetic, no user files.
 sources=PROBES+(old,new)
 need(len(sources)==len(PHASES),'exact five diagnostic layers')
 return sources,runner
def canonical(developer,sdk):
 d=Path(developer).resolve(strict=True);root=(d/'Platforms/iPhoneSimulator.platform/Developer/SDKs').resolve(strict=True)
 need(d.is_dir() and root.is_dir() and root.is_relative_to(d) and Path(sdk).is_absolute(),'exact canonical SDK root')
 expected=(root/'iPhoneSimulator.sdk').resolve(strict=True);actual=Path(sdk).resolve(strict=True)
 need(expected.is_dir() and expected.parent==root and actual==expected,'exact canonical SDK binding')
 frameworks=(d/'Platforms/iPhoneSimulator.platform/Developer/Library/Frameworks').resolve(strict=True)
 need(frameworks.is_dir() and frameworks.is_relative_to(d) and (frameworks/'XCTest.framework').is_dir() and (frameworks/'XCTest.framework').resolve(strict=True)==frameworks/'XCTest.framework','exact canonical XCTest framework')
 return str(d),str(actual),str(frameworks)
def admit(run):
 need(os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_ENVIRONMENT')=='github-hosted' and not os.environ.get('RUNNER_DEBUG') and platform.system()=='Darwin' and platform.machine()=='arm64','explicit exact hosted Apple environment')
 os.environ['DEVELOPER_DIR']=DEVELOPER
 def query(args):
  p=run(args,timeout=30,check=False,capture_output=True,text=True);need(p.returncode==0 and type(p.stdout) is bytes,'exact toolchain query')
  return p.stdout.decode('utf8','strict').strip()
 need(query(['xcodebuild','-version'])=='Xcode 27.3\nBuild version 27C47' and query(['xcrun','--sdk','iphonesimulator','--show-sdk-version'])=='27.3','exact Xcode/SDK version')
 d,sdk,frameworks=canonical(DEVELOPER,query(['xcrun','--sdk','iphonesimulator','--show-sdk-path']))
 os.environ['DEVELOPER_DIR']=d
 return sdk,frameworks
def classify(p,source):
 need(type(p.returncode) is int and type(p.stdout) is type(p.stderr) is bytes and max(len(p.stdout),len(p.stderr))<=1<<20,'bounded compiler evidence')
 raw=(p.stdout+b'\n'+p.stderr).decode('utf8','replace')
 # Fixed observed diagnostic patterns, not inferred causes.
 module_missing=bool(re.search(r"(?im)^.*error:.*(?:no such module|unable to find module dependency)\b",raw))
 module_load=bool(re.search(r"(?im)^.*error:.*(?:could not build (?:objective-c )?module|failed to build module|failed to load module|unable to load standard library|missing required module)\b",raw))
 crash=p.returncode<0 or bool(re.search(r"(?im)^(?:Stack dump:|Please submit a bug report|swift-frontend crashed)",raw))
 error=bool(re.search(r'(?im)^.*\berror:',raw))
 if p.returncode==0:return 'unknown-diagnostic' if error or crash else 'pass'
 if crash:return 'compiler-crash'
 if module_missing:return 'module-not-found'
 if module_load:return 'module-load-or-dependency'
 if re.search(r'(?m)^'+re.escape(str(source))+r':\d+:\d+: error:',raw):return 'source-diagnostic'
 return 'unknown-diagnostic'
def run_layers(sources,run,sdk,frameworks,root):
 need(tuple(sources[:3])==PROBES and len(sources)==len(PHASES) and sha(sources[3])==OLD_SHA and sha(sources[4])==NEW_SHA,'exact historical/renamed bodies')
 root=Path(root).resolve();need(root.is_dir() and not any(root.iterdir()),'fresh empty private diagnostic work')
 result=[]
 for i,(label,seconds,source) in enumerate(zip(PHASES,TIMEOUTS,sources)):
  # The first 3 layers form a strict prefix, then historical/new comparison.
  # Old source diagnostic alone allows the distinct new source comparison;
  # any other failure blocks all downstream layers.
  if result and result[-1]['category']!='pass' and not (i==4 and result[-1]['category']=='source-diagnostic'):break
  layer=root/label;layer.mkdir(mode=0o700);cache=layer/'modcache';cache.mkdir(mode=0o700)
  p=layer/('DOCXFormalBaselineRestoreTests.swift' if i==4 else 'DOCXRootTests.swift' if i==3 else 'Admission.swift')
  with p.open('xb') as f:f.write(source)
  argv=FLAGS+['-sdk',sdk,'-F',frameworks,'-module-cache-path',str(cache),'-typecheck',str(p)]
  try:
   value=run(argv,timeout=seconds,check=False,capture_output=True,text=True);cat=classify(value,p)
  except sp.TimeoutExpired as exc:cat='timeout-owned-child-exited' if exc.cmd==argv and exc.timeout==seconds else 'command-error'
  except Exception as exc:
   cat='output-limit' if type(exc).__name__=='OutputLimit' else 'owned-child-exit-unconfirmed' if str(exc)=='owned inventory child exit unconfirmed' else 'command-error'
  need(cat in CATEGORIES,'fixed category only');result.append(dict(phase=label,category=cat))
  need(p.read_bytes()==source,'exact unchanged diagnostic test')
 return result
def validate(rows):
 need(type(rows) is list and 1<=len(rows)<=len(PHASES),'bounded diagnostic rows')
 for i,row in enumerate(rows):
  need(type(row) is dict and set(row)=={'phase','category'} and row['phase']==PHASES[i] and row['category'] in CATEGORIES,'fixed sanitized ordered rows')
  if i and rows[i-1]['category']!='pass':need(i==4 and rows[i-1]['category']=='source-diagnostic','downstream layer blocked')
 if len(rows)<len(PHASES):need(rows[-1]['category']!='pass' and not (len(rows)==4 and rows[-1]['category']=='source-diagnostic'),'complete admitted prefix')
 return all(x['category']=='pass' for x in rows) and len(rows)==len(PHASES)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--execute',action='store_true');a=p.parse_args()
 try:
  sources,runner=preflight(a.repo)
  if not a.execute:print('DOCX LAYERED EXACT SOURCE ONLY OK')
  else:
   sdk,frameworks=admit(runner)
   with tempfile.TemporaryDirectory(prefix='docx-xctest-layered-') as work:rows=run_layers(sources,runner,sdk,frameworks,work)
   complete=validate(rows)
   for row in rows:print('DOCX LAYERED '+row['phase']+' '+row['category'])
   print('DOCX LAYERED NO APP OR SIMULATOR');raise SystemExit(0 if complete else 2)
 except Exception:
  print('DOCX LAYERED PREFLIGHT OR EVIDENCE BLOCKED');raise SystemExit(1)
