"""Explicit dormant private synthetic diagnostic sender; no automatic invocation."""
import argparse,os
from pathlib import Path
import control as c,receipt
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('repo','work','xcodegen','cipher','age'):p.add_argument('--'+n,required=True,type=Path)
    for n in ('run','commit'):p.add_argument('--'+n,required=True)
    a=p.parse_args();repo=a.repo.resolve();r=receipt.configure(repo,a.commit);cipher=a.cipher.resolve();r.private(cipher.parent);old=os.umask(0o077)
    try:
        out,report=c.run_native(repo,a.work,a.xcodegen);failed=report['transport']!='pass'
        if failed:r.failure(out,'lifecycle-incomplete',ValueError('synthetic transport diagnostic failed'))
        status=r.seal(repo,out,cipher,a.run,a.commit,age=a.age.resolve(),native_failed=failed);raise SystemExit(0 if status=='native-pass' else 1)
    except Exception:cipher.unlink(missing_ok=True);raise SystemExit(2)
    finally:os.umask(old)
