"""Dormant D01 single-original native sender, never invoked by import."""
import argparse,os
from pathlib import Path
import receipt as q
def run(repo,scratch,cipher,age,run_id,commit):
 repo,scratch,cipher,age=map(lambda p:Path(p).resolve(),(repo,scratch,cipher,age))
 receipt=q.load(repo);r=receipt.transport(repo);r.ids(run_id,commit);r.private(scratch);r.private(cipher.parent)
 r.need(Path.cwd().resolve()==repo and q.p.git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact sender source/root')
 r.need(os.environ.get('GITHUB_RUN_ID')==run_id and os.environ.get('GITHUB_SHA')==commit,'actual sender run environment')
 r.need(not scratch.is_relative_to(repo) and not repo.is_relative_to(scratch) and not cipher.is_relative_to(repo) and not cipher.is_relative_to(scratch) and not os.path.lexists(cipher) and age.is_file(),'private sender paths')
 old=os.umask(0o077)
 try:
  life=receipt.load_life(repo);out=scratch/'native';build=scratch/'build';r.need(not os.path.lexists(out) and not os.path.lexists(build),'fresh sender roots')
  failed=False
  try:life.diagnostic(repo,build,out)
  except Exception as exc:
   failed=True
   if out.is_dir():
    try:r.failure(out,'lifecycle-incomplete',exc)
    except (OSError,ValueError):pass
  if not out.is_dir():return 2
  result=r.seal(repo,out,cipher,run_id,commit,age=age,native_failed=failed)
  return 0 if result=='native-pass' else 1
 except Exception:cipher.unlink(missing_ok=True);return 2
 finally:os.umask(old)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('repo','scratch','cipher','age','run','commit'):p.add_argument('--'+k,required=True)
 a=p.parse_args()
 try:status=run(a.repo,a.scratch,a.cipher,a.age,a.run,a.commit)
 except Exception:status=2
 raise SystemExit(status)
