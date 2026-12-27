"""Private exact B02 archive worker: stdout only tar; owned by reviewed pipe."""
import argparse,os,subprocess as sp,sys,types
from pathlib import Path
FOLDER='ci/b02-native-receipt-draft'
def load(repo,commit):
 p=repo/FOLDER/'receipt.py';raw=p.read_bytes();git=lambda *a:sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
 if p.resolve()!=p or git('rev-parse','HEAD').decode().strip()!=commit or git('show',commit+':'+FOLDER+'/receipt.py')!=raw:raise ValueError('exact target receipt source')
 r=types.ModuleType('b02_worker_receipt');r.__file__=str(p);exec(compile(raw,str(p),'exec'),r.__dict__)
 if (r.VERSION,r.KIND)!=('B02-CANOPY-1','actual-decoder-failure-static-poster-entry-original-structural'):raise ValueError('wrong target receipt version')
 return r.transport(repo,commit)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('repo','out','context','result'):p.add_argument('--'+n,required=True,type=Path)
 for n in ('run','commit'):p.add_argument('--'+n,required=True)
 a=p.parse_args();repo=a.repo.resolve();r=load(repo,a.commit);r.private(a.context.parent);r.private(a.result.parent)
 ctx=r.obj(r.disk(a.context.parent,a.context.name,64<<10));r.need(set(ctx)=={'report','reason'},'exact packet context')
 with os.fdopen(os.dup(1),'wb') as stream:
  os.dup2(2,1);m=r.pack(a.out,stream,a.run,a.commit,**ctx);stream.flush()
 r.save_exclusive(a.result,r.canonical(m))
