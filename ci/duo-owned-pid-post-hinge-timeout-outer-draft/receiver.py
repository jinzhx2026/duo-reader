"""Exact new allocation receipt identity, unchanged authenticated V3 finalizer."""
import argparse,importlib.util,json,re
from pathlib import Path
import generate as g
FINALIZER='ci/duo-owned-pid-observation-v3-outer-draft/finalize.py';SHA='4213ac925c942a461536f4231fc17dabfc5fc7e80994ea2da9b58429bb362cbb'
def classify(root,run,commit,repo):
 repo=Path(repo).resolve()
 g.need(g.git(repo,'rev-parse','HEAD').decode().strip()==commit and re.fullmatch('[a-f0-9]{40}',commit) and re.fullmatch('[0-9]{1,20}',run) and run not in ('52090309140','52093817863','52098603758','52105672720'),'exact fresh timeout-only receipt identity')
 parent=g.git(repo,'show','-s','--format=%P',commit).decode().strip();g.verify(repo,parent,commit)
 for name in ('generate.py','receiver.py'):
  p=repo/g.DIR/name;g.need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and p.read_bytes()==g.blob(repo,commit,g.DIR+'/'+name),'exact committed new receiver source')
 return delegated(root,run,commit,repo)
def delegated(root,run,commit,repo):
 p=repo/FINALIZER;raw=p.read_bytes();g.need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and g.sha(raw)==SHA and raw==g.blob(repo,g.ACT,FINALIZER)==g.blob(repo,commit,FINALIZER),'exact unchanged V3 finalizer')
 spec=importlib.util.spec_from_file_location('exact_frozen_pid_v3_finalizer',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 g.need((m.WORKFLOW,m.MESSAGE)==(g.OLD,g.OLD_MESSAGE),'exact original V3 outer activation gate')
 # The original CLI checks its old path/message before invoking the loaded
 # private finalizer. New exact one-path activation already checked above.
 loaded=m.load(repo,commit)
 return loaded.classify(repo,commit,root,run,commit)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--authenticated-proof',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
 print(json.dumps(classify(a.authenticated_proof,a.run,a.commit,a.repo),sort_keys=True))
