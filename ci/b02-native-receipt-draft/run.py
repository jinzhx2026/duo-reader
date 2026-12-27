"""Explicit dormant B02 native sender, same reviewed setup and private pipe."""
import argparse,os
from pathlib import Path
import receipt as r
def run(repo,scratch,cipher,age,run_id,commit):
 repo,scratch,cipher,age=map(lambda x:Path(x).resolve(),(repo,scratch,cipher,age));t=r.transport(repo,commit);t.ids(run_id,commit);t.private(cipher.parent);t.private(scratch)
 r.need(Path.cwd().resolve()==repo and os.environ.get('GITHUB_RUN_ID')==run_id and os.environ.get('GITHUB_SHA')==commit and not cipher.is_relative_to(repo) and not cipher.is_relative_to(scratch) and not scratch.is_relative_to(repo) and not repo.is_relative_to(scratch) and not os.path.lexists(cipher) and age.is_file(),'exact private sender paths/CI identity')
 life=r.sender(repo,commit);setup=r.setup_module(repo,commit);out=scratch/'native';build=scratch/'build-source';setup_path=scratch/'setup.json'
 r.need(not any(os.path.lexists(p) for p in (out,build,setup_path)),'fresh sender scratch')
 old=os.umask(0o077)
 try:
  failed=False
  try:setup.run(repo,commit,setup_path);life.diagnostic(repo,commit,build,out)
  except Exception as exc:
   failed=True
   if not out.exists():out.mkdir(mode=0o700)
   try:t.failure(out,'lifecycle-incomplete',exc)
   except (OSError,ValueError):pass
  if setup_path.is_file():t.save_exclusive(out/'setup.json',t.disk(scratch,'setup.json',r.PASS['setup.json']))
  if not out.is_dir():return 2
  status=r.seal(repo,out,cipher,run_id,commit,age=age,native_failed=failed)
  return 0 if status=='native-pass' else 1
 except Exception:cipher.unlink(missing_ok=True);return 2
 finally:os.umask(old)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('repo','scratch','cipher','age','run','commit'):p.add_argument('--'+n,required=True)
 a=p.parse_args()
 try:status=run(a.repo,a.scratch,a.cipher,a.age,a.run,a.commit)
 except Exception:status=2
 raise SystemExit(status)
