"""Exact V4 fail-only finalizer rebound solely to distinct timeout app diagnostic."""
import argparse,hashlib,os,re,subprocess as sp,types
from pathlib import Path
OLD='ci/duo-coredevice-display-active-field-v4-outer-draft/finalize.py';OLD_SHA='54b70cb0ea4189a49fe1efa817e2b52f6a73e96aba612851d01c791e5463ae08'
DERIVED='5714a34496fa964d8ac2c26b2d84953f2d7c7824993cd5b1300bb3e00830a10f'
ACT='ae961225d3460f21fc542bacc1faf40c810c6ac1';TREE='82533157c1b4dfc7f75fa99e8e9091ad950386f2'
FREEZE='713bd11c05706561196b71195b9cda7e235c1773';FREEZE_TREE='31e656c8bd508893f0d072daa3508077f633f2de'
SOURCE='ci/duo-post-timeout-app-capability-draft/diagnostic.py';SOURCE_SHA='920d5d6b8905c2afd69dc92271505b99707b102a9161d1b46e289137a36f1045'
OLD_SOURCE='ci/duo-coredevice-display-active-field-v4-draft/diagnostic.py';OLD_SOURCE_SHA='852013ae5119197e57a7f538575d91fcb8626ec983ba52fad9d878603ba0f09c'
KIND='duo-post-timeout-owned-app-capability-outer-incomplete-v1';OLD_KIND='duo-coredevice-display-active-field-outer-incomplete-v4'
WORKFLOW='.github/workflows/duo-post-timeout-owned-app-capability-v1-d09.yml';MESSAGE='Observe tiny owned Duo app foreground after actual bootstatus timeout [duo-post-timeout-owned-app-capability-v1]'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def once(s,a,b):need(s.count(a)==1,'exact V4 finalizer transform');return s.replace(a,b)
def previous(repo,ref):
 repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref and re.fullmatch('[a-f0-9]{40}',ref),'exact actual source checkout')
 for c,t in ((ACT,TREE),(FREEZE,FREEZE_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact V4/new source tree');git(repo,'merge-base','--is-ancestor',c,ref)
 p=repo/OLD;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==OLD_SHA and raw==git(repo,'show',ACT+':'+OLD)==git(repo,'show',ref+':'+OLD),'exact frozen V4 finalizer')
 m=types.ModuleType('exact_v4_finalizer');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__)
 text=m.derive(m.previous(repo,ref));need(sha(text.encode())==DERIVED,'exact immutable V4 finalizer');return text
def derive(text):
 need(sha(text.encode())==DERIVED,'exact V4 finalizer bytes')
 s=once(text,"SOURCE='"+OLD_SOURCE+"';SOURCE_SHA='"+OLD_SOURCE_SHA+"'","SOURCE='"+SOURCE+"';SOURCE_SHA='"+SOURCE_SHA+"'")
 s=once(s,"KIND='"+OLD_KIND+"'","KIND='"+KIND+"'")
 s=once(s,'coredevice_active_field_v4_frozen','post_timeout_owned_app_frozen')
 s=once(s,"{'coredeviceDisplay':report}","{'postTimeoutAppProbe':report}")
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
