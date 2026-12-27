"""Exact frozen V4 plus one observed Metal probe stderr form; no native on check."""
import argparse,hashlib,os,subprocess as sp,types
from pathlib import Path
OLD='ci/duo-pose-metal-toolchain-draft/run.py';OLD_SHA='337a6ffffed3198f9dde1b31bddd7e1fa436251e604757e7c62ba4789d0aad05'
FREEZE='7751f0aae46023e1e939c38a228b8c9d0ad16fb9';TREE='0ed0d31096b0fc05246bc182d25ef60551c69f40'
ACT='9e8ebf4fb7c2f5012867b586e356771e0607cc39';ACT_TREE='532cfc5e16ac2723fc0f4c54be64cd839718978a'
OLD_KIND='duo-native-pose-mapping-metal-toolchain-v4'
KIND='duo-native-pose-mapping-metal-prefix-v5'
OBSERVED_LINE="error: error: cannot execute tool 'metal' due to missing Metal Toolchain; use: xcodebuild -downloadComponent MetalToolchain\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,path,h):
 p=repo/path;b=p.read_bytes();need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and sha(b)==h and b==git(repo,'show',ref+':'+path),'exact frozen source '+path);return b
def once(text,a,b):
 need(text.count(a)==1,'exact V4 transform anchor');return text.replace(a,b,1)
def derive(raw):
 need(sha(raw)==OLD_SHA,'exact V4 native adapter bytes')
 t=raw.decode()
 t=once(t,"KIND='"+OLD_KIND+"'","KIND='"+KIND+"'")
 anchor=" if 1<=code<=255 and not version and len(lines)==1 and lines[0] in (MISSING,'error: '+MISSING,'xcrun: error: '+MISSING):return 'missing'"
 t=once(t,anchor,anchor+"\n if 1<=code<=255 and stdout=='' and stderr=='error: error: '+MISSING+'\\n':return 'missing'")
 return t
def adapter(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 for r,t in ((FREEZE,TREE),(ACT,ACT_TREE)):
  git(repo,'merge-base','--is-ancestor',r,ref);need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact V4 source/actual activation')
 folder=OLD.rsplit('/',1)[0]
 need(git(repo,'ls-tree','-r',ref,'--',folder)==git(repo,'ls-tree','-r',FREEZE,'--',folder),'exact V4 package tree')
 raw=exact(repo,ref,OLD,OLD_SHA);need(raw==git(repo,'show',FREEZE+':'+OLD),'exact immutable V4 source')
 m=types.ModuleType('metal_prefix_v5_native_adapter');m.__file__=str(repo/OLD)
 exec(compile(derive(raw),m.__file__,'exec'),m.__dict__);return m
def load(repo):return adapter(repo).load(repo)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run'));a=p.parse_args();m=load(Path.cwd())
 if a.mode=='check':m.check()
 else:os.umask(0o077);raise SystemExit(m.run())
