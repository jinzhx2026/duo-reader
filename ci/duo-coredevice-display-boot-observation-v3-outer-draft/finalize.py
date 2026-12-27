"""Exact V2 private fail-only finalizer + V3 boot-observation source binding."""
import argparse,hashlib,os,re,subprocess as sp,types
from pathlib import Path
OLD='ci/duo-coredevice-display-bracketed-v2-outer-draft/finalize.py';OLD_SHA='22207efbdf700ff460c921ef2798bc595d37c0a81180361dc63cf21f208d04bf'
V2_SHA='ec532e4cc7c0a338872e9cd2d18db6d6231cf2cce02872052e3556fb0485a587'
OLD_FREEZE='67a4fae255b58f64782f0202122091cf247149a2';OLD_TREE='0e891007c2ac41c936beb6a9bd20f4ec9714fab3'
ACT='7f3817c42770bb1f9fc11239ca2be95998a29584';ACT_TREE='73680320d3e31ffdd5db29729e0ce09711cc35d0'
SOURCE='ci/duo-coredevice-display-boot-observation-v3-draft/diagnostic.py';SOURCE_SHA='42dc331a01af78900a00a0c89cf26f4ab651cad71072387339749e6f56aad28b'
OLD_SOURCE='ci/duo-coredevice-display-bracketed-v2-draft/diagnostic.py';OLD_SOURCE_SHA='7b8c7443d7de52a9b8fa28236d2d946e6b5338c7dbc49725693271e3ffc8d77d'
OLD_KIND='duo-coredevice-display-bracketed-outer-incomplete-v2';KIND='duo-coredevice-display-boot-observation-outer-incomplete-v3'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def once(s,a,b):need(s.count(a)==1,'exact V2 finalizer transform anchor');return s.replace(a,b,1)
def derive(text):
 need(sha(text.encode())==V2_SHA,'exact immutable derived V2 finalizer')
 s=once(text,"SOURCE='"+OLD_SOURCE+"';SOURCE_SHA='"+OLD_SOURCE_SHA+"'","SOURCE='"+SOURCE+"';SOURCE_SHA='"+SOURCE_SHA+"'")
 s=once(s,"KIND='"+OLD_KIND+"'","KIND='"+KIND+"'")
 # Both wrappers expose exact load(repo,ref). Preserve independent replay.
 return once(s,"coredevice_bracketed_v2_frozen","coredevice_boot_observation_v3_frozen")
def previous(repo,ref):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',ref) and git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact checked-out source')
 for c,t in ((OLD_FREEZE,OLD_TREE),(ACT,ACT_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact V2 source/actual tree');git(repo,'merge-base','--is-ancestor',c,ref)
 p=repo/OLD;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==OLD_SHA and raw==git(repo,'show',ref+':'+OLD)==git(repo,'show',ACT+':'+OLD)==git(repo,'show',OLD_FREEZE+':'+OLD),'exact immutable V2 finalizer adapter')
 m=types.ModuleType('v2_readonly_finalizer');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__)
 text=m.derive(m.previous(repo,ref));need(sha(text.encode())==V2_SHA,'exact derived V2 finalizer');return text
def load(repo,ref):
 text=previous(repo,ref);m=types.ModuleType('coredevice_boot_observation_v3_finalizer');m.__file__=str(Path(repo).resolve()/OLD);exec(compile(derive(text),m.__file__,'exec'),m.__dict__);return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','classify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);p.add_argument('--host-exit',type=int);p.add_argument('--authenticated-proof',type=Path);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args();os.umask(0o077);m=load(a.repo,a.ref)
 if a.mode=='prepare':print(m.prepare(a.repo,a.ref,a.out,a.host_exit))
 else:print(m.canon(m.classify(a.repo,a.ref,a.authenticated_proof,a.run,a.commit)).decode())
