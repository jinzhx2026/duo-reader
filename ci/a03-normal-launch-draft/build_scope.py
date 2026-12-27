"""Exact A03 normal-launch source/prepare and actual raw compiler-record evidence gate."""
import argparse,hashlib,importlib.util,json,os,re,stat,subprocess as sp,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
MANIFEST_SHA='00a7310458244f57da23cd2769de179f868ee3f42117e49cab58f60cb894358c'
FORMAL='1cede001a6f0767e31b81f4980e47b206ff31c60'
FREEZE='68ea69846222a7edf5a37ee611438b54caa545ec';TREE='2b7d394ec6fe0976af4365b70fc7a6394f3a81b1'
SCOPE=('DuoReader','Config','Share','DuoReaderUITests','project.yml')
SRC='ci/a03-minimal-formal-integration-draft'
TEST='DuoReaderUITests/A03NormalLaunchUITests.swift'
GEN='ci/archive-live-generated-v5-draft/generated.py';FL='ci/strict-swift-filelist-draft/filelist.py'
PLISTS={'Config/Reader.plist','Config/Share.plist'};PBX='DuoReader.xcodeproj/project.pbxproj'
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120,umask=0o022)
def regular(p):
 s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1,'unsafe source');return p.read_bytes()
def manifest():
 raw=regular(HERE/'manifest.json');need(sha(raw)==MANIFEST_SHA,'exact source manifest')
 m=json.loads(raw);need(m['candidateFreeze']==FREEZE and m['candidateTree']==TREE and m['formalBase']==FORMAL and m['sourceOnly'] is True and m['actualNative'] is False and m['testPath']==TEST,'exact source-only case');return m
def module(repo,path,pins):
 p=repo/path;need(sha(regular(p))==pins[path],'exact module bytes '+path)
 s=importlib.util.spec_from_file_location('a03_normal_'+Path(path).stem,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def source_contract(repo,ref):
 repo=Path(repo).resolve();m=manifest()
 need(re.fullmatch('[a-f0-9]{40}',ref) is not None and git(repo,'rev-parse',ref).decode().strip()==ref,'exact ref')
 need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'official freeze tree');git(repo,'merge-base','--is-ancestor',FREEZE,ref)
 need(git(repo,'ls-tree',ref,'--',*SCOPE)==git(repo,'ls-tree',FORMAL,'--',*SCOPE),'formal product tree drift')
 for n,h in m['supportPins'].items():
  need(sha(git(repo,'show',FREEZE+':'+n))==sha(git(repo,'show',ref+':'+n))==sha(regular(repo/n))==h,'exact support pin '+n)
 test=regular(HERE/'A03NormalLaunchUITests.swift');need(sha(test)==m['testSHA'],'exact normal XCTest')
 names={n for n in git(repo,'ls-tree','-r','--name-only',FORMAL,'--','DuoReader','DuoReaderUITests','Config','Share').decode().splitlines() if n.endswith('.swift')}|{TEST}
 exact={n:sha(git(repo,'show',FORMAL+':'+n)) for n in names-{TEST}};exact.update(m['changedProduct']);exact[TEST]=sha(test)
 need(exact==m['sources'] and len(exact)==91,'exact complete prepared Swift inventory')
 targets={'DuoReader':sorted(n for n in names if n.startswith('DuoReader/') or n=='Config/Inbox.swift'),'BookShare':sorted(n for n in names if n.startswith('Share/') or n=='Config/Inbox.swift'),'DuoReaderUITests':sorted(n for n in names if n.startswith('DuoReaderUITests/'))}
 need(targets==m['targets'] and {k:len(v) for k,v in targets.items()}=={'DuoReader':73,'BookShare':2,'DuoReaderUITests':17},'exact full target source counts');return m
def source_check(repo,ref):
 m=source_contract(repo,ref);candidate=module(repo,SRC+'/check.py',m['supportPins']);prior=candidate.check(repo,ref)
 need(prior['post']==m['changedProduct'],'exact five product candidate independently reconstructed')
 print('A03_NORMAL_LAUNCH_SOURCE_ONLY_OK',MANIFEST_SHA,flush=True);return m
def verify_prepared(repo,ref,generated=False):
 repo=Path(repo).resolve();m=source_contract(repo,ref)
 changed=set(git(repo,'diff','--no-ext-diff','--name-only',ref,'--',*SCOPE).decode().splitlines())
 extra=set(git(repo,'ls-files','--others','--exclude-standard','--',*SCOPE).decode().splitlines())
 need(changed==set(m['changedProduct']) and extra==({TEST}|(PLISTS if generated else set())),'exact five product plus one test generated scope')
 for n,h in m['sources'].items():
  p=repo/n;need(sha(regular(p))==h and stat.S_IMODE(p.lstat().st_mode)==0o644,'prepared full Swift source changed '+n)
 need(sha(regular(repo/'project.yml'))==m['supportPins']['project.yml'],'project source changed')
 return m
def checked_source_modes(repo,ref,m,prepared=False):
 # Match the immutable Git source modes and exact bytes BEFORE changing any
 # local mode. An owner-only checkout umask is not a product source change.
 tree={}
 for row in git(repo,'ls-tree','-r','-z',ref,'--',*SCOPE).split(b'\0'):
  if not row:continue
  info,name=row.split(b'\t',1);mode,typ,obj=info.split(b' ');tree[os.fsdecode(name)]=(mode,typ,obj)
 expected_paths=set(m['sources'])-{TEST}
 need(all(n in tree and tree[n][:2]==(b'100644',b'blob') for n in expected_paths) and TEST not in tree,'exact tracked regular Git source modes')
 expected=set(m['sources']) if prepared else expected_paths
 normalize=[]
 for n in sorted(expected):
  p=repo/n
  wanted=m['sources'][n] if prepared else sha(git(repo,'show',ref+':'+n))
  need(sha(regular(p))==wanted,'exact source bytes before mode normalization '+n)
  mode=stat.S_IMODE(p.lstat().st_mode)
  need(mode&0o600==0o600 and mode&~0o644==0,'unsafe source mode '+n)
  if mode!=0o644:normalize.append(p)
 return normalize
def prepare(repo,ref):
 repo=Path(repo).resolve();m=source_check(repo,ref)
 need(git(repo,'rev-parse','HEAD').decode().strip()==ref and sp.run(['git','-C',str(repo),'symbolic-ref','-q','HEAD'],capture_output=True).returncode==1,'exact clean detached disposable checkout required')
 need(not git(repo,'status','--porcelain','--untracked-files=all'),'clean disposable checkout required')
 need(not os.path.lexists(repo/TEST),'unexpected XCTest')
 checked_source_modes(repo,ref,m)
 p=repo/SRC/'a03-minimal-five-path.patch';git(repo,'apply','--check','--whitespace=error',str(p));git(repo,'apply','--whitespace=error',str(p))
 with (repo/TEST).open('xb') as f:f.write(regular(HERE/'A03NormalLaunchUITests.swift'))
 for p in checked_source_modes(repo,ref,m,prepared=True):p.chmod(0o644)
 verify_prepared(repo,ref)
 print('A03_NORMAL_LAUNCH_PREPARED_SOURCE_OK',MANIFEST_SHA,flush=True)
def check_records(raw,root,target,wanted,fl):
 actual=fl.records(raw);lines=[x for x in raw.replace(b'\r\n',b'\n').split(b'\n') if x]
 need(len(lines)==len(actual),'duplicate compiler filelist record')
 prefix=os.fsencode(str(root)+'/');expected={prefix+os.fsencode(n) for n in wanted}
 formal={v for v in actual if any(v.startswith(prefix+p) for p in (b'DuoReader/',b'DuoReaderUITests/',b'Config/',b'Share/'))}
 need(formal==expected,'wrong complete actual formal compiler records '+target)
 return {'required':len(expected),'sha256':sha(raw)}
def snapshot(repo,m):
 g=module(repo,GEN,m['supportPins']);audit=g.load_audit(repo);result={}
 for path in sorted(PLISTS):
  raw=g.regular(repo,path,32768);g.plist_bytes(path,raw,audit);result[path]=g.blob(raw)
 pbx=g.regular(repo,PBX,g.MAX_PBX);g.refs(pbx);need(TEST.split('/')[-1].encode() in pbx,'new exact testcase absent from generated project')
 return dict(plists=result,pbx=g.blob(pbx))
def filelists(repo,m,inter):
 fl=module(repo,FL,m['supportPins']);g=module(repo,GEN,m['supportPins'])
 need(inter.is_dir() and not inter.is_symlink(),'actual intermediates missing')
 found={}
 for target,wanted in m['targets'].items():
  paths=list(inter.rglob(target+'.build/Objects-normal/arm64/*.SwiftFileList'));need(0<len(paths)<=64,'bounded actual target filelists')
  matches=[]
  for p in paths:
   raw=fl.regular(p)
   try:check_records(raw,repo,target,wanted,fl)
   except RuntimeError:continue
   matches.append(raw)
  need(matches,'no complete actual compiler filelist '+target);found[target]=g.blob(min(matches,key=sha))
 return found
def validate_evidence(repo,ref,x):
 repo=Path(repo).resolve();m=source_contract(repo,ref);g=module(repo,GEN,m['supportPins']);fl=module(repo,FL,m['supportPins'])
 need(type(x) is dict and set(x)=={'version','commit','case','sourceSHA256','sourceRoot','before','after','filelists'} and x['version']=='A03-NORMAL-BUILD-1' and x['commit']==ref and x['case']==m['case'] and x['sourceSHA256']==MANIFEST_SHA,'actual build evidence identity')
 root=x['sourceRoot'];need(type(root) is str and root.startswith('/') and str(Path(root))==root and '..' not in Path(root).parts and '\n' not in root and '\r' not in root,'exact actual compiler source root')
 need(x['before']==x['after'] and set(x['before'])=={'plists','pbx'} and set(x['before']['plists'])==PLISTS,'generated before/after evidence changed')
 audit=g.load_audit(repo)
 for path,b in x['before']['plists'].items():g.plist_bytes(path,g.decode_blob(b,32768),audit)
 pbx=g.decode_blob(x['before']['pbx'],g.MAX_PBX);g.refs(pbx);need(TEST.split('/')[-1].encode() in pbx,'actual generated XCTest missing')
 need(set(x['filelists'])==set(m['targets']),'exact all three target evidence')
 return {k:check_records(g.decode_blob(x['filelists'][k],fl.LIMIT),root,k,wanted,fl) for k,wanted in m['targets'].items()}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','prepare','verify-prepared'));p.add_argument('--repo',type=Path,default=Path.cwd());p.add_argument('--ref',required=True);a=p.parse_args()
 if a.mode=='check':source_check(a.repo.resolve(),a.ref)
 elif a.mode=='prepare':prepare(a.repo.resolve(),a.ref)
 else:verify_prepared(a.repo.resolve(),a.ref);print('A03_NORMAL_LAUNCH_PREPARED_SOURCE_OK')
