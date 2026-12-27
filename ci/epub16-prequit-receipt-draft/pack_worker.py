"""Exact scoped prequit receipt worker; stdout only private canonical tar."""
import argparse,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import receipt as adapter
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for n in ('repo','out','context','result'):p.add_argument('--'+n,required=True,type=Path)
    for n in ('run','commit'):p.add_argument('--'+n,required=True)
    a=p.parse_args();repo=a.repo.resolve();r=adapter.configure(repo,a.commit);r.private(a.context.parent);r.private(a.result.parent);ctx=r.obj(r.disk(a.context.parent,a.context.name,64<<10));r.need(set(ctx)=={'report','reason'},'exact packet context')
    with os.fdopen(os.dup(1),'wb') as stream:
        os.dup2(2,1);m=r.pack(a.out,stream,a.run,a.commit,**ctx);stream.flush()
    r.save_exclusive(a.result,r.canonical(m))
