"""Independent bracketed native hinge replay; never simulator port mapping."""
import argparse,hashlib,importlib.util,json,re,subprocess as sp
from pathlib import Path
HERE=Path(__file__).resolve().parent
V6='ci/duo-pose-query-window-v6-draft/diagnostic.py';V6_SHA='f5a215cc9560daac91942876aea22baa487ff6b1e72a036faebb86593d7ea04a'
V6_FREEZE='93f6b67d9a9ee9bfeea0448705e29f5cc62c6638';V6_TREE='b78802e9d6a3792751d0732aeaa7aa5832ab04bb'
V6_DERIVED='d2a8f6244eb007c1b3966acc4cf894f2984fb22fa87bfa12233bd8cba05f2fa2'
V7='ci/duo-pose-open-stage-v7-receiver-draft/diagnostic.py';V7_SHA='1d4004462b37d7f1bed063bc73ae9a62a9e2f5f04cb6b3415134b4264abf7d00'
V7_FREEZE='2a3840b14c93e98f1b6f3fbccd4f052353c57078';V7_TREE='e0ca1b7e3d0323b652d854439c50d403783d76cd'
DIR='ci/duo-pose-coredevice-bracketed-draft'
WORKFLOW='.github/workflows/duo-native-hinge-coredevice-bracketed-v1-d09.yml'
MESSAGE='Observe actual Duo native hinge and CoreDevice bracketed displays [duo-native-hinge-coredevice-bracketed-v1]'
KIND='duo-native-hinge-coredevice-bracketed-v1'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def once(s,a,b):need(s.count(a)==1,'exact V6 replay transform anchor');return s.replace(a,b,1)
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def exact(repo,ref,n,h,freeze):
 p=repo/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==h and raw==git(repo,'show',ref+':'+n)==git(repo,'show',freeze+':'+n),'exact receiver dependency');return p
def source_parts(text):
 need(sha(text.encode())==V6_DERIVED,'exact reviewed V6 receiver')
 a=text.index('def rows_from_log(');b=text.index('def positive(',a);rows=text[a:b]
 rows=once(rows,'pose|diagnostic|inventoryTimeout)','pose|diagnostic|inventoryTimeout|coredeviceBracketStart|coredeviceBracketQuery)')
 rows=once(rows,"{'argv','label','exactInvocation','pose','diagnostic','inventoryTimeout'}","{'argv','label','exactInvocation','pose','diagnostic','inventoryTimeout','coredeviceBracketStart','coredeviceBracketQuery'}")
 rows=once(rows,"{'diagnostic'},{'inventoryTimeout'})","{'diagnostic'},{'inventoryTimeout'},{'coredeviceBracketStart'},{'coredeviceBracketQuery'})")
 # Preserve V6 exact startup/owned build/toolchain gates. Replace only
 # ledger prefix admission and remove assumptions about IO-port commands.
 a=text.index("    need(report.get('metalReady') is True",b);z=text.index("    for l,kind in [('summary','summary')",a);startup=text[a:z]
 startup=once(startup,"expect=['xcode','sdk','runtimes','types','before-create','create','boot','bootstatus','after-boot','model','runtime-version','fresh-apps','xcodegen','build','@invocation','pose-closed-before','@pose','pose-opened','@pose','pose-closed-after','@pose','summary','exact-tests','@diagnostic']","expect=['xcode','sdk','coredevice-details-help','coredevice-displays-help','runtimes','types','before-create','create','boot','bootstatus','after-boot','model','runtime-version','fresh-apps','xcodegen','build','@invocation']")
 startup=once(startup,"if installed:expect[3:3]","if installed:expect[5:5]")
 startup=once(startup,"if retried:expect[8+offset:8+offset]","if retried:expect[10+offset:10+offset]")
 startup=once(startup,"need(names==expect,'missing/duplicate/out-of-order exact host commands')","need(names[:len(expect)]==expect,'missing/duplicate/out-of-order exact startup commands')")
 startup=once(startup,"records[8+offset]['inventoryTimeout']","records[10+offset]['inventoryTimeout']")
 startup=once(startup,"commands={row['label']:row for row in records if 'label' in row}","commands={row['label']:row for row in records[:len(expect)] if 'label' in row}")
 startup=once(startup,"    for phase in r.PHASES:fixed['pose-'+phase]=sim+['io',uid,'enumerate']","    for leaf in ('details','displays'):fixed['coredevice-'+leaf+'-help']=core.DEV+[leaf,'--help']")
 startup=once(startup,"    before_status=runtime_state", "    for leaf in ('details','displays'):core.help_ok(commands['coredevice-'+leaf+'-help']['stdout'],leaf)\n    before_status=runtime_state")
 startup=once(startup,"invocation=records[14+offset+retry_offset+metal_offset]['exactInvocation']","invocation=records[len(expect)-1]['exactInvocation']")
 startup='def startup_gate(contents,report,r,v,rec,metal_labels,core):\n    metal_offset=len(metal_labels)\n'+startup+"    return records[len(expect):-1],uid,bundle,installed,retried\n"
 a=z;b=text.index("    last=r.num(summary['startTime'])",a);summary=text[a:b]
 summary='def summary_gate(tail,r,v,uid,bundle):\n    need(len(tail)==2 and all(set(x)=={"label","argv","code","stdout","stderr"} and type(x["code"]) is int and x["code"]==0 and type(x["stdout"]) is type(x["stderr"]) is str and max(len(x["stdout"].encode()),len(x["stderr"].encode()))<=1<<20 for x in tail) and [x["label"] for x in tail]==["summary","exact-tests"],"exact actual completed XCTest results")\n    commands={x["label"]:x for x in tail}\n'+summary+'    return summary\n'
 return rows+'\n'+startup+'\n'+summary
def load(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 for c,t in ((V6_FREEZE,V6_TREE),(V7_FREEZE,V7_TREE)):
  need(git(repo,'rev-parse',c+'^{tree}').decode().strip()==t,'exact prior receiver freeze');git(repo,'merge-base','--is-ancestor',c,ref)
 v6=module('native_bracket_exact_v6_receiver',exact(repo,ref,V6,V6_SHA,V6_FREEZE));_,text=v6.previous(repo);raw=v6.derive(text)
 m=v6.load(repo);exec(compile(source_parts(raw),str(repo/V6),'exec'),m.__dict__)
 v7=module('native_bracket_exact_v7_receiver',exact(repo,ref,V7,V7_SHA,V7_FREEZE))
 runtime=module('native_bracket_run',HERE/'run.py');native=runtime.load(repo)
 _,v,rec=m.sources(repo)
 stage=module('native_bracket_v7_stage',repo/runtime.OLD)
 return m,native,v,rec,v7,stage
def result_base():
 return dict(nativeHingeVerified=False,nativeHingeAndBracketedDisplayObservations=False,mappingObserved=False,pairedMappingPrerequisiteObserved=False,capabilityPass=False,productEvidence=False,physicalDeviceEvidence=False,recordingAttempted=False)
def result_partial(report,completed,observations,pending,stage):
 return dict(result_base(),classification='partial-native-hinge-coredevice-observation-no-full-proof',completedPoseRows=len(completed),observationsByPhase=observations,pendingPhase=pending,openedStageObservation=stage,strictCleanup=True,fullXCTestResultObserved=False)
def replay(contents,m,r,v,rec,v7,stage):
 core=r.core;br=r.bracket;report=m.parse(contents['checks.json'])
 need(type(report) is dict and report.get('kind')==KIND and all(report.get(k) is False for k in ('recordingAttempted','productEvidence','physicalDeviceEvidence','sameCaseEvidence','fullEvidencePass','mappingObserved')),'diagnostic-only scope; no mapping promotion')
 need(type(report.get('nativeHingeVerified')) is bool and report.get('nativeHingeAndBracketedDisplayObservations') is report['nativeHingeVerified'] and not any(k in report for k in ('closedBothBefore','closedBothAfter','portsConsistent','pairedMappingPrerequisiteObserved')),'exact native observation scope')
 need(len(contents['run.log'])<=br.MAX_LOG,'bounded private pose ledger')
 records=m.rows_from_log(contents['run.log']);need(records and set(records[-1])=={'diagnostic'} and m.same(records[-1]['diagnostic'],report),'exact diagnostic/report ledger')
 metal_labels=m.metal_ledger(report,records)
 inv=[x for x in records if 'exactInvocation' in x]
 if not inv:
  need(report['nativeHingeVerified'] is False and report['rows']==[] and not any(set(x)&{'coredeviceBracketStart','coredeviceBracketQuery','pose'} for x in records) and 'openedObservation' not in report,'no native phase before actual XCTest')
  return dict(result_base(),classification='blocked-before-native-case-no-pose-proof',completedPoseRows=0,strictCleanup=report.get('cleanupConfirmed') is True)
 need(len(inv)==1,'exact sole XCTest invocation')
 if report.get('cleanupConfirmed') is not True or not m.same(report.get('cleanupReport'),m.STRICT):
  need(report['nativeHingeVerified'] is False,'no positive native proof without strict cleanup')
  return dict(result_base(),classification='cleanup-unconfirmed-no-pose-proof',completedPoseRows=0,strictCleanup=False)
 tail,uid,bundle,installed,retried=m.startup_gate(contents,report,r,v,rec,metal_labels,core)
 since=report.get('testSince');deadline=report.get('caseDeadlineMonotonic')
 need(br.finite(since,deadline) and since>0 and deadline>=br.GLOBAL,'exact actual native test clocks')
 last=since;session=None;paths=set();completed=[];observations={};pending=None;position=0
 for phase in r.PHASES:
  if position==len(tail) or 'label' in tail[position]:break
  row=tail[position];need(set(row)=={'coredeviceBracketStart'},'expected actual phase start prefix');s=row['coredeviceBracketStart'];position+=1
  if session is None:session=s.get('session')
  br.check_start(r,s,phase,uid,session,last,deadline)
  need(deadline-br.GLOBAL<=s['queryStartMonotonic']<=deadline,'original native global case window')
  events=[]
  while position<len(tail) and set(tail[position])=={'coredeviceBracketQuery'}:
   events.append(tail[position]['coredeviceBracketQuery']);position+=1;need(len(events)<=3,'bounded actual phase command prefix')
  if position<len(tail) and set(tail[position])=={'pose'}:
   item=tail[position]['pose'];position+=1
   last,observed=br.complete_pose(r,core,item,s,events,paths,phase,uid,session,last,deadline)
   completed.append(item);observations[phase]=observed['displayObservation']
  else:
   observed=br.validate_queries(core,s,events,paths);pending=dict(phase=phase,queryAttempts=observed['queryAttempts'],status=observed['status'],displaySchema=observed['displaySchema'],completePose=False)
   need(position==len(tail),'no subsequent phase/result after incomplete bracket')
   break
 need(m.same(report['rows'],completed),'actual completed native rows/report identity')
 remainder=tail[position:];opened=None
 if 'openedObservation' in report:
  need(len(completed)==1 and pending is None and not remainder and type(report.get('blocker')) is str and report['blocker'].startswith(report['openedObservation']['waitError']+': '),'actual opened stage-only failure')
  need(report['openedObservation'].get('testSince')==since and report['openedObservation'].get('session')==session,'opened stage matches exact live case/session')
  opened=v7.stage_bound(stage,report['openedObservation'],completed[0])
 if not report['nativeHingeVerified']:
  need('blocker' in report and type(report['blocker']) is str and bool(report['blocker']),'actual incomplete native proof blocker')
  # If all native marker rows completed but summary/tree failed, retain
  # their exact attempted result commands; never pass without both actual
  # successful result files. Otherwise no later result query is admitted.
  if remainder:
   need(len(completed)==3 and len(remainder)<=2 and [x.get('label') for x in remainder]==['summary','exact-tests'][:len(remainder)],'unexpected partial result suffix')
   for x in remainder:
    kind='summary' if x['label']=='summary' else 'tests';need(set(x)=={'label','argv','code','stdout','stderr'} and type(x['code']) is int and x['argv']==['xcrun','xcresulttool','get','test-results',kind,'--path',bundle] and type(x['stdout']) is type(x['stderr']) is str and max(len(x['stdout'].encode()),len(x['stderr'].encode()))<=1<<20,'exact partial native result command')
  return result_partial(report,completed,observations,pending,opened)
 need('blocker' not in report and opened is None and pending is None and len(completed)==3,'exact complete native hinge/attribution condition')
 summary=m.summary_gate(remainder,r,v,uid,bundle)
 need(since<=r.num(summary['startTime'])<=r.num(completed[0]['request']['requestEpoch'])<=last<=r.num(summary['finishTime']),'exact actual XCTest summary brackets genuine observations')
 need(br.finite(report.get('testExitMonotonic')) and completed[-1]['ackPublishedMonotonic']<=report['testExitMonotonic']<=deadline,'actual native case completion within original300s')
 return dict(result_base(),classification='native-hinge-and-bracketed-display-observations-cleanup-confirmed',nativeHingeVerified=True,nativeHingeAndBracketedDisplayObservations=True,completedPoseRows=3,observationsByPhase=observations,strictCleanup=True,fullXCTestResultObserved=True,runtimeReady=True,metalReady=True,displayAttribution='bracketed-same-simulated-uuid-not-self-identifying')
def classify(root,run,commit,repo):
 repo=Path(repo).resolve();need(git(repo,'rev-parse','HEAD').decode().strip()==commit and re.fullmatch('[a-f0-9]{40}',commit) and re.fullmatch('[0-9]{1,20}',run),'exact actual receipt checkout')
 parent=git(repo,'show','-s','--format=%P',commit).decode().strip()
 need(re.fullmatch('[a-f0-9]{40}',parent) and git(repo,'show','-s','--format=%B',commit).decode().rstrip('\n')==MESSAGE and git(repo,'diff','--no-renames','--name-status',parent,commit).decode().strip()=='A\t'+WORKFLOW,'exact one-path actual diagnostic activation')
 for name in ('run.py','bracket.py','diagnostic.py'):
  p=repo/DIR/name;need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and p.read_bytes()==git(repo,'show',commit+':'+DIR+'/'+name),'exact activated source bytes')
 m,r,v,rec,v7,stage=load(repo)
 return replay(m.authenticated(root,run,commit),m,r,v,rec,v7,stage)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--authenticated-proof',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
 print(json.dumps(classify(a.authenticated_proof,a.run,a.commit,a.repo),sort_keys=True))
