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
