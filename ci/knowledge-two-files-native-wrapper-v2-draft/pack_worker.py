"""Exact private K2 pack worker: stdout is only canonical archive stream."""
import argparse,hashlib,os,subprocess as sp,sys,types
from pathlib import Path
RECEIPT='ci/knowledge-two-files-callback-prefix-v2-draft/receipt_v2.py'
RECEIPT_SHA='72cb7f71f0fa378d58f3b16d955d283a842697b4eb7f8ce35a179f064a643ddb'
def load(repo,commit):
    p=repo/RECEIPT;raw=p.read_bytes()
    if p.resolve()!=p or not p.is_file() or hashlib.sha256(raw).hexdigest()!=RECEIPT_SHA:raise RuntimeError('exact K2 receipt source required')
    git=lambda *a:sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
    if git('rev-parse','HEAD').decode().strip()!=commit or git('show',commit+':'+RECEIPT)!=raw:raise RuntimeError('exact tracked K2 v2 receipt source required')
    m=types.ModuleType('k2_worker_receipt_v2');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__)
    if m.VERSION!='K2-STRUCTURAL-2':raise RuntimeError('exact K2 v2 receipt identity required')
    return m
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--udid',required=True);a=p.parse_args()
    # Retain only the exact raw archive stream; incidental library stdout
    # must never enter the pipe. Parent suppresses stderr privately.
    with os.fdopen(os.dup(1),'wb') as stream:
        os.dup2(2,1)
        load(a.repo.resolve(),a.commit).pack(a.repo,a.out,stream,run=a.run,commit=a.commit,udid=a.udid)
        stream.flush()
