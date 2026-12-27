"""Exact V2 bracket + one post-bootstatus-timeout read-only readiness route."""
import argparse,hashlib,os,re,subprocess as sp,types
from pathlib import Path
OLD='ci/duo-coredevice-display-bracketed-v2-draft/diagnostic.py';OLD_SHA='7b8c7443d7de52a9b8fa28236d2d946e6b5338c7dbc49725693271e3ffc8d77d'
V2_SHA='5fd365f01e5ac5b05474babba6ac33b1de8469053f7225869c4204795eb92c24'
FREEZE='4cea0e6ed3ce29c52da06344fbae888441726473';TREE='2dbe68af2276e328825a814b0ad7fe7e90799ad3'
ACT='7f3817c42770bb1f9fc11239ca2be95998a29584';ACT_TREE='73680320d3e31ffdd5db29729e0ce09711cc35d0'
OLD_KIND='duo-coredevice-display-bracketed-v2';KIND='duo-coredevice-display-boot-observation-v3'
OLD_NAME='DuoCoreDeviceDisplayBracketed';NAME='DuoCoreDeviceDisplayBootObserved'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def once(s,a,b):need(s.count(a)==1,'exact V2 transform anchor');return s.replace(a,b,1)
def derive(text):
 need(sha(text.encode())==V2_SHA,'exact immutable derived V2 native/receiver')
 s=once(text,"KIND='"+OLD_KIND+"'","KIND='"+KIND+"'")
 s=once(s,"NAME='"+OLD_NAME+"'","NAME='"+NAME+"'")
 s=once(s,"bootAttempted=False,cleanupConfirmed=None,","bootAttempted=False,bootstatusAttempted=False,bootstatusOutcome='not-issued',bootstatusSucceeded=False,postTimeoutReadOnlyObservationAttempted=False,bootModelRuntimeObserved=False,readOnlyBootReadiness='not-established',cleanupConfirmed=None,")
 a="  cmd('boot',SIM+['boot',uid],90);cmd('bootstatus',SIM+['bootstatus',uid,'-b'],180)"
 b="""  cmd('boot',SIM+['boot',uid],90)
  # Preserve the exact 180s owned bootstatus attempt. Only the recorded
  # strict bounded collector timeout with owned child exit admits the
  # already existing independent read-only inventory/identity route.
  report['stage']='bootstatus';report['bootstatusAttempted']=True;report['bootstatusOutcome']='attempted-no-result'
  status=driver.command('bootstatus',SIM+['bootstatus',uid,'-b'],180)
  if status['status']=='timeout-owned-child-exited':
   report['bootstatusOutcome']='timeout-owned-child-exited'
   report['postTimeoutReadOnlyObservationAttempted']=True
  else:
   report['bootstatusOutcome']=status['status']
   p=outcome(status)
   report['bootstatusOutcome']='returned-zero' if p.returncode==0 else 'returned-nonzero'
   need(p.returncode==0,'bootstatus failed')
   report['bootstatusSucceeded']=True"""
 s=once(s,a,b)
 a="  need(cmd('runtime-version',SIM+['getenv',uid,'SIMULATOR_RUNTIME_VERSION'],45).strip()=='27.3','exact booted SDK runtime')"
 s=once(s,a,a+"\n  report['bootModelRuntimeObserved']=True")
 a="""    if state!='same-returned-simulated-uuid':
     report['stage']=leaf+'-schema-review-required' if state=='unknown-schema' else leaf+'-identity-or-properties-rejected';break
    if leaf=='details-after':"""
 b="""    if state!='same-returned-simulated-uuid':
     report['stage']=leaf+'-schema-review-required' if state=='unknown-schema' else leaf+'-identity-or-properties-rejected';break
    if leaf=='details':
     need(report['afterBootInventoryReady'] and report['bootModelRuntimeObserved'],'actual owned booted inventory and model/runtime required')
     need((report['bootstatusSucceeded'] and report['bootstatusOutcome']=='returned-zero' and not report['postTimeoutReadOnlyObservationAttempted']) or (not report['bootstatusSucceeded'] and report['bootstatusOutcome']=='timeout-owned-child-exited' and report['postTimeoutReadOnlyObservationAttempted']),'exact bootstatus/read-only route')
     report['readOnlyBootReadiness']='bootstatus-zero-owned-booted-and-returned-simulated-identity' if report['bootstatusSucceeded'] else 'read-only-post-timeout-owned-booted-and-returned-simulated-identity'
    if leaf=='details-after':"""
 s=once(s,a,b)
 a="observedStage=report['stage'],detailsIdentity=report['detailsIdentity']"
 b="observedStage=report['stage'],bootstatusAttempted=report['bootstatusAttempted'],bootstatusOutcome=report['bootstatusOutcome'],bootstatusSucceeded=report['bootstatusSucceeded'],postTimeoutReadOnlyObservationAttempted=report['postTimeoutReadOnlyObservationAttempted'],afterBootInventoryReady=report['afterBootInventoryReady'],bootModelRuntimeObserved=report['bootModelRuntimeObserved'],observedReadOnlyBootReadiness=report['readOnlyBootReadiness'],readOnlyBootReadiness=report['readOnlyBootReadiness'] if report['cleanupConfirmed'] is True else 'not-confirmed-cleanup',detailsIdentity=report['detailsIdentity']"
 return once(s,a,b)
def previous(repo,ref):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',ref) and git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact checked-out source')
 for c,t in ((FREEZE,TREE),(ACT,ACT_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact V2 source/actual tree');git(repo,'merge-base','--is-ancestor',c,ref)
 folder=OLD.rsplit('/',1)[0];need(git(repo,'ls-tree','-r',ref,'--',folder)==git(repo,'ls-tree','-r',FREEZE,'--',folder),'exact immutable V2 package')
 p=repo/OLD;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and raw==git(repo,'show',ref+':'+OLD)==git(repo,'show',FREEZE+':'+OLD) and sha(raw)==OLD_SHA,'exact immutable V2 adapter')
 m=types.ModuleType('coredevice_boot_v2');m.__file__=str(p);exec(compile(raw,m.__file__,'exec'),m.__dict__)
 old=m.previous(repo,ref);text=m.derive(old);need(sha(text.encode())==V2_SHA,'exact previous V2 derived source');return m,text
def load(repo,ref):
 old,text=previous(repo,ref);derive(text);base=old.derive;old.derive=lambda raw:derive(base(raw))
 return old.load(Path(repo).resolve(),ref)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run','classify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);p.add_argument('--authenticated-proof',type=Path);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args();os.umask(0o077);m=load(a.repo,a.ref)
 if a.mode=='check':m.modules(a.repo,a.ref);print('DUO_COREDEVICE_DISPLAY_BOOT_OBSERVATION_V3_SOURCE_ONLY_OK')
 elif a.mode=='run':
  need(a.out is not None and os.environ.get('GITHUB_SHA')==a.ref and re.fullmatch('[1-9][0-9]*',os.environ.get('GITHUB_RUN_ID','')),'authorized exact native invocation required')
  m.run(a.repo,a.ref,a.out);raise SystemExit(2)
 else:print(m.canon(m.classify(a.repo,a.ref,a.authenticated_proof,a.run,a.commit)).decode())
