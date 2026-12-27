"""Authenticated route-specific replay; never promotes one branch into another."""
import argparse,hashlib,json,re,subprocess as sp,types
from pathlib import Path
import run as dual
HINGE_RECEIVER='ci/duo-pose-coredevice-bracketed-draft/diagnostic.py'
HINGE_SHA='80f44dd0510b12406fb06bd85d278aa970b2759cff8443a891ef157ff27cbad9'
WORKFLOW='.github/workflows/duo-one-owned-boot-disjoint-hinge-or-timeout-v1-d09.yml'
MESSAGE='Observe one owned Duo boot with disjoint native hinge or timeout-only probe [duo-one-owned-boot-disjoint-hinge-or-timeout-v1]'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def strict(raw):
 def pairs(xs):
  o={}
  for k,v in xs:need(k not in o,'duplicate private JSON');o[k]=v
  return o
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite')))
def load(repo):
 repo=Path(repo).resolve();native,v4,routing=dual.load(repo)
 p=repo/HINGE_RECEIVER;raw=p.read_bytes();need(p.resolve()==p and p.stat().st_nlink==1 and hashlib.sha256(raw).hexdigest()==HINGE_SHA and raw==dual.git(repo,'show',dual.HINGE_FREEZE+':'+HINGE_RECEIVER),'exact unchanged real hinge receiver')
 h=dual.module(raw,p,'exact_hinge_route_receiver');hr=h.load(repo)
 ref=dual.git(repo,'rev-parse','HEAD').decode().strip();mods=v4.modules(repo,ref)
 return h,hr,v4,mods,routing
def split(raw):
 need(type(raw) is bytes and 0<len(raw)<=32<<20,'bounded private dual ledger')
 original=[];events=[];timeout=[];boot=[];final=None;timeline=[]
 for index,line in enumerate(raw.splitlines(keepends=True)):
  if final is not None:raise ValueError('data after dual report')
  try:x=strict(line)
  except Exception:
   need(not re.match(rb'^\s*\{\s*"(?:dualBudget|dualBootstatus|dualDiagnostic|timeoutProbe)"',line),'malformed reserved dual ledger')
   original.append(line);timeline.append(('original',None));continue
  if type(x) is dict and set(x)=={'dualBudget'}:events.append(x['dualBudget']);timeline.append(('budget',x['dualBudget']))
  elif type(x) is dict and set(x)=={'dualBootstatus'}:boot.append(x['dualBootstatus']);timeline.append(('boot',x['dualBootstatus']))
  elif type(x) is dict and set(x)=={'timeoutProbe'}:need(len(boot)==1,'timeout row before exact selection');timeout.append(x['timeoutProbe']);timeline.append(('timeout',x['timeoutProbe']))
  elif type(x) is dict and set(x)=={'dualDiagnostic'}:final=x['dualDiagnostic'];need(index==len(raw.splitlines())-1,'final dual report position')
  else:
   need(not (type(x) is dict and set(x)&{'dualBudget','dualBootstatus','dualDiagnostic','timeoutProbe'}),'ambiguous dual ledger')
   original.append(line);timeline.append(('original',x))
 need(type(final) is dict,'actual final dual audit')
 return b''.join(original),events,boot,timeout,final,timeline
def validate_timeout_admissions(timeline):
 pending=None
 for tag,row in timeline:
  if tag=='budget' and row.get('scope')=='timeout-strict':
   need(pending is None,'missing previous actual timeout command row');pending=row
  if tag!='timeout':continue
  if type(row) is dict and 'argv' in row and 'timeoutSeconds' in row:
   need(pending is not None and pending['argv']==row['argv'] and pending['cap']==row['timeoutSeconds'],'actual timeout command fixed-cap admission')
   if pending['admitted'] is False:need(row['status']=='command-error','budget denied native command cannot return')
   pending=None
  elif type(row) is dict and set(row)=={'processSample'}:
   r=row['processSample']
   if r['timeoutSeconds']>0:
    need(pending is not None and pending['argv']==r['argv'] and pending['cap']==r['timeoutSeconds'],'actual owned PID fixed-cap admission')
    if pending['admitted'] is False:need(r['status']=='command-error','budget denied PID query cannot return')
    pending=None
   else:need(pending is None,'no actual command on exhausted marker window')
 need(pending is None,'unmatched actual timeout admission')
def replay(contents,h,hr,v4,mods,routing):
 audit=strict(contents['checks.json']);orig,events,boots,tail,final,timeline=split(contents['run.log'])
 keys={'kind','route','decision','budget','sharedPrefixCaps','timeoutPrefixConsumed','hingeReport','timeoutReport','cleanupUID','cleanupAttempted','cleanupReport','cleanupConfirmed'}
 need(type(audit) is dict and set(audit)==keys and audit==final and audit['kind']==dual.KIND and audit['budget']['events']==events,'exact audit and raw budget ledger')
 budgetGood=routing.validate_budget(audit['budget'])
 route=audit['route'];need(route in ('hinge','timeout-only','no-route'),'exact exclusive route')
 need(type(audit['cleanupAttempted']) is bool and type(audit['cleanupConfirmed']) is bool,'actual single cleanup state')
 strict_cleanup=audit['cleanupReport']==hr[0].STRICT
 need(audit['cleanupConfirmed'] is strict_cleanup,'actual strict cleanup, no late promotion')
 if audit['cleanupAttempted']:
  routing.exact_uid(audit['cleanupUID']);need(audit['budget']['cleanupStartMonotonic'] is not None,'actual one cleanup attempt')
 else:need(audit['cleanupUID'] is None and audit['cleanupReport'] is None and not audit['cleanupConfirmed'] and audit['budget']['cleanupStartMonotonic'] is None,'no fabricated cleanup')
 result=dict(route=route,strictCleanup=strict_cleanup,budgetPreserved=budgetGood,nativeHingeVerified=False,nativeHingeAndBracketedDisplayObservations=False,timeoutProbeForegroundObserved=False,mappingObserved=False,productEvidence=False,capabilityPass=False,physicalDeviceEvidence=False,recordingAttempted=False,hingeResult=None,timeoutResult=None)
 decision=audit['decision']
 boot_admissions=[z for z in events if z.get('scope')=='single-bootstatus']
 need(len(boot_admissions)<=1,'one actual bootstatus admission')
 if decision is not None:
  need(len(boot_admissions)==1 and boot_admissions[0]['argv']==decision.get('argv') and boot_admissions[0]['cap']==180 and boot_admissions[0]['admitted'] is True,'exact admitted actual bootstatus180')
 if route in ('hinge','no-route'):
  need(not boots and not tail and audit['timeoutReport'] is None and audit['timeoutPrefixConsumed']==0,'exclusive hinge/no-route ledger')
  r=audit['hingeReport'];need(type(r) is dict and r.get('kind')==h.KIND,'exact retained original hinge report')
  if r.get('deviceCreated') is True:need(audit['cleanupAttempted'] and audit['cleanupUID']==r.get('udid') and r.get('cleanupReport')==audit['cleanupReport'],'same exact hinge owned cleanup')
  records=hr[0].rows_from_log(orig)
  actual=[x for x in records if x.get('label')=='bootstatus']
  prefix=[]
  for x in records:
   if x.get('label')=='bootstatus' or 'label' not in x:break
   prefix.append(x)
  caps=audit['sharedPrefixCaps']
  need(type(caps) is list and len(caps)==len(prefix) and all(type(z) is dict and set(z)=={'label','argv','timeoutSeconds'} and z['label']==q['label'] and z['argv']==q['argv'] and routing.num(z['timeoutSeconds']) for q,z in zip(prefix,caps)),'exact actual shared prefix caps')
  need(not any(z.get('scope','').startswith('timeout-') for z in events),'no timeout route action in hinge/no-route')
  inv=[x['exactInvocation'] for x in records if 'exactInvocation' in x];reserved=[z for z in events if z.get('scope')=='full-original-xctest-plus-result-and-child-exit-reserve']
  if inv:need(len(inv)==len(reserved)==1 and reserved[0]['argv']==inv[0] and reserved[0]['cap']==410 and reserved[0]['admitted'] is True,'full original native case reserve admitted')
  else:need(not any(z['admitted'] is True for z in reserved),'no admitted case without actual invocation')

  if decision is not None:
   uid=routing.exact_uid(decision['uid']);need(len(actual)==1 and actual[0]['argv']==routing.SIM+['bootstatus',uid,'-b'] and type(actual[0]['code']) is int,'exact actual bootstatus row')
   p=sp.CompletedProcess(actual[0]['argv'],actual[0]['code'])
   need(decision==routing.boot_decision(uid,p.args,180,result=p) and decision['route']==route and r['udid']==uid,'no route rewrite')
  else:need(route=='no-route' and not actual,'no returned bootstatus cannot enter either diagnostic')
  if route=='no-route':need(not any(set(x)&{'pose','exactInvocation','coredeviceBracketStart','coredeviceBracketQuery'} for x in records) and r['nativeHingeVerified'] is False,'no actions without actual selected branch')
  original=dict(contents);original['checks.json']=routing.canon(r);original['run.log']=orig
  x=h.replay(original,*hr);result['hingeResult']=x
  good=route=='hinge' and budgetGood and strict_cleanup and x['nativeHingeVerified'] is True
  if good:need(routing.num(r.get('caseDeadlineMonotonic')) and r['caseDeadlineMonotonic']<=audit['budget']['nativeCutoffMonotonic'],'original native case fits reserved deadline')
  result.update(nativeHingeVerified=good,nativeHingeAndBracketedDisplayObservations=good)
  return result
 need(audit['hingeReport'] is None and len(boots)==1 and boots[0]==decision and audit['cleanupAttempted'],'exclusive timeout-only owner/ledger')
 uid=routing.exact_uid(decision['uid']);need(audit['cleanupUID']==uid,'same exact timeout cleanup owner')
 validate_timeout_admissions(timeline)
 seen=False
 for tag,row in timeline:
  if tag=='boot':seen=True
  elif seen and tag=='budget':need(row['scope'].startswith('timeout-'),'no true hinge action after timeout branch decision')
 # Original prefix is actual raw hinge startup only, never reconstructed.
 prefix=[strict(line) for line in orig.splitlines()];need(all(type(q) is dict and 'label' in q for q in prefix),'only actual shared prefix commands')
 try:normalized=routing.normalize(prefix,audit['sharedPrefixCaps'],decision,v4)
 except Exception:
  need(audit['timeoutReport'] is None and not tail and audit['timeoutPrefixConsumed']==0,'raw prefix rejection cannot enter timeout probe')
  result['timeoutResult']=dict(classification='shared-prefix-admission-rejected');return result
 v4.NAME=routing.NAME;consumed=audit['timeoutPrefixConsumed'];r=audit['timeoutReport']
 need(type(consumed) is int and 0<=consumed<=len(normalized),'actual prefix consumption')
 if r is None:
  need(consumed==0 and not tail,'no timeout plan without report')
  result['timeoutResult']=dict(classification='timeout-continuation-not-established');return result
 if r.get('deviceCreated') is True:need(r.get('udid')==uid,'same actual V4 returned simulator UUID')
 if 'cleanupReport' in r:need(r['cleanupReport']==audit['cleanupReport'] and r.get('cleanupConfirmed') is strict_cleanup,'same one cleanup report')
 if consumed<len(normalized):
  need(not tail,'no actual continuation after rejected shared prefix')
  driver=v4.Replay(normalized,r);expected=v4.plan(mods,driver,True)
  need(driver.i==consumed and v4.canon(expected)==v4.canon(r) and not r.get('appForegroundMarkerObserved'),'exact rejected prefix logical replay')
  result['timeoutResult']=dict(classification='shared-prefix-logical-validation-blocked');return result
 x=v4.replay(mods,r,normalized+tail,contents.get('toolchain.txt'));result['timeoutResult']=x
 result['timeoutProbeForegroundObserved']=budgetGood and strict_cleanup and x.get('postTimeoutProbeAppForegroundObserved') is True
 if result['timeoutProbeForegroundObserved']:
  windows=[q['processWindow'] for q in tail if type(q) is dict and set(q)=={'processWindow'}]
  need(len(windows)==1 and routing.num(windows[0].get('deadlineMonotonic')) and windows[0]['deadlineMonotonic']<=audit['budget']['nativeCutoffMonotonic'],'original marker window fits reserved deadline')
 need(result['nativeHingeVerified'] is False and result['nativeHingeAndBracketedDisplayObservations'] is False,'timeout route never hinge')
 return result
def classify(root,run,commit,repo):
 repo=Path(repo).resolve();need(dual.git(repo,'rev-parse','HEAD').decode().strip()==commit and re.fullmatch('[a-f0-9]{40}',commit) and re.fullmatch('[0-9]{1,20}',run),'exact actual receipt identity')
 parent=dual.git(repo,'show','-s','--format=%P',commit).decode().strip()
 need(re.fullmatch('[a-f0-9]{40}',parent) and dual.git(repo,'show','-s','--format=%B',commit).decode().rstrip('\n')==MESSAGE and dual.git(repo,'diff','--no-renames','--name-status',parent,commit).decode().strip()=='A\t'+WORKFLOW,'exact distinct actual workflow activation')
 h,hr,v4,mods,routing=load(repo);return replay(hr[0].authenticated(root,run,commit),h,hr,v4,mods,routing)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--authenticated-proof',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);p.add_argument('--repo',type=Path,required=True);a=p.parse_args()
 print(json.dumps(classify(a.authenticated_proof,a.run,a.commit,a.repo),sort_keys=True))
