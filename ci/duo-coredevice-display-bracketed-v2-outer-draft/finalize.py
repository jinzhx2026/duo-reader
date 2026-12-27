"""Exact V1 fail-only finalizer with distinct V2 frozen source/replay binding."""
import argparse,hashlib,os,re,subprocess as sp,types
from pathlib import Path
OLD='ci/duo-coredevice-display-readonly-outer-draft/finalize.py';OLD_SHA='90c22ac9aea390fd28b4dc35e73eba3d718227bf1b65bc258c2f441e1a46ee74'
OLD_FREEZE='21977d2f29f8eea4741bfdaa651fa4b42a529d8a';OLD_TREE='b12518d342d560595d7e392da131d847a226107d'
ACT='8b7d50238355bec276d8406e0c131e3f0290c5e0';ACT_TREE='eae77d9ad98063bd2a9f0e88f5f5b69f57ff45ce'
SOURCE='ci/duo-coredevice-display-bracketed-v2-draft/diagnostic.py';SOURCE_SHA='7b8c7443d7de52a9b8fa28236d2d946e6b5338c7dbc49725693271e3ffc8d77d'
OLD_SOURCE='ci/duo-coredevice-display-readonly-draft/diagnostic.py';OLD_SOURCE_SHA='aa66453762d28e1cb436f84c3977e4f7cb3ca9bc3ddee29d7c8aada00ffc079c'
OLD_KIND='duo-coredevice-display-readonly-outer-incomplete-v1';KIND='duo-coredevice-display-bracketed-outer-incomplete-v2'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def once(s,a,b):need(s.count(a)==1,'exact V1 finalizer transform anchor');return s.replace(a,b,1)
def derive(raw):
 need(sha(raw)==OLD_SHA,'exact immutable V1 finalizer');s=raw.decode()
 s=once(s,"SOURCE='"+OLD_SOURCE+"';SOURCE_SHA='"+OLD_SOURCE_SHA+"'","SOURCE='"+SOURCE+"';SOURCE_SHA='"+SOURCE_SHA+"'")
 s=once(s,"KIND='"+OLD_KIND+"'","KIND='"+KIND+"'")
 # V2 wrapper loads the exact derived V1+bracket implementation; use its
 # proven check/replay/classify rather than wrapper module globals.
 a="m=types.ModuleType('coredevice_readonly_frozen');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m"
 b="m=types.ModuleType('coredevice_bracketed_v2_frozen');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m.load(repo,ref)"
 return once(s,a,b)
def previous(repo,ref):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',ref) and git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact checked-out source')
 for c,t in ((OLD_FREEZE,OLD_TREE),(ACT,ACT_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact prior source/actual tree');git(repo,'merge-base','--is-ancestor',c,ref)
 p=repo/OLD;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and raw==git(repo,'show',ref+':'+OLD)==git(repo,'show',ACT+':'+OLD)==git(repo,'show',OLD_FREEZE+':'+OLD),'exact committed V1 finalizer')
 need(sha(raw)==OLD_SHA,'exact V1 finalizer hash');return raw
def load(repo,ref):
 raw=previous(repo,ref);m=types.ModuleType('coredevice_bracketed_v2_finalizer');m.__file__=str(Path(repo).resolve()/OLD);exec(compile(derive(raw),m.__file__,'exec'),m.__dict__);return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','classify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);p.add_argument('--host-exit',type=int);p.add_argument('--authenticated-proof',type=Path);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args();os.umask(0o077);m=load(a.repo,a.ref)
 if a.mode=='prepare':print(m.prepare(a.repo,a.ref,a.out,a.host_exit))
 else:print(m.canon(m.classify(a.repo,a.ref,a.authenticated_proof,a.run,a.commit)).decode())
