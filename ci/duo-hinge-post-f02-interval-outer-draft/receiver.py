"""Exact receipt identity adapter; all authenticated native replay remains frozen."""
import argparse,importlib.util,json,re
from pathlib import Path
import generate as g
ORIGINAL_SHA='80f44dd0510b12406fb06bd85d278aa970b2759cff8443a891ef157ff27cbad9'
def classify(root,run,commit,repo):
 repo=Path(repo).resolve()
 g.need(g.git(repo,'rev-parse','HEAD').decode().strip()==commit and re.fullmatch('[a-f0-9]{40}',commit) and re.fullmatch('[0-9]{1,20}',run) and run not in ('52082831624','52086811882','52098603758','52102096538','52104086576'),'exact new receipt identity')
 parent=g.git(repo,'show','-s','--format=%P',commit).decode().strip()
 g.verify(repo,parent,commit)
 for name in ('generate.py','receiver.py'):
  p=repo/g.DIR/name;g.need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and p.read_bytes()==g.blob(repo,commit,g.DIR+'/'+name),'exact new receiver identity files')
 return delegated(root,run,commit,repo)
def delegated(root,run,commit,repo):
 p=repo/g.SOURCE/'diagnostic.py';raw=p.read_bytes()
 g.need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and g.sha(raw)==ORIGINAL_SHA and raw==g.blob(repo,g.SOURCE_FREEZE,g.SOURCE+'/diagnostic.py')==g.blob(repo,commit,g.SOURCE+'/diagnostic.py'),'exact unchanged original receiver')
 spec=importlib.util.spec_from_file_location('exact_original_hinge_receiver',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 g.need((m.WORKFLOW,m.MESSAGE)==(g.ORIGINAL,g.ORIGINAL_MESSAGE),'exact original receiver activation gate')
 m.WORKFLOW=g.NEW;m.MESSAGE=g.MESSAGE
 return m.classify(root,run,commit,repo)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--authenticated-proof',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
 print(json.dumps(classify(a.authenticated_proof,a.run,a.commit,a.repo),sort_keys=True))
