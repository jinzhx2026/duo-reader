"""Selected36 V2: exact prior source plus missing inherited collector aliases."""
import hashlib,subprocess as sp
from pathlib import Path
V1='ci/combined36-f02-f03-e06-d06-compile-draft'
V2='ci/combined36-f02-f03-e06-d06-compile-v2-draft'
FREEZE='a522d0bb53fda4976f5fdeb8994340ca93160c0d'
TREE='643e40f345a40e8b6767b772cd7531941754506c'
V1_SHA='576bb41ec44f6401ca701b114164a4331505b8f24e7c4baa2730e279bad05220'
def derive(raw):
 if hashlib.sha256(raw).hexdigest()!=V1_SHA:raise ValueError('exact selected36 V1 scope')
 t=raw.decode()
 changes=(
  ("FOLDER='"+V1+"'","FOLDER='"+V2+"'"),
  ("'PLUGIN','SHARE'):","'PLUGIN','SHARE','COLLECT','COLLECT_SHA'):"),
  (" globals()[name]=getattr(old,name)\n"," globals()[name]=getattr(old,name)\nneed(COLLECT=='ci/exact-uuid-cleanup-v2-draft/cleanup.py' and COLLECT_SHA=='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f','exact inherited bounded collector aliases')\n"),
 )
 for a,b in changes:
  if t.count(a)!=1:raise ValueError('exact selected36 V1 transform')
  t=t.replace(a,b)
 return t
root=Path(__file__).resolve().parents[2];path=root/V1/'scope.py';raw=path.read_bytes()
def check(*a):return sp.check_output(['git','--no-replace-objects','-C',str(root),*a],timeout=120)
if not (path.resolve()==path and path.is_file() and path.stat().st_nlink==1 and raw==check('show',FREEZE+':'+V1+'/scope.py')==check('show','HEAD:'+V1+'/scope.py') and check('rev-parse',FREEZE+'^{tree}').decode().strip()==TREE):raise ValueError('exact frozen selected36 V1 source')
check('merge-base','--is-ancestor',FREEZE,'HEAD')
exec(compile(derive(raw),__file__,'exec'),globals())
