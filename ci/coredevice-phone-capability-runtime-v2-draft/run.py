"""Dormant explicit private sender; always intentional failed diagnostic."""
import argparse,os,re
from pathlib import Path
import diagnostic as d,receipt
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('repo','out','cipher','age'):p.add_argument('--'+n,required=True,type=Path)
 for n in ('run','commit'):p.add_argument('--'+n,required=True)
 a=p.parse_args();repo=a.repo.resolve();d.need(os.environ.get('GITHUB_SHA')==a.commit and os.environ.get('GITHUB_RUN_ID')==a.run and re.fullmatch('[1-9][0-9]*',a.run),'explicit exact native invocation')
 r=receipt.configure(repo,a.commit);old=os.umask(0o077)
 try:
  d.run(repo,a.commit,a.out);r.failure(a.out,'lifecycle-incomplete',ValueError('diagnostic-only'));d.need(r.seal(repo,a.out,a.cipher,a.run,a.commit,age=a.age.resolve(),native_failed=True)=='fail','exact fail-only sealed diagnostic')
  raise SystemExit(1)
 except Exception:a.cipher.unlink(missing_ok=True);raise SystemExit(2)
 finally:os.umask(old)
