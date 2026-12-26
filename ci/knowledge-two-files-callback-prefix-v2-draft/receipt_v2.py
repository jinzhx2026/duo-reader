"""K2-STRUCTURAL-2 exact old transport with corrected distinct replay binding."""
import hashlib,subprocess as sp,types
from pathlib import Path
VERSION='K2-STRUCTURAL-2';KIND='knowledge-two-files-structural'
RECIPIENT='age196t0qvlsahkxkhs63xf70lq4ungqxuhewf6jmzjw22zktgy0sq6strt4fg'
DIR='ci/knowledge-two-files-callback-prefix-v2-draft'
SOURCE_SHA='8ffab38be52e2c10e94d70c5d58193a5481b6f705fcfd4dbacdbbe1dde15983c'
def load(repo,commit):
 repo=Path(repo).resolve();p=repo/DIR/'version.py';raw=p.read_bytes()
 if p.resolve()!=p or hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:raise ValueError('exact corrected K2 version source drift')
 def git(*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120)
 if git('rev-parse','HEAD').decode().strip()!=commit or git('show',commit+':'+DIR+'/version.py')!=raw:raise ValueError('exact tracked corrected K2 version required')
 v=types.ModuleType('k2_callback_prefix_v2');v.__file__=str(p);exec(compile(raw,str(p),'exec'),v.__dict__)
 r=v.old_receipt(repo);need=r.need
 need(r.VERSION=='K2-STRUCTURAL-1' and r.KIND==KIND and r.RECIPIENT==RECIPIENT,'exact previous transport identity')
 # New private module only. No global mutation or reinterpretation of past receipt.
 r.VERSION=VERSION
 def modules(root,ref):
  need(Path(root).resolve()==repo and ref==commit and git('rev-parse','HEAD').decode().strip()==commit and p.read_bytes()==raw and p.resolve()==p,'corrected source identity drift')
  rev,state,comp,life,host=v.bound(repo)
  return types.SimpleNamespace(bound=v.inventory_binding,evaluate=v.evaluate,generated=rev.generated)
 r.modules=modules
 return r,v
def pack(repo,out,stream,*,run,commit,udid):
 r,v=load(repo,commit);return r.pack(repo,out,stream,run=run,commit=commit,udid=udid)
def receive(repo,stream,out,*,run,commit,udid):
 r,v=load(repo,commit);return r.receive(repo,stream,out,run=run,commit=commit,udid=udid)
