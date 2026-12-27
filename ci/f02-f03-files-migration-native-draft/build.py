"""Exact dual-product diagnostic source stage and native build identity only."""
import hashlib,json,os,plistlib,subprocess as sp,sys,types
from pathlib import Path
SOURCE='ci/f02-f03-files-migration-draft';FREEZE='55d38e510455739d76c2dd13c8024f02978dd9ea';TREE='e90e609001c7611fc4a1616225ed3b87b3e4fda3'
PINS={'MigrationRoute.swift.in':'9a2a92fef14f2ece8c957b0d8fbe76f17dfdaffcb0c7a821a1c339ae67263a11','README.md':'aa4d61d6219951a4027ab322f2ba634495a48b1fe6f1b22e5105c31eb808d4f4','contract.py':'7788236e6bf3e5497a631a3793cdaad4cfdeffe187ddab658d37d75efd5530a9','prepare.py':'d8a0e67f669e9763a51046dc6f353a4b5ded8d07ad622f76e6a986d256623714','test_contract.py':'225247d5e13fdc1789adf1c614155495f8fd957ae6d80f896ba8454ccef5cb25'}
SCOPE='ci/f02-f03-minimal-app-compile-draft/scope.py';SCOPE_SHA='71fd85e680fee3487a12d49640180178601b405aec76385aeba8fa96610cec41'
SCOPE_FREEZE='f76f7c89994735febd62e50c5e13002ef4989e37';SCOPE_TREE='c488fdf5c6a222c56327e50877abdd441b8b114c'
HOST='ci/knowledge-two-files-host-draft/host.py';HOST_SHA='4eb2f56d88ccd673d080a89c9ff2f120978960655e07c2cce56cfbc3756cbd07'
BUNDLE='com.jin.duoreader';RUNNER=BUNDLE+'.uitests.xctrunner';DONORS=('com.jin.migration.txtcourier','com.jin.migration.epubcourier')
CASES={'legacy':'DuoReaderUITests/F02F03FilesMigrationTests/testLegacyFilesBuildIndex','candidate':'DuoReaderUITests/F02F03FilesMigrationTests/testCandidateMigratesAndReopens'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def git(repo,*a,input=None):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],input=input,stderr=sp.PIPE,timeout=120,umask=0o022)
def exact(repo,n,h,ref='HEAD'):
 p=repo/n;b=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(b)==h and b==git(repo,'show',ref+':'+n)==git(repo,'show','HEAD:'+n),'exact tracked source '+n);return b
def module(repo,n,h,ref='HEAD'):
 raw=exact(repo,n,h,ref);m=types.ModuleType('f23m_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(raw,m.__file__,'exec'),m.__dict__);return m
def modules(repo):
 repo=Path(repo).resolve()
 for c,t in ((FREEZE,TREE),(SCOPE_FREEZE,SCOPE_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact official freeze');git(repo,'merge-base','--is-ancestor',c,'HEAD')
 need(git(repo,'ls-tree','-r','HEAD','--',SOURCE)==git(repo,'ls-tree','-r',FREEZE,'--',SOURCE),'exact complete migration fixture')
 for n,h in PINS.items():exact(repo,SOURCE+'/'+n,h,FREEZE)
 # contract imports prepare: scope that exact module into its own namespace.
 pre=module(repo,SOURCE+'/prepare.py',PINS['prepare.py'],FREEZE)
 saved=sys.modules.get('prepare');sys.modules['prepare']=pre
 try:contract=module(repo,SOURCE+'/contract.py',PINS['contract.py'],FREEZE)
 finally:
  if saved is None:sys.modules.pop('prepare',None)
  else:sys.modules['prepare']=saved
 scope=module(repo,SCOPE,SCOPE_SHA,SCOPE_FREEZE)
 v,metal,fl,audit=scope.inputs(repo)
 collector=module(repo,scope.COLLECT,scope.COLLECT_SHA)
 host=module(repo,HOST,HOST_SHA)
 return pre,contract,scope,v,metal,fl,audit,collector,host
def source_rows(repo,mods):
 pre,_,scope,*_=mods
 formal=scope.source_rows(repo);generated=pre.render(repo)
 product={n:raw for n,raw in generated.items() if not n.startswith('Donors/')}
 need(set(product)=={'DuoReader/PersonalShelf.swift','DuoReaderUITests/F02F03FilesMigrationTests.swift'},'exact diagnostic app delta')
 legacy={**formal,**product}
 candidate={n:sha(b) for n,b in legacy.items()};candidate.update(pre.NEW_SOURCE)
 return legacy,candidate,{n.removeprefix('Donors/'):b for n,b in generated.items() if n.startswith('Donors/')}
def facts(repo,mods):
 legacy,candidate,donors=source_rows(repo,mods)
 return dict(legacy={n:sha(b) for n,b in legacy.items()},candidate=candidate,donors={n:sha(b) for n,b in donors.items()})
def prepare(repo,root,mods):
 repo,root=Path(repo).resolve(),Path(root).resolve();need(not root.exists() and not root.is_relative_to(repo) and not repo.is_relative_to(root),'fresh build root')
 pre,_,scope,*_=mods;legacy,candidate,donors=source_rows(repo,mods);root.mkdir(mode=0o700)
 for phase in CASES:
  folder=root/phase;folder.mkdir(mode=0o700)
  for n,raw in legacy.items():
   p=folder/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(0o644)
  if phase=='candidate':
   raw=exact(repo,pre.PATCH,pre.PATCH_SHA,pre.INTEGRATION)
   paths={r.split(b'\t',2)[2].decode() for r in git(folder,'apply','--numstat','-z','-',input=raw).split(b'\0') if r}
   need(paths==set(pre.NEW_SOURCE),'exact two candidate paths')
   git(folder,'apply','--check','--whitespace=error','-',input=raw);git(folder,'apply','--whitespace=error','-',input=raw)
  scope.source_guard(folder,{n:sha(b) for n,b in legacy.items()} if phase=='legacy' else candidate)
 for n,raw in donors.items():
  p=root/'donors'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(0o644)
 return facts(repo,mods)
def donor_guard(root,manifest,scope):
 for key in ('txt','epub'):
  folder=root/'donors'/key
  for name,h in manifest['donors'].items():
   if name.startswith(key+'/'):need(sha(scope.regular(root/'donors'/name))==h,'exact donor source')
  wanted={n.removeprefix(key+'/') for n in manifest['donors'] if n.startswith(key+'/')}
  actual={x.name for x in folder.iterdir() if x.is_file() or x.is_symlink()}
  need(actual==wanted,'exact donor root source inventory')
def build_args(folder,udid,donor=False):
 scheme='OrbitCourier' if donor else 'DuoReader'
 return ['xcodebuild','build' if donor else 'build-for-testing','-quiet','-project',scheme+'.xcodeproj','-scheme',scheme,'-derivedDataPath',str(folder/'build'),'-destination','platform=iOS Simulator,id='+udid,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES']
def donor_artifact(folder,bundle,scope):
 derived=folder/'build';app=derived/'Build/Products/Debug-iphonesimulator/OrbitCourier.app';exe=app/'OrbitCourier'
 info=scope.regular(app/'Info.plist',256<<10);v=plistlib.loads(info)
 need(v.get('CFBundleIdentifier')==bundle and v.get('CFBundleExecutable')=='OrbitCourier','exact donor built identity')
 return app,dict(info=scope.payload(info),binarySHA256=sha(scope.regular(exe,256<<20)))
def test_command(folder,out,phase,udid,scope):
 return ['xcodebuild','test-without-building','-xctestrun',str(folder/'build'/scope.PLAN),'-destination','platform=iOS Simulator,id='+udid,'-parallel-testing-enabled','NO','-resultBundlePath',str(out/'Phone.xcresult'),'-only-testing:'+CASES[phase]]
