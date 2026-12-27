"""Exact V7 failed D09 receiver: unchanged full pose gates, distinct stage-only partial."""
import argparse,hashlib,importlib.util,json,math,re,subprocess as sp
from pathlib import Path
SOURCE='ci/duo-pose-open-stage-v7-draft'
FREEZE='9116a3d7e87f7b3091f9f38dbcc520900e69de1b';TREE='a11ff29abb4fb9aba2e0a24b85bdf7aeba96b2d9'
SOURCE_SHA={'DuoPoseMappingUITests.swift':'16ca97cc44a417c42a470aad8fcbc00bab26d1a6a98526b46e8e5ebbe5f33bee','README.md':'17592379160750194e4a4bf54a20759afa9159e1084a55848ed5ab37119ccdb0','run.py':'99a344e45429d1fa259f6b5a9ebc96b0a0ebd2ba3bf9c5d28e096f0f0a133ad6','test_stage.py':'802e86cf123f1a0ef350130ccdabfe672f505f5b066f66d3f8e8b53cbd3bd5cd'}
OLD='ci/duo-pose-query-window-v6-draft'
OLD_FREEZE='93f6b67d9a9ee9bfeea0448705e29f5cc62c6638';OLD_TREE='b78802e9d6a3792751d0732aeaa7aa5832ab04bb'
OLD_ACT='25ec8d5717f8573acca4791c749522868e675c84';OLD_ACT_TREE='cf4fa68caf81965606e60bc4613da1ed24ac643d'
OLD_SHA='f5a215cc9560daac91942876aea22baa487ff6b1e72a036faebb86593d7ea04a'
DERIVED_SHA='d2a8f6244eb007c1b3966acc4cf894f2984fb22fa87bfa12233bd8cba05f2fa2'
KIND='duo-native-pose-mapping-open-stage-v7';OLD_KIND='duo-native-pose-mapping-query-window-v6'
DIR='ci/duo-pose-open-stage-v7-receiver-draft'
WORKFLOW='.github/workflows/duo-native-pose-mapping-open-stage-v7-d09.yml'
MESSAGE='Observe actual native Duo pose with passive opened-marker stage diagnostics [duo-native-pose-mapping-open-stage-v7]'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def once(text,a,b):
 need(text.count(a)==1,'exact V6 receiver transform anchor');return text.replace(a,b,1)
def exact(repo,head,path,pin,ref):
 p=repo/path;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==pin and raw==git(repo,'show',head+':'+path)==git(repo,'show',ref+':'+path),'exact receiver dependency '+path);return p
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def positive_source(raw):
 need(sha(raw.encode())==DERIVED_SHA,'exact derived V6 receiver')
 text=raw[raw.index('def positive('):raw.index('def classify(')]
 text=once(text,"report.get('kind')=='"+OLD_KIND+"'","report.get('kind')=='"+KIND+"'")
 anchor="        need(report.get('nativeHingeVerified') is not True and report.get('mappingObserved') is not True,'contradictory diagnostic flags')"
 text=once(text,anchor,anchor+"\n        if 'openedObservation' in report:return partial_stage(contents,r,v,rec)")
 anchor="    need('blocker' not in report and report.get('deviceCreated') is True,'false positive with blocker')"
 return once(text,anchor,anchor+"\n    need('openedObservation' not in report,'failure-only stage observation cannot accompany full pose result')")
def partial_source(raw):
 need(sha(raw.encode())==DERIVED_SHA,'exact derived V6 receiver')
 text=raw[raw.index('def positive('):raw.index('def classify(')]
 text=once(text,'def positive(contents,r,v,rec):','def partial_stage(contents,r,v,rec):')
 text=once(text,"report.get('kind')=='"+OLD_KIND+"'","report.get('kind')=='"+KIND+"'")
 a=text.index("    if report.get('nativeHingeVerified')");b=text.index("    need(report.get('metalReady')",a)
 text=text[:a]+"""    need(report.get('nativeHingeVerified') is False and report.get('mappingObserved') is False and report.get('deviceCreated') is True,'exact failed V7 stage route')
    need(not any(k in report for k in ('closedBothBefore','closedBothAfter','portsConsistent')),'no complete-pose claims in partial route')
    observation=report.get('openedObservation');blocker=report.get('blocker')
    need(type(observation) is dict and type(blocker) is str and 0<len(blocker)<=600 and type(observation.get('waitError')) is str and blocker.startswith(observation['waitError']+': '),'stage observation/blocker class mismatch')
"""+text[b:]
 text=once(text,"'pose-closed-before','@pose','pose-opened','@pose','pose-closed-after','@pose','summary','exact-tests','@diagnostic'","'pose-closed-before','@pose','@diagnostic'")
 text=once(text,"for phase in r.PHASES:fixed['pose-'+phase]","for phase in r.PHASES[:1]:fixed['pose-'+phase]")
 a=text.index("    for l,kind in [('summary','summary')");b=text.index('    maps=[]',a)
 text=text[:a]+"""    items=report.get('rows');need(type(items) is list and len(items)==1,'exact completed closed-before row only')
    # V7 captures original testSince but not a full XCTest summary on this
    # failure path; no summary bracket or successful case is claimed.
    last=r.num(observation['testSince'])
"""+text[b:]
 text=once(text,'for i,phase in enumerate(r.PHASES):','for i,phase in enumerate(r.PHASES[:1]):')
 a=text.index("    need(last<=r.num(summary['finishTime'])")
 text=text[:a]+"""    item=items[0];stages=stage_verify(observation,item)
    interrupted=any(x.strip()=='** BUILD INTERRUPTED **' for x in contents['run.log'].decode('utf8','strict').splitlines())
    return {'classification':'authenticated-closed-before-row-opened-stage-observation-failed','completedPoseRows':1,'closedBeforeObserved':True,'closedBeforeBothLCDObserved':set(maps[0])=={'LCD','LCD-1'},'closedBeforePorts':maps[0],'querySeconds':r.num(item['queryEnd'])-r.num(item['queryStart']),'requestToAckSeconds':r.num(item['ackEpoch'])-r.num(item['request']['requestEpoch']),'openedStageObservation':stages,'openedStartMarkerObserved':stages['startMarkerObserved'],'xcodeInterruptedMarkerObserved':interrupted,'cleanupConfirmed':True,'fullXCTestResultObserved':False,'openedObserved':False,'closedAfterObserved':False,'nativeHingeVerified':False,'mappingObserved':False,'pairedMappingPrerequisiteObserved':False,'productEvidence':False,'recordingAttempted':False,'causeOfMissingMarker':'not-established'}
"""
 return text
def stage_bound(stage,observation,previous):
 result=stage.verify_observation(observation,previous)
 marker=observation['startMarker']
 if marker is not None:
  journal=[stage.unpack(member,f'opened-stage-{i:04d}.json',stage.MAX_RAW) for i,member in enumerate(observation['markers'])]
  last=journal[-1] if journal else None
  if last and last['stage']=='verify-return':
   angle=last['details']['radians']
   need(stage.finite(angle) and abs(angle-math.pi)<=.05,'opened start contradicts terminal wrong hinge readback')
  need(not last or last['stage']!='stable-timeout','opened start contradicts terminal stable timeout')
  opened=stage.unpack(marker,'opened.start.json',8192)
  first=[row['details']['radians'] for row in journal if row['stage']=='from-return']
  if first:need(len(first)==1 and stage.finite(first[0]) and opened['fromRadians']==first[0],'opened start fromRadians differs from observed getter')
 # Stage epoch is sampled before atomic write. Observed at later capture;
 # timestamp <= wait end does not prove file availability at that time.
 result=dict(result);result['lastStageWithRecordedEpochAtOrBeforeWaitEnd']=result.pop('lastObservedByWaitEnd')
 result['fileAvailabilityAtWaitEnd']='not-established'
 return result
def load(repo):
 repo=Path(repo).resolve();head=git(repo,'rev-parse','HEAD').decode().strip()
 for ref,tree in ((FREEZE,TREE),(OLD_FREEZE,OLD_TREE),(OLD_ACT,OLD_ACT_TREE)):
  git(repo,'merge-base','--is-ancestor',ref,head);need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact frozen V7/V6 source history')
 for folder,ref in ((SOURCE,FREEZE),(OLD,OLD_FREEZE)):
  need(git(repo,'ls-tree','-r',head,'--',folder)==git(repo,'ls-tree','-r',ref,'--',folder),'exact immutable stage/prior source '+folder)
 for n,h in SOURCE_SHA.items():exact(repo,head,SOURCE+'/'+n,h,FREEZE)
 stage=module('v7_exact_stage_runtime',repo/SOURCE/'run.py')
 path=exact(repo,head,OLD+'/diagnostic.py',OLD_SHA,OLD_FREEZE)
 prior=module('v7_exact_v6_receiver',path);_,text=prior.previous(repo);raw=prior.derive(text)
 m=prior.load(repo);m.__dict__['stage_verify']=lambda observation,previous:stage_bound(stage,observation,previous)
 exec(compile(positive_source(raw)+'\n'+partial_source(raw),str(path),'exec'),m.__dict__)
 return m
def classify(root,run,commit,repo):
 repo=Path(repo).resolve();head=git(repo,'rev-parse','HEAD').decode().strip()
 need(re.fullmatch('[0-9]{1,20}',run) and re.fullmatch('[a-f0-9]{40}',commit),'exact authenticated run/commit identity')
 git(repo,'merge-base','--is-ancestor',FREEZE,commit);git(repo,'merge-base','--is-ancestor',commit,head)
 need(git(repo,'ls-tree','-r',commit,'--',SOURCE)==git(repo,'ls-tree','-r',FREEZE,'--',SOURCE),'actual V7 source identity')
 need(git(repo,'ls-tree','-r',commit,'--',DIR)==git(repo,'ls-tree','-r',head,'--',DIR) and (repo/DIR/'diagnostic.py').read_bytes()==git(repo,'show',commit+':'+DIR+'/diagnostic.py')==Path(__file__).read_bytes(),'exact actual V7 receiver identity')
 parent=git(repo,'show','-s','--format=%P',commit).decode().strip();need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'show','-s','--format=%B',commit).decode().rstrip('\n')==MESSAGE and git(repo,'diff','--no-renames','--name-status',parent,commit).decode().strip()=='A\t'+WORKFLOW,'exact one-path actual V7 activation')
 m=load(repo);return m.classify(root,run,commit,repo)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--authenticated-proof',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
 try:print(json.dumps(classify(a.authenticated_proof,a.run,a.commit,a.repo),sort_keys=True))
 except (ValueError,RuntimeError,OSError,TypeError,KeyError,sp.SubprocessError) as exc:print('PRIVATE V7 RECEIPT REJECTED',type(exc).__name__);raise SystemExit(1)
