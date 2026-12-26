"""Dormant isolated V2 sender, exact older native driver and corrected receipt."""
import argparse,hashlib,types
from pathlib import Path
import receipt_v2 as revision
OLD='ci/f04-native-receipt-draft/run.py';OLD_SHA='34376da827d5ef80943906edb6eb0e89583dc9461812126d383fedb6fd527'
def run(repo,scratch,cipher,age,run_id,commit):
    repo=Path(repo).resolve();r=revision.load(repo,commit);p=repo/OLD;raw=p.read_bytes()
    if p.resolve()!=p or hashlib.sha256(raw).hexdigest()!=OLD_SHA:raise ValueError('exact old F04 driver drift')
    text=raw.decode();anchor='import receipt as r\n'
    if text.count(anchor)!=1:raise ValueError('old F04 driver binding drift')
    # Same actual lifecycle/cleanup/decoder/sealer; only receipt module
    # binding differs. No second case or product changes.
    module=types.ModuleType('f04_v2_driver_private');module.__file__=str(p);module.r=r
    exec(compile(text.replace(anchor,''),str(p),'exec'),module.__dict__)
    return module.run(repo,scratch,cipher,age,run_id,commit)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('repo','scratch','cipher','age','run','commit'):p.add_argument('--'+n,required=True)
    a=p.parse_args()
    try:status=run(a.repo,a.scratch,a.cipher,a.age,a.run,a.commit)
    except Exception:status=2
    raise SystemExit(status)
