"""Load exact historical native migration modules; no native actions."""
import hashlib,subprocess as sp,sys,types
from pathlib import Path
PRIOR='ci/f02-f03-files-migration-native-draft';FREEZE='c65d541c4560e00668638d7ecf0400fb477ee9b2';TREE='6a124852f76ad6f5be7002e2c74d3f12402c10f9'
ACT='beee5974d71c48299162588867da3da72fe1fab3';ACT_TREE='5e9428c8c00f0e28dda87b686075dd3de0443fc1'
PINS={'build.py':'a4e0a62559a7d925654c860536e7af6793df8f3f109c6ab6802cfd29a7228c84','bridge.py':'1a38764de67c8ad70b96013f34e9c8f881bfd9863a3cc7c451a5f1f613bf494d','lifecycle.py':'0bec9dbd9311e511bfcbf659928430e0eccf88d224f2369d19bf004bed3cfc47','replay.py':'1d79ebe47a62db1ce2595e32c381cdb2cf60aa14e45c167234ebf0f836de3852','receipt.py':'19e3a9cb7c7e7dfc231d978423903a1ff7717fce8f2364b073584c72d77ef3dc'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,path,h,ref):
 p=repo/path;b=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(b)==h and b==git(repo,'show',ref+':'+path)==git(repo,'show','HEAD:'+path),'exact tracked historical native source '+path);return b
def load(repo,n,aliases=None):
 raw=exact(repo,PRIOR+'/'+n,PINS[n],FREEZE);m=types.ModuleType('migration_v2_prior_'+n[:-3]);m.__file__=str(repo/PRIOR/n)
 saved={k:sys.modules.get(k) for k in aliases or {}}
 try:sys.modules.update(aliases or {});exec(compile(raw,m.__file__,'exec'),m.__dict__)
 finally:
  for k,v in saved.items():
   if v is None:sys.modules.pop(k,None)
   else:sys.modules[k]=v
 return m
def modules(repo):
 repo=Path(repo).resolve();need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact historical native freeze')
 need(git(repo,'rev-parse',ACT+'^{tree}').decode().strip()==ACT_TREE,'exact actual blocked activation')
 for ref in (FREEZE,ACT):git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 need(git(repo,'ls-tree','-r','HEAD','--',PRIOR)==git(repo,'ls-tree','-r',FREEZE,'--',PRIOR),'exact immutable prior native package')
 b=load(repo,'build.py');h=load(repo,'bridge.py',{'build':b});life=load(repo,'lifecycle.py',{'build':b,'bridge':h});r=load(repo,'replay.py',{'build':b,'bridge':h,'lifecycle':life})
 return b,h,life,r
