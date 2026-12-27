"""Exact V3 private fail-only finalizer + V4 uniform actual field schema source."""
import argparse,hashlib,os,re,subprocess as sp,types
from pathlib import Path
OLD='ci/duo-coredevice-display-boot-observation-v3-outer-draft/finalize.py';OLD_SHA='55a85d7795e36cd9545b8ccf5de406eb44d0c777c290c4deb52e711c0c4bc2ef'
V3_SHA='5c2a79962512b43e51cbf7da3562a70aa47ec6c4da8d9621cee2db9ba379a2f7'
OLD_FREEZE='41bfb78dca5d1ef8064b0a0c25ddc4a9735aa23b';OLD_TREE='678f98f98ea8ea9c7475e632ecc267564ac21515'
ACT='40f45a0e73de5482d70a53951d4c908f8f7552bd';ACT_TREE='10db319f8e44b35c4ab5b14bb2b4d3f77cdb4238'
SOURCE='ci/duo-coredevice-display-active-field-v4-draft/diagnostic.py';SOURCE_SHA='852013ae5119197e57a7f538575d91fcb8626ec983ba52fad9d878603ba0f09c'
OLD_SOURCE='ci/duo-coredevice-display-boot-observation-v3-draft/diagnostic.py';OLD_SOURCE_SHA='42dc331a01af78900a00a0c89cf26f4ab651cad71072387339749e6f56aad28b'
OLD_KIND='duo-coredevice-display-boot-observation-outer-incomplete-v3';KIND='duo-coredevice-display-active-field-outer-incomplete-v4'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def once(s,a,b):need(s.count(a)==1,'exact V3 finalizer transform anchor');return s.replace(a,b,1)
def derive(text):
 need(sha(text.encode())==V3_SHA,'exact immutable derived V3 finalizer')
 s=once(text,"SOURCE='"+OLD_SOURCE+"';SOURCE_SHA='"+OLD_SOURCE_SHA+"'","SOURCE='"+SOURCE+"';SOURCE_SHA='"+SOURCE_SHA+"'")
 s=once(s,"KIND='"+OLD_KIND+"'","KIND='"+KIND+"'")
 # Source wrapper load and strict private replay remain unchanged.
 return once(s,'coredevice_boot_observation_v3_frozen','coredevice_active_field_v4_frozen')
def previous(repo,ref):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',ref) and git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact checked-out source')
 for c,t in ((OLD_FREEZE,OLD_TREE),(ACT,ACT_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact V3 source/actual tree');git(repo,'merge-base','--is-ancestor',c,ref)
 p=repo/OLD;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==OLD_SHA and raw==git(repo,'show',ref+':'+OLD)==git(repo,'show',ACT+':'+OLD)==git(repo,'show',OLD_FREEZE+':'+OLD),'exact immutable V3 finalizer adapter')
 m=types.ModuleType('v3_readonly_finalizer');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__)
 text=m.derive(m.previous(repo,ref));need(sha(text.encode())==V3_SHA,'exact derived V3 finalizer');return text
def load(repo,ref):
 text=previous(repo,ref);m=types.ModuleType('coredevice_active_field_v4_finalizer');m.__file__=str(Path(repo).resolve()/OLD);exec(compile(derive(text),m.__file__,'exec'),m.__dict__);return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','classify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);p.add_argument('--host-exit',type=int);p.add_argument('--authenticated-proof',type=Path);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args();os.umask(0o077);m=load(a.repo,a.ref)
 if a.mode=='prepare':print(m.prepare(a.repo,a.ref,a.out,a.host_exit))
 else:print(m.canon(m.classify(a.repo,a.ref,a.authenticated_proof,a.run,a.commit)).decode())
