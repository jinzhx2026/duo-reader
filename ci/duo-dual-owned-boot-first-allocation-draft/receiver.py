"""Classify only independently authenticated successor receipt; old sender stays exact."""
import argparse,sys,types
from pathlib import Path
import generate as g
FINAL='ci/duo-dual-owned-boot-branch-outer-draft/finalize.py'
SOURCE='ci/duo-dual-owned-boot-branch-draft/receiver.py'
RUN='ci/duo-dual-owned-boot-branch-draft/run.py'
def module(repo,path,name,pins):
 p=repo/path;raw=g.blob(repo,g.ACT,path);g.need(g.sha(raw)==pins[path] and g.blob(repo,'HEAD',path)==raw and p.read_bytes()==raw,'exact existing receiver source')
 m=types.ModuleType(name);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def classify(repo,root,run,commit):
 repo=Path(repo).resolve();g.need(g.git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact receiver checkout')
 parent=g.git(repo,'show','-s','--format=%P',commit).decode().strip();g.verify(repo,parent,commit)
 _,pins,_=g.render(repo,parent)
 old=module(repo,FINAL,'old_finalizer',pins);m=old.load(repo,commit);original=m.source
 def source(r,ref):
  view=original(r,ref);runner=module(repo,RUN,'run',pins);prior=sys.modules.get('run')
  try:
   sys.modules['run']=runner;recv=module(repo,SOURCE,'successor_receiver',pins)
  finally:
   if prior is None:sys.modules.pop('run',None)
   else:sys.modules['run']=prior
  recv.WORKFLOW=g.NEW;recv.MESSAGE=g.MESSAGE
  view.classify=lambda repo,ref,root,run,commit:recv.classify(root,run,commit,repo)
  return view
 m.source=source
 return m.classify(repo,commit,root,run,commit)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--authenticated-proof',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);a=p.parse_args()
 import json
 print(json.dumps(classify(a.repo,a.authenticated_proof,a.run,a.commit),sort_keys=True))
