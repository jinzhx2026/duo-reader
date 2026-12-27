"""Exact V6 authenticated failed receipt: closed-before row only, never full proof."""
import argparse,hashlib,importlib.util,json,subprocess as sp
from pathlib import Path
SOURCE='ci/duo-pose-query-window-v6-draft'
FREEZE='93f6b67d9a9ee9bfeea0448705e29f5cc62c6638';TREE='b78802e9d6a3792751d0732aeaa7aa5832ab04bb'
ACT='25ec8d5717f8573acca4791c749522868e675c84';ACT_TREE='cf4fa68caf81965606e60bc4613da1ed24ac643d'
WORKFLOW='.github/workflows/duo-native-pose-mapping-io-v6-d09.yml';WORKFLOW_SHA='3da50ef07e7788e49f5c80661b1049988c94f6f99058420dc6f8fdbe8102624e'
RUN='52063429338'
DIAG_SHA='f5a215cc9560daac91942876aea22baa487ff6b1e72a036faebb86593d7ea04a'
DERIVED_SHA='d2a8f6244eb007c1b3966acc4cf894f2984fb22fa87bfa12233bd8cba05f2fa2'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def once(text,a,b):
 need(text.count(a)==1,'exact V6 partial derivation anchor');return text.replace(a,b,1)
def derive(raw):
 """Extract existing V6 positive prefix; replace final-full gates with the
 exact one-row failure route. The old positive function is never modified."""
 need(sha(raw.encode())==DERIVED_SHA,'exact derived V6 receiver')
 text=raw[raw.index('def positive('):raw.index('def classify(')]
 text=once(text,'def positive(contents,r,v,rec):','def partial_closed(contents,r,v,rec):')
 a=text.index("    if report.get('nativeHingeVerified')");b=text.index("    need(report.get('metalReady')",a)
 text=text[:a]+"""    need(report.get('nativeHingeVerified') is False and report.get('mappingObserved') is False and report.get('blocker')=='TimeoutError: native marker deadline' and report.get('deviceCreated') is True,'exact failed V6 marker-deadline route')
    need(not any(k in report for k in ('closedBothBefore','closedBothAfter','portsConsistent')),'no completed-pose capability claims')
"""+text[b:]
 text=once(text,"'pose-closed-before','@pose','pose-opened','@pose','pose-closed-after','@pose','summary','exact-tests','@diagnostic'","'pose-closed-before','@pose','@diagnostic'")
 text=once(text,"for phase in r.PHASES:fixed['pose-'+phase]","for phase in r.PHASES[:1]:fixed['pose-'+phase]")
 a=text.index("    for l,kind in [('summary','summary')");b=text.index('    maps=[]',a)
 text=text[:a]+"""    items=report.get('rows');need(type(items) is list and len(items)==1,'exact completed closed-before row only')
    # V6 failure has no actual XCTest summary. Do not fabricate its start
    # bracket; this checks only the observed request/pre/query/ACK/end order.
    last=r.num(items[0]['request']['requestEpoch'])
"""+text[b:]
 text=once(text,'for i,phase in enumerate(r.PHASES):','for i,phase in enumerate(r.PHASES[:1]):')
 a=text.index("    need(last<=r.num(summary['finishTime'])")
 text=text[:a]+"""    item=items[0]
    need(set(maps[0])=={'LCD','LCD-1'},'actual closed-before dual LCD map')
    interrupted=any(x.strip()=='** BUILD INTERRUPTED **' for x in contents['run.log'].decode('utf8','strict').splitlines())
    need(interrupted,'actual V6 interruption console marker')
    return {'classification':'authenticated-closed-before-row-only-failed','completedPoseRows':1,'closedBeforeObserved':True,'closedBeforeBothLCDObserved':True,'closedBeforePorts':maps[0],'querySeconds':r.num(item['queryEnd'])-r.num(item['queryStart']),'requestToAckSeconds':r.num(item['ackEpoch'])-r.num(item['request']['requestEpoch']),'nextOpenedMarkerObserved':False,'xcodeInterruptedMarkerObserved':True,'cleanupConfirmed':True,'fullXCTestResultObserved':False,'openedObserved':False,'closedAfterObserved':False,'nativelyMappedAllPoses':False,'nativeHingeVerified':False,'mappingObserved':False,'pairedMappingPrerequisiteObserved':False,'productEvidence':False,'recordingAttempted':False,'causeOfMissingMarker':'not-established'}
"""
 return text
def load(repo,commit=ACT):
 repo=Path(repo).resolve();need(commit==ACT,'exact historical V6 activation only');head=git(repo,'rev-parse','HEAD').decode().strip()
 for ref,tree in ((FREEZE,TREE),(ACT,ACT_TREE)):
  git(repo,'merge-base','--is-ancestor',ref,head);need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact V6 history')
 need(sha(git(repo,'show',ACT+':'+WORKFLOW))==WORKFLOW_SHA,'exact V6 workflow')
 need(git(repo,'ls-tree','-r',head,'--',SOURCE)==git(repo,'ls-tree','-r',FREEZE,'--',SOURCE)==git(repo,'ls-tree','-r',ACT,'--',SOURCE),'exact frozen V6 package')
 path=repo/SOURCE/'diagnostic.py';raw=path.read_bytes()
 need(path.resolve()==path and path.is_file() and path.stat().st_nlink==1 and raw==git(repo,'show',ACT+':'+SOURCE+'/diagnostic.py') and sha(raw)==DIAG_SHA,'exact V6 receiver bytes')
 spec=importlib.util.spec_from_file_location('v6_partial_original_receiver',path);d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
 _,prior=d.previous(repo);text=derive(d.derive(prior));m=d.load(repo)
 exec(compile(text,str(path),'exec'),m.__dict__)
 return m
def classify(root,run,commit,repo):
 need(run==RUN and commit==ACT,'exact previously authenticated V6 run and commit')
 m=load(repo,commit);contents=m.authenticated(root,run,commit)
 # Authentication of the archive itself is upstream; this only accepts the
 # exact extracted D09 member manifest and replays the exact source gates.
 return m.partial_closed(contents,*m.sources(repo))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--authenticated-proof',required=True,type=Path);p.add_argument('--repo',required=True,type=Path);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);a=p.parse_args()
 try:print(json.dumps(classify(a.authenticated_proof,a.run,a.commit,a.repo),sort_keys=True))
 except (ValueError,RuntimeError,OSError,KeyError,TypeError,sp.SubprocessError) as exc:print('PARTIAL V6 RECEIPT REJECTED',type(exc).__name__);raise SystemExit(1)
