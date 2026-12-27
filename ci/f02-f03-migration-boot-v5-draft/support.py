"""V3 uses exact prior V2 module loaders; original native source untouched."""
import hashlib,subprocess as sp
from pathlib import Path
V2='ci/f02-f03-migration-preflight-v2-draft'
V2_FREEZE='e2440e664c46a64a5d679dd989ee54a1b113bdc3'
V2_TREE='e97b300626030aa90fae883e4842ff40da1a052b'
V2_SHA='b085cd47932eee7b74b6e28cae1455ed5a7bd98e997bcff9f0c0d86b629f20f2'
ROOT=Path(__file__).resolve().parents[2]
def prior_bytes(name,want):
 p=ROOT/V2/name;raw=p.read_bytes()
 def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(ROOT),*a],timeout=120)
 if not (p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and hashlib.sha256(raw).hexdigest()==want and raw==git('show',V2_FREEZE+':'+V2+'/'+name)==git('show','HEAD:'+V2+'/'+name) and git('rev-parse',V2_FREEZE+'^{tree}').decode().strip()==V2_TREE):raise ValueError('exact frozen V2 source '+name)
 git('merge-base','--is-ancestor',V2_FREEZE,'HEAD')
 return raw
exec(compile(prior_bytes('support.py',V2_SHA),__file__,'exec'),globals())

# Frozen V5 adds only the exact observed double-error line. Sender and replay
# share this exact adapter; original lifecycle still owns all command gates.
V3_FREEZE='3d619e91b8c1633309dd950f17c5fd8a0633b4c8'
V3_TREE='a723988aef990a40408e81732e2f4e94cef3d73e'
V3_ACT='5cee523710c2447df5d4d9f95e07ea41b0b0c1b1';V3_ACT_TREE='c4ea37aef370764b5af3cbc59231cf6c935e81ae'
METAL_V5='ci/duo-pose-metal-prefix-v5-draft/run.py'
METAL_SHA='f5db230ec012cfdbefc1b6d76157f439039c723113970419a3acf06bb99a0d86'
METAL_FREEZE='68ea69846222a7edf5a37ee611438b54caa545ec'
METAL_TREE='2b7d394ec6fe0976af4365b70fc7a6394f3a81b1'
METAL_VERSION='F02-F03-METAL-PREFIX-V4'
old_modules=modules
def modules(repo):
 repo=Path(repo).resolve()
 for ref,tree in ((V3_FREEZE,V3_TREE),(V3_ACT,V3_ACT_TREE),(METAL_FREEZE,METAL_TREE)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact prior source freeze')
  git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 v5=types.ModuleType('migration_v4_metal_v5');v5.__file__=str(repo/METAL_V5)
 exec(compile(exact(repo,METAL_V5,METAL_SHA,METAL_FREEZE),v5.__file__,'exec'),v5.__dict__)
 metal=v5.adapter(repo)
 b,h,life,r=old_modules(repo)
 original=b.modules
 def inputs(root):
  prior=original(root);need(prior[4].PROBE==metal.PROBE and prior[4].INSTALL==metal.INSTALL,'unchanged exact Metal commands')
  return prior[:4]+(metal,)+prior[5:]
 b.modules=inputs
 # Original replay strips newlines before classification; V5 requires raw
 # stderr including its exact final newline. Keep original text() elsewhere.
 raw=exact(repo,PRIOR+'/replay.py',PINS['replay.py'],FREEZE).decode()
 a="metal.metal_status(probe['rc'],text(probe),text(probe,'stderr'))"
 z="metal.metal_status(log[at+1]['rc'],text(log[at+1]),text(log[at+1],'stderr'))"
 for old,new in ((a,"metal.metal_status(probe['rc'],stream(probe['stdout']).decode('utf8','strict'),stream(probe['stderr']).decode('utf8','strict'))"),(z,"metal.metal_status(log[at+1]['rc'],stream(log[at+1]['stdout']).decode('utf8','strict'),stream(log[at+1]['stderr']).decode('utf8','strict'))")):
  need(raw.count(old)==1,'exact original Metal replay anchor');raw=raw.replace(old,new)
 aliases={'build':b,'bridge':h,'lifecycle':life};saved={k:sys.modules.get(k) for k in aliases}
 try:sys.modules.update(aliases);exec(compile(raw,r.__file__,'exec'),r.__dict__)
 finally:
  for k,v in saved.items():
   if v is None:sys.modules.pop(k,None)
   else:sys.modules[k]=v
 return b,h,life,r

BOOT_VERSION='F02-F03-BOOT-INVENTORY-V5'
V4_FREEZE='e9b8042a2968b59932fce56e121a2ec596912fd6';V4_TREE='20b31206c5dc10aae473d82b3235a0528ca7823f'
V4_ACT='5bf0db658df31f95ec12d2cdbbc9663e24142dd3';V4_ACT_TREE='6b6cb9f193931e2e2d4d9c2f32d2fbe0112581b8'
v4_modules=modules
def modules(repo):
 repo=Path(repo).resolve()
 for ref,tree in ((V4_FREEZE,V4_TREE),(V4_ACT,V4_ACT_TREE)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact previous V4 source/activation')
  git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 b,h,life,r=v4_modules(repo)
 raw=exact(repo,PRIOR+'/lifecycle.py',PINS['lifecycle.py'],FREEZE).decode()
 old='def execute_build(repo,root,out,mods,lease,manifest,buildlog):'
 new='def execute_build(repo,root,out,mods,lease,manifest,buildlog,full_runtime=None):'
 anchor="  buildlog.append(dict(label=label,argv=args,cwd=str(cwd) if cwd else None,rc=p.returncode,stdout=stream(p.stdout),stderr=stream(p.stderr)))"
 for a,z in ((old,new),(anchor,anchor+"\n  if label=='runtimes' and full_runtime is not None:\n   h.need('buildRuntimeFull' not in full_runtime,'one real build runtime inventory');full_runtime['buildRuntimeFull']=h.blob(p.stdout)")):
  need(raw.count(a)==1,'exact original full runtime retention anchor');raw=raw.replace(a,z)
 aliases={'build':b,'bridge':h};saved={k:sys.modules.get(k) for k in aliases}
 try:sys.modules.update(aliases);exec(compile(raw,life.__file__,'exec'),life.__dict__)
 finally:
  for k,v in saved.items():
   if v is None:sys.modules.pop(k,None)
   else:sys.modules[k]=v
 return b,h,life,r
