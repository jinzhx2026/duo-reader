"""Separate tiny app launch/active callback after actual owned bootstatus timeout."""
import argparse,hashlib,importlib.util,os,re,subprocess as sp,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD='ci/duo-coredevice-display-active-field-v4-draft/diagnostic.py';OLD_SHA='852013ae5119197e57a7f538575d91fcb8626ec983ba52fad9d878603ba0f09c'
DERIVED_SHA='7c8e0d78d3eb4d7b8734252ac0cb9cc2a8820583a9c09090e1f64c1a2aed86dd'
FREEZE='1f4436fab17424394fa4425f066b6cb14ce44a77';FREEZE_TREE='170a7165f187bc458198ec3bb3cffe74758fc5cd'
ACT='ae961225d3460f21fc542bacc1faf40c810c6ac1';ACT_TREE='82533157c1b4dfc7f75fa99e8e9091ad950386f2'
HINGE='5c8082da487cced482b415d69932ca1a70025f5a';HINGE_TREE='b782baf9ba1ef000a71fc21fa9e2b7177a72c05b'
OLD_NAME='DuoCoreDeviceDisplayActiveField';NAME='DuoPostTimeoutAppCapability'
OLD_KIND='duo-coredevice-display-active-field-v4';KIND='duo-post-timeout-owned-app-capability-v1'
SOURCE='ci/duo-post-timeout-app-capability-draft'
WORKFLOW='.github/workflows/duo-post-timeout-owned-app-capability-v1-d09.yml'
MESSAGE='Observe tiny owned Duo app foreground after actual bootstatus timeout [duo-post-timeout-owned-app-capability-v1]'
FILE_SHA={'AppDelegate.swift':'b80df439869b4852eb588920d18f72d9a5bd47a8a1c56427e2f395c5f21f1acc','project.yml':'b402055fe62aaf5caea9e27de3f6ee134fe29640e17a2487e0bde94fbe207db8','app_probe.py':'77ea5d00339e35084cd948ed468e99694fa53bdbb14484081e1d30aa4fd45d39'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120)
def once(s,a,b):need(s.count(a)==1,'exact V4 transform anchor');return s.replace(a,b)
def module(raw,p,name):
 m=types.ModuleType(name);m.__file__=str(p);exec(compile(raw,str(p),'exec'),m.__dict__);return m
def previous(repo,ref):
 repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==ref,'exact checked-out source')
 for c,t in ((FREEZE,FREEZE_TREE),(ACT,ACT_TREE),(HINGE,HINGE_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact historical source/actual tree');git(repo,'merge-base','--is-ancestor',c,ref)
 folder=OLD.rsplit('/',1)[0];need(git(repo,'ls-tree','-r',ref,'--',folder)==git(repo,'ls-tree','-r',FREEZE,'--',folder),'exact immutable V4 source')
 p=repo/OLD;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==OLD_SHA and raw==git(repo,'show',ref+':'+OLD)==git(repo,'show',FREEZE+':'+OLD),'exact frozen V4 adapter')
 old=module(raw,p,'exact_v4_app_probe');_,_,t,_=old.previous(repo,ref);text=old.derive(t);need(sha(text.encode())==DERIVED_SHA,'exact V4 derived source')
 for name,h in FILE_SHA.items():
  p=HERE/name;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(p.read_bytes())==h,'exact diagnostic-only source '+name)
 p=HERE/'app_probe.py';helper=module(p.read_bytes(),p,'exact_app_probe_helper')
 return old,text,helper
def derive(text):
 need(sha(text.encode())==DERIVED_SHA,'exact reviewed V4 native/replay')
 s=once(text,"KIND='"+OLD_KIND+"'","KIND='"+KIND+"'");s=once(s,"NAME='"+OLD_NAME+"'","NAME='"+NAME+"'")
 s=once(s,"capabilityPass=False,hostAccepted=host","capabilityPass=False,appInstallReturnedZero=False,installedExactAppObserved=False,appLaunchReturnedPID=False,appForegroundMarkerObserved=False,launchPID=None,foregroundMarker=None,hostAccepted=host")
 s=once(s,"for leaf in ('details','displays'):\n   raw=cmd","for leaf in ('details',):\n   raw=cmd")
 s=once(s,"   report['bootstatusSucceeded']=True","   report['bootstatusSucceeded']=True\n   report['stage']='bootstatus-succeeded-not-timeout-scope';return report")
 start=s.index('  # One explicit owned UUID, one display query');end=s.index(' except Exception as exc:',start)
 s=s[:start]+"""  # Actual strong same-device identity only, after the real timed out
  # bootstatus and actual Booted inventory, model, SDK checks.
  report['stage']='coredevice-details';row=driver.query('details',uid,30)
  report['queryTimings'].append(timing_observation(row));p=outcome(row)
  need(p.returncode==0 and row['jsonState']=='observed','actual returned details required')
  state,evidence=details_evidence(row,uid,NAME);report['detailsIdentity']=state;report['detailsBeforeEvidence']=evidence
  need(state=='same-returned-simulated-uuid','actual owned identity required')
  need(report['bootstatusOutcome']=='timeout-owned-child-exited' and not report['bootstatusSucceeded'] and report['postTimeoutReadOnlyObservationAttempted'] and report['afterBootInventoryReady'] and report['bootModelRuntimeObserved'],'exact post-timeout only route')
  report['readOnlyBootReadiness']='read-only-post-timeout-owned-booted-and-returned-simulated-identity'
  app.lifecycle(driver,cmd,report,uid)
"""+s[end:]
 s=s.replace("'coredeviceDisplay':report","'postTimeoutAppProbe':report")
 # Keep exact prior replay/manifest/cleanup and all raw command verification.
 start=s.index(" return dict(classification=",s.index('def replay('));end=s.index('\ndef classify(',start)
 s=s[:start]+""" good=report['cleanupConfirmed'] is True and report['stage']=='post-timeout-owned-probe-app-foreground-observed' and report['blocker'] is None and report['bootstatusOutcome']=='timeout-owned-child-exited' and not report['bootstatusSucceeded'] and report['appInstallReturnedZero'] and report['installedExactAppObserved'] and report['appLaunchReturnedPID'] and report['appForegroundMarkerObserved']
 return dict(classification='cleanup-unconfirmed-no-capability-proof' if report['deviceCreated'] and report['cleanupConfirmed'] is not True else report['stage'],observedStage=report['stage'],bootstatusOutcome=report['bootstatusOutcome'],bootstatusSucceeded=report['bootstatusSucceeded'],afterBootInventoryReady=report['afterBootInventoryReady'],bootModelRuntimeObserved=report['bootModelRuntimeObserved'],detailsIdentity=report['detailsIdentity'],appInstallReturnedZero=report['appInstallReturnedZero'],installedExactAppObserved=report['installedExactAppObserved'],appLaunchReturnedPID=report['appLaunchReturnedPID'],appForegroundMarkerObserved=report['appForegroundMarkerObserved'],postTimeoutProbeAppForegroundObserved=good,strictCleanup=report['cleanupConfirmed'] is True,productAppReadiness=False,productEvidence=False,capabilityPass=False,mappingObserved=False,nativeHingeVerified=False,physicalDeviceEvidence=False,recordingAttempted=False)
"""+s[end:]
 return s
def load(repo,ref):
 old,text,app=previous(repo,ref);derive(text);base=old.derive;old.derive=lambda t:derive(base(t));m=old.load(Path(repo).resolve(),ref);m.__dict__['app']=app
 m.Actual,m.Replay=app.driver_types(m)
 return m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('check','run','classify'));p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);p.add_argument('--authenticated-proof',type=Path);p.add_argument('--run');p.add_argument('--commit');a=p.parse_args();os.umask(0o077);m=load(a.repo,a.ref)
 if a.mode=='check':m.modules(a.repo,a.ref);print('DUO_POST_TIMEOUT_OWNED_APP_CAPABILITY_SOURCE_ONLY_OK')
 elif a.mode=='run':
  need(a.out is not None and os.environ.get('GITHUB_SHA')==a.ref and re.fullmatch('[1-9][0-9]*',os.environ.get('GITHUB_RUN_ID','')),'authorized exact native invocation required')
  m.run(a.repo,a.ref,a.out);raise SystemExit(2)
 else:
  need(a.ref==a.commit and re.fullmatch('[a-f0-9]{40}',a.commit),'exact receipt commit')
  parent=git(a.repo,'show','-s','--format=%P',a.commit).decode().strip()
  need(re.fullmatch('[a-f0-9]{40}',parent) and git(a.repo,'show','-s','--format=%B',a.commit).decode().rstrip('\n')==MESSAGE and git(a.repo,'diff','--no-renames','--name-status',parent,a.commit).decode().strip()=='A\t'+WORKFLOW,'exact one-path activation')
  print(m.canon(m.classify(a.repo,a.ref,a.authenticated_proof,a.run,a.commit)).decode())
