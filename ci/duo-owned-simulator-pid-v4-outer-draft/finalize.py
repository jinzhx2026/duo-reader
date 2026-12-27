"""Exact V2 fail-only finalizer rebound solely to distinct timeout app diagnostic."""
import argparse,hashlib,os,re,subprocess as sp,types
from pathlib import Path
OLD='ci/duo-owned-pid-observation-v3-outer-draft/finalize.py';OLD_SHA='4213ac925c942a461536f4231fc17dabfc5fc7e80994ea2da9b58429bb362cbb'
DERIVED='90e1e11e0560ed3abf660c21be5b73f2d2ac610dcdeda9cbe56ccb78ec1b0dc6'
ACT='a50ea2e261eb4256cb5c57345bdaee4333fac1bb';TREE='0a1d32aca7f193551dc42d52171276137835091b'
FREEZE='506febca8653f8f37acae94d6dfea663066b4d1c';FREEZE_TREE='b768df7329fc79da35e74a7952e2a6ba9ad84fe2'
SOURCE='ci/duo-owned-simulator-pid-v4-draft/diagnostic.py';SOURCE_SHA='06eb2115e22bc9e4d386b257ba21ca9d88a7a6f0f123b7dc71321c376f4b877a'
OLD_SOURCE='ci/duo-owned-pid-observation-v3-draft/diagnostic.py';OLD_SOURCE_SHA='2846bc2734a33b37657b8e3f6311971aea1d6c80911341b58b54ca76c63a032a'
KIND='duo-post-timeout-owned-app-simulator-pid-os-observation-outer-incomplete-v4';OLD_KIND='duo-post-timeout-owned-app-pid-os-observation-outer-incomplete-v3'
WORKFLOW='.github/workflows/duo-post-timeout-owned-app-simulator-pid-os-observation-v4-d09.yml';MESSAGE='Observe exact returned Duo app PID inside owned simulator with spawn help and ABI gate [duo-post-timeout-owned-app-simulator-pid-os-observation-v4]'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def once(s,a,b):need(s.count(a)==1,'exact V2 finalizer transform');return s.replace(a,b)
def previous(repo,ref):
 repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref and re.fullmatch('[a-f0-9]{40}',ref),'exact actual source checkout')
 for c,t in ((ACT,TREE),(FREEZE,FREEZE_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact V2/new source tree');git(repo,'merge-base','--is-ancestor',c,ref)
 p=repo/OLD;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==OLD_SHA and raw==git(repo,'show',ACT+':'+OLD)==git(repo,'show',ref+':'+OLD),'exact frozen V2 finalizer')
 m=types.ModuleType('exact_v3_finalizer');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__)
 text=m.derive(m.previous(repo,ref));need(sha(text.encode())==DERIVED,'exact immutable V2 finalizer');return text
def derive(text):
 need(sha(text.encode())==DERIVED,'exact V2 finalizer bytes')
 s=once(text,"SOURCE='"+OLD_SOURCE+"';SOURCE_SHA='"+OLD_SOURCE_SHA+"'","SOURCE='"+SOURCE+"';SOURCE_SHA='"+SOURCE_SHA+"'")
 s=once(s,"KIND='"+OLD_KIND+"'","KIND='"+KIND+"'")
 s=once(s,'post_timeout_owned_app_pid_os_observation_frozen','post_timeout_owned_app_simulator_pid_os_observation_frozen')
 return s
def load(repo,ref):
 text=previous(repo,ref);m=types.ModuleType('post_timeout_app_finalizer');m.__file__=str(Path(repo).resolve()/OLD);exec(compile(derive(text),m.__file__,'exec'),m.__dict__);return m
def verify_identity(repo,ref,commit):
 need(ref==commit and re.fullmatch('[a-f0-9]{40}',commit),'exact actual receipt identity')
 parent=git(repo,'show','-s','--format=%P',commit).decode().strip()
 need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'show','-s','--format=%B',commit).decode().rstrip('\n')==MESSAGE and git(repo,'diff','--no-renames','--name-status',parent,commit).decode().strip()=='A\t'+WORKFLOW,'exact one-path diagnostic activation')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','classify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);p.add_argument('--host-exit',type=int);p.add_argument('--authenticated-proof',type=Path);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args();os.umask(0o077);m=load(a.repo,a.ref)
 if a.mode=='prepare':print(m.prepare(a.repo,a.ref,a.out,a.host_exit))
 else:verify_identity(a.repo,a.ref,a.commit);print(m.canon(m.classify(a.repo,a.ref,a.authenticated_proof,a.run,a.commit)).decode())
