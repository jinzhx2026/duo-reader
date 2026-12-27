"""Load exact historical V5 sender/receiver and frozen phase-localization."""
import hashlib,subprocess as sp,sys,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
DIR='ci/f02-f03-migration-origin-v6-draft'
OLD='ci/f02-f03-migration-boot-v5-draft';REF='e52cb53623f590d30a293a92e81c382d2f47449c';TREE='57bd6069e876b212741a5a4f27e0a72b4273cee9'
LOC='ci/f02-v6-phase-localization-draft';LREF='9527c7fabbe725349ceb2a3002745b2f15f871a3';LTREE='4f2f2e17d2fa4e84488587965680ed6ef2972899'
PINS={'support':'30b79e83647bdaeaecad0ae3dae2c3197cf6f9704ef87a82aa4ef60a819c824d','runtime_policy':'d80c254f699ebbd1b6397e1a142c28a3da11413c7572c18654c60f134a7e28b9','boot_policy':'4001a90c44629f99a92c71eeb81ef8da3abcf3863d1840862d962fe96d3bd0e2','preflight':'929ac0e2a46bd09754db7d17b73afbd43bb3e0d6f501229e0e146dd9a2729b7b','diagnostic':'2602f7f74725874fe230019c7ad197fd1993f779c2c2322421b027cdc49a4a13','receipt':'f2bc34a8bb7d7acc0c02ca5e8b007d7acc83a841fcdf505fc4b55a33c73ef09f'}
LPIN='d344f9e907bbc263679ae506f4fc307f984205a4e8095e0a23ef6ae470693b1a'
VERSION='F02-F03-RUNNER-FAILURE-ORIGIN-V6'
def need(x,msg='exact V6 source/receipt'):
 if not x:raise ValueError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,path,sha,ref):
 p=repo/path;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and hashlib.sha256(raw).hexdigest()==sha and raw==git(repo,'show',ref+':'+path)==git(repo,'show','HEAD:'+path));return raw
def load(repo):
 repo=Path(repo).resolve()
 for ref,tree,folder in ((REF,TREE,OLD),(LREF,LTREE,LOC)):
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree and git(repo,'ls-tree','-r','HEAD','--',folder)==git(repo,'ls-tree','-r',ref,'--',folder));git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 names=list(PINS);saved={k:sys.modules.get(k) for k in names};path=list(sys.path);mods={}
 try:
  for name in names:
   f=OLD+'/'+name+'.py';raw=exact(repo,f,PINS[name],REF)
   mod=types.ModuleType(name);mod.__file__=str(repo/f);sys.modules[name]=mod;mods[name]=mod
   exec(compile(raw,mod.__file__,'exec'),mod.__dict__)
  f=LOC+'/localize.py';raw=exact(repo,f,LPIN,LREF);loc=types.ModuleType('f02_v6_exact_localize');loc.__file__=str(repo/f);exec(compile(raw,loc.__file__,'exec'),loc.__dict__)
 finally:
  sys.path[:]=path
  for k,v in saved.items():
   if v is None:sys.modules.pop(k,None)
   else:sys.modules[k]=v
 return mods,loc
def tracked(repo,commit):
 need(HERE==repo/DIR and git(repo,'rev-parse','HEAD').decode().strip()==commit)
 for name in ('bind.py','diagnostic.py','receipt.py'):
  p=HERE/name;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and p.read_bytes()==git(repo,'show',commit+':'+DIR+'/'+name))
