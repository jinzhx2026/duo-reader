"""Explicit isolated native sender; no automatic invocation."""
import argparse,os,re
from pathlib import Path
import control as c,receipt
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('repo','work','xcodegen','cipher','age'):p.add_argument('--'+n,required=True,type=Path)
 for n in ('run','commit'):p.add_argument('--'+n,required=True)
 a=p.parse_args();repo=a.repo.resolve();c.need(os.environ.get('GITHUB_SHA')==a.commit and os.environ.get('GITHUB_RUN_ID')==a.run and re.fullmatch('[1-9][0-9]*',a.run),'exact authorized native source invocation');r=receipt.configure(repo,a.commit);old=os.umask(0o077)
 try:
  out,_=c.run_native(repo,a.commit,a.work,a.xcodegen);r.failure(out,'lifecycle-incomplete',ValueError('synthetic observation only'));c.need(r.seal(repo,out,a.cipher,a.run,a.commit,age=a.age.resolve(),native_failed=True)=='fail','exact fail-only encrypted diagnostic');raise SystemExit(1)
 except Exception:a.cipher.unlink(missing_ok=True);raise SystemExit(2)
 finally:os.umask(old)
