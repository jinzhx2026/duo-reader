"""Exact dormant R1 one native invocation + bounded sealed result; 0/1/2 only."""
import argparse,os,sys,types
from pathlib import Path
DIR='ci/e06-r1-native-receipt-draft';FREEZE='51402ba9db0aee96154cad867ec62606c0ecdbbe';TREE='e2b0c41c37cbffbdb64dd3b6c00f365c8a80ad8e';SHA='855942ac4045296addc8e738665d20aba503297cc11b2f73739f020956e8e5c0'
def load(repo,commit):
 import hashlib,subprocess as sp
 def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
 p=repo/DIR/'receipt.py';raw=p.read_bytes()
 if not (p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and git('rev-parse','HEAD').decode().strip()==commit and git('rev-parse',FREEZE+'^{tree}').decode().strip()==TREE and raw==git('show',FREEZE+':'+DIR+'/receipt.py')==git('show',commit+':'+DIR+'/receipt.py') and hashlib.sha256(raw).hexdigest()==SHA):raise ValueError('exact official R1 receipt freeze')
 git('merge-base','--is-ancestor',FREEZE,commit);r=types.ModuleType('r1_native_receipt');r.__file__=str(p);exec(compile(raw,str(p),'exec'),r.__dict__)
 if r.VERSION!='E06-R1-NATIVE-1':raise ValueError('distinct exact schema')
 return r
def execute(r,life,repo,scratch,cipher,age,run,commit):
 out=scratch/'native';build=scratch/'build-source';r.need(not any(os.path.lexists(p) for p in (out,build)),'fresh exact scratch')
 old=os.umask(0o077)
 try:
  failed=False
  try:
   life.run(repo,commit,build,out)
   life.evaluate(repo,commit,out)
  except Exception as exc:
   failed=True
   if not out.exists():out.mkdir(mode=0o700)
   try:r.failure(out,'lifecycle-incomplete',exc)
   except (OSError,ValueError):pass
  if not out.is_dir():return 2
  status=r.seal(repo,out,cipher,run,commit,age=age,native_failed=failed)
  r.need(status in ('native-pass','fail') and (not failed or status=='fail'),'fail closed native seal verdict')
  return 0 if status=='native-pass' else 1
 except Exception:
  cipher.unlink(missing_ok=True);return 2
 finally:os.umask(old)
def run(repo,scratch,cipher,age,run,commit):
 repo,scratch,cipher,age=map(lambda x:Path(x).resolve(),(repo,scratch,cipher,age));r=load(repo,commit);r.ids(run,commit);r.private(cipher.parent);r.private(scratch)
 r.need(Path.cwd().resolve()==repo and os.environ.get('GITHUB_RUN_ID')==run and os.environ.get('GITHUB_SHA')==commit and not cipher.is_relative_to(repo) and not cipher.is_relative_to(scratch) and not scratch.is_relative_to(repo) and not repo.is_relative_to(scratch) and not os.path.lexists(cipher) and age.is_file(),'exact CI/private path identity')
 life=r.sender(repo,commit);return execute(r,life,repo,scratch,cipher,age,run,commit)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('repo','scratch','cipher','age','run','commit'):p.add_argument('--'+n,required=True)
 a=p.parse_args()
 try:code=run(a.repo,a.scratch,a.cipher,a.age,a.run,a.commit)
 except Exception:code=2
 raise SystemExit(code)
