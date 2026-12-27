"""Exact V4 fail-only finalizer rebound to original dual branch replay."""
import argparse,hashlib,math,os,re,subprocess as sp,types
from pathlib import Path
OLD='ci/duo-owned-simulator-pid-v4-outer-draft/finalize.py';OLD_SHA='4dbb327c774ca4570f855fe71bd3bd91fcaddc2ec26b39e1fe9a0ef1c78ba21e'
DERIVED='32a65c51cedad7cda8ab45ef670283111ea9e8559194e71e225a6ed87df08ee0'
ACT='edd1fbcc54507f9122c21f564db83b8c24e7e076';TREE='bd502e4cc961c7ef6427cb955c373ae6e58f82cc'
FREEZE='2cfab82c08b4e05a08db7d6e7ae045a689de6195';FREEZE_TREE='c2cdeeb7839f1e6be24f4d4de72f6c0919ca8e44'
SOURCE='ci/duo-dual-owned-boot-branch-draft/receiver.py';SOURCE_SHA='eed310ba9e6be0f0d662b95ddd81caba02c626804d1e71247fe27402c236b4a6'
RUN='ci/duo-dual-owned-boot-branch-draft/run.py';RUN_SHA='c4c9cab49687950bfa5a2c46cad5ef53cd826a7720a77c5ae290b5de1264ccb9'
OLD_SOURCE='ci/duo-owned-simulator-pid-v4-draft/diagnostic.py';OLD_SOURCE_SHA='06eb2115e22bc9e4d386b257ba21ca9d88a7a6f0f123b7dc71321c376f4b877a'
KIND='duo-one-owned-boot-disjoint-outer-incomplete-v1';OLD_KIND='duo-post-timeout-owned-app-simulator-pid-os-observation-outer-incomplete-v4'
WORKFLOW='.github/workflows/duo-one-owned-boot-disjoint-hinge-or-timeout-v1-d09.yml';MESSAGE='Observe one owned Duo boot with disjoint native hinge or timeout-only probe [duo-one-owned-boot-disjoint-hinge-or-timeout-v1]'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def once(s,a,b):need(s.count(a)==1,'exact V4 finalizer transform');return s.replace(a,b)
def previous(repo,ref):
 repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref and re.fullmatch('[a-f0-9]{40}',ref),'exact actual source checkout')
 for c,t in ((ACT,TREE),(FREEZE,FREEZE_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact V4/dual source tree');git(repo,'merge-base','--is-ancestor',c,ref)
 p=repo/OLD;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==OLD_SHA and raw==git(repo,'show',ACT+':'+OLD)==git(repo,'show',ref+':'+OLD),'exact frozen V4 finalizer')
 m=types.ModuleType('exact_v4_finalizer');m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__)
 text=m.derive(m.previous(repo,ref));need(sha(text.encode())==DERIVED,'exact immutable V4 finalizer');return text
def derive(text):
 need(sha(text.encode())==DERIVED,'exact V4 finalizer bytes')
 s=once(text,"SOURCE='"+OLD_SOURCE+"';SOURCE_SHA='"+OLD_SOURCE_SHA+"'","SOURCE='"+SOURCE+"';SOURCE_SHA='"+SOURCE_SHA+"';RUN='"+RUN+"';RUN_SHA='"+RUN_SHA+"'")
 s=once(s,"KIND='"+OLD_KIND+"'","KIND='"+KIND+"'")
 s=once(s,"CAPS={'checks.json':64<<10","CAPS={'checks.json':32<<20")
 start=s.index('def source(repo,ref):');end=s.index('def read(',start)
 s=s[:start]+"""def source(repo,ref):
 import sys
 repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact dual source checkout')
 folder=SOURCE.rsplit('/',1)[0]
 need(git(repo,'ls-tree','-r',ref,'--',folder)==git(repo,'ls-tree','-r','"""+FREEZE+"""','--',folder),'exact official dual source inventory')
 def exact(n,h):
  p=repo/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==h and raw==git(repo,'show',ref+':'+n),'exact frozen dual source');return p,raw
 p,b=exact(RUN,RUN_SHA);run=types.ModuleType('run');run.__file__=str(p);exec(compile(b,str(p),'exec'),run.__dict__)
 p,b=exact(SOURCE,SOURCE_SHA);receiver=types.ModuleType('exact_dual_private_receiver');receiver.__file__=str(p)
 old=sys.modules.get('run')
 try:
  sys.modules['run']=run;exec(compile(b,str(p),'exec'),receiver.__dict__)
 finally:
  if old is None:sys.modules.pop('run',None)
  else:sys.modules['run']=old
 loaded=receiver.load(repo)
 def replay(contents):
  if ALLOCATION_START is not None:need(receiver.strict(contents['checks.json'])['budget']['allocationStartMonotonic']==ALLOCATION_START,'actual outer physical T0 matches dual source audit')
  return receiver.replay(contents,*loaded)
 return types.SimpleNamespace(replay=replay,classify=lambda repo,ref,root,run,commit:receiver.classify(root,run,commit,repo))
"""+s[end:]
 a="""   report=obj(contents['checks.json']);rows=[obj(x) for x in contents['run.log'].splitlines()]
   need(rows and rows[-1]=={'postTimeoutAppProbe':report},'actual source report/log')
   m.replay(m.modules(repo,ref),report,rows[:-1],contents.get('toolchain.txt'))"""
 s=once(s,a,"   m.replay(contents)")
 s=once(s,"nativeHingeVerified=False,mappingObserved=False,capabilityPass=False,productEvidence=False)","nativeHingeVerified=False,nativeHingeAndBracketedDisplayObservations=False,timeoutProbeForegroundObserved=False,mappingObserved=False,capabilityPass=False,productEvidence=False)")
 return once(s,"strictCleanup=False,mappingObserved=False,capabilityPass=False,productEvidence=False)","strictCleanup=False,nativeHingeVerified=False,nativeHingeAndBracketedDisplayObservations=False,timeoutProbeForegroundObserved=False,mappingObserved=False,capabilityPass=False,productEvidence=False)")
def load(repo,ref):
 text=previous(repo,ref);m=types.ModuleType('dual_owned_boot_finalizer');m.__file__=str(Path(repo).resolve()/OLD);exec(compile(derive(text),m.__file__,'exec'),m.__dict__);m.ALLOCATION_START=None;return m
def verify_identity(repo,ref,commit):
 need(ref==commit and re.fullmatch('[a-f0-9]{40}',commit),'exact actual receipt identity')
 parent=git(repo,'show','-s','--format=%P',commit).decode().strip()
 need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'show','-s','--format=%B',commit).decode().rstrip('\n')==MESSAGE and git(repo,'diff','--no-renames','--name-status',parent,commit).decode().strip()=='A\t'+WORKFLOW,'exact single workflow activation')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','classify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);p.add_argument('--host-exit',type=int);p.add_argument('--allocation-start',type=float);p.add_argument('--authenticated-proof',type=Path);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args();os.umask(0o077);m=load(a.repo,a.ref)
 if a.mode=='prepare':
  need(a.allocation_start is not None and math.isfinite(a.allocation_start) and a.allocation_start>0,'exact outer physical allocation T0');m.ALLOCATION_START=a.allocation_start;print(m.prepare(a.repo,a.ref,a.out,a.host_exit))
 else:verify_identity(a.repo,a.ref,a.commit);print(m.canon(m.classify(a.repo,a.ref,a.authenticated_proof,a.run,a.commit)).decode())
