"""Dormant distinct sender: 0 native structural pending visual, 1 red, 2 no artifact."""
import argparse,os
from pathlib import Path
import capture as c
import receipt as adapter
def run(repo,cipher,age,run_id,commit):
    repo,cipher,age=map(lambda x:Path(x).resolve(),(repo,cipher,age));r=adapter.configure(repo,commit);r.private(cipher.parent)
    for n in ('capture.py','receipt.py','pack_worker.py','run.py'):r.exact(repo,c.FOLDER+'/'+n)
    r.need(Path.cwd().resolve()==repo and not cipher.is_relative_to(repo) and not os.path.lexists(cipher) and age.is_file(),'exact private sender paths');out=repo/'citation-proof';r.need(not os.path.lexists(out),'fresh target output');old=os.umask(0o077)
    try:
        failed=False
        try:c.disposable(repo)
        except Exception as exc:
            failed=True
            if out.is_dir():
                try:r.failure(out,'lifecycle-incomplete',exc)
                except (OSError,ValueError):pass
        if not out.is_dir():return 2
        return 0 if r.seal(repo,out,cipher,run_id,commit,age=age,native_failed=failed)=='native-pass' else 1
    except Exception:cipher.unlink(missing_ok=True);return 2
    finally:os.umask(old)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('repo','cipher','age'):p.add_argument('--'+n,required=True,type=Path)
    for n in ('run','commit'):p.add_argument('--'+n,required=True)
    a=p.parse_args()
    try:status=run(a.repo,a.cipher,a.age,a.run,a.commit)
    except Exception:status=2
    raise SystemExit(status)
