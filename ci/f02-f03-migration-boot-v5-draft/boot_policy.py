"""Exactly one shared confirmed owned inventory timeout retry; no native acceptance here."""
import subprocess as sp,time,types
from pathlib import Path
import support as s
AFTER='ci/duo-pose-afterboot-retry-draft/run.py';AFTER_SHA='9adc991d3d3691675c7815f69a936ec899c5d732b556507b3ebb4730c42e311b'
AFTER_FREEZE='9fa185f46f262776da22faec6cbe62d9a0375069';AFTER_TREE='c43b62f38400ceef5674100239debd16bee65011'
CLEAN='ci/exact-uuid-cleanup-v2-draft/cleanup.py';CLEAN_SHA='1d5584fab03a652357846b68fff469b62c42a4724e19c3591b6f5c2b5357050f'
CLEAN_FREEZE='4f61b74c1a2007704b92fcc0c60e0e29fc97619a';CLEAN_TREE='2a32ec7392d53eedaabf1041d0f5aa0e8e380ff5'
LIST=['xcrun','simctl','list','devices','-j']
def strict(repo):
 for ref,tree in ((AFTER_FREEZE,AFTER_TREE),(CLEAN_FREEZE,CLEAN_TREE)):
  s.need(s.git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact strict inventory source')
  s.git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 raw=s.exact(repo,AFTER,AFTER_SHA,AFTER_FREEZE);m=types.ModuleType('migration_v5_strict_inventory');m.__file__=str(repo/AFTER);exec(compile(raw,m.__file__,'exec'),m.__dict__)
 s.need((m.LIST,m.FIRST,m.RETRY)==(LIST,45,120),'exact previously approved inventory bounds')
 return m.strict_bounded(s.exact(repo,CLEAN,CLEAN_SHA,CLEAN_FREEZE))
def stages(h,uid):
 return (('pre-boot-inventory',LIST,45),('boot',[*h.SIM,'boot',uid],90),('bootstatus',[*h.SIM,'bootstatus',uid,'-b'],240),('post-boot-inventory',LIST,45),('model',[*h.SIM,'getenv',uid,'SIMULATOR_MODEL_IDENTIFIER'],45),('runtime-version',[*h.SIM,'getenv',uid,'SIMULATOR_RUNTIME_VERSION'],45),('fresh-apps',[*h.SIM,'listapps',uid],45))
def boot(repo,lease,h,rows):
 uid=h.uid(lease.udid);s.need(rows==[],'fresh boot evidence');read=strict(repo);used=False
 def call(label,args,seconds,inventory=False):
  s.need(len(rows)<8,'bounded one shared boot retry');row=dict(label=label,argv=list(args),timeout=seconds,start=time.monotonic());rows.append(row)
  try:
   p=(read if inventory else lease.v.bounded_run)(args,timeout=seconds,check=False,capture_output=True,text=True)
   s.need(type(p.returncode) is int and type(p.stdout) is type(p.stderr) is bytes and max(len(p.stdout),len(p.stderr))<=1<<20,'bounded actual boot streams')
   row.update(rc=p.returncode,stdout=h.blob(p.stdout),stderr=h.blob(p.stderr),end=time.monotonic());s.need(p.returncode==0,'actual boot command failed')
   return lease.v.decode(p.stdout)
  except Exception as exc:
   if 'end' not in row:
    row.update(error=dict(type=type(exc).__name__,detail=str(exc)[:500]),end=time.monotonic())
    if inventory and isinstance(exc,sp.TimeoutExpired) and exc.cmd==LIST and exc.timeout==seconds:row['ownedChildExitConfirmed']=True
   raise
 def inventory(label,state):
  nonlocal used
  try:raw=call(label,LIST,45,True).encode()
  except sp.TimeoutExpired:
   if used or rows[-1].get('ownedChildExitConfirmed') is not True:raise
   used=True;raw=call(label,LIST,120,True).encode()
  rt,r=h.inventory(raw,lease.v)[uid.lower()]
  s.need(rt==h.RT and r.get('name')==lease.name and r.get('deviceTypeIdentifier')==h.TYPE and r.get('isAvailable') is True and r.get('state')==state,'exact owned simulator identity')
  return raw
 inventory('pre-boot-inventory','Shutdown')
 call('boot',[*h.SIM,'boot',uid],90)
 call('bootstatus',[*h.SIM,'bootstatus',uid,'-b'],240)
 lease.booted=inventory('post-boot-inventory','Booted')
 s.need(call('model',[*h.SIM,'getenv',uid,'SIMULATOR_MODEL_IDENTIFIER'],45).strip()=='iPhone18,3','owned model')
 s.need(call('runtime-version',[*h.SIM,'getenv',uid,'SIMULATOR_RUNTIME_VERSION'],45).strip()=='27.3','owned runtime')
 return call('fresh-apps',[*h.SIM,'listapps',uid],45)
def evidence(report,h,mods,b):
 phase=next((r for r in report.get('setupLedger',[]) if r['phase']=='boot'),None);rows=report.get('bootEvidence',[])
 s.need(type(rows) is list and len(rows)<=8 and (phase is not None or not rows),'bounded boot evidence scope')
 result=dict(retryAttempted=False,inventoryTimeouts=[],lastStage=None,bootstatusSucceeded=False,bootedInventoryVerified=False)
 if phase is None:return result
 lease=next(x for x in report['setupLedger'] if x['phase']=='lease-create');create=lease['commands'][1]
 uid=h.uid(h.unblob(create['stdout']).decode().strip());name=create['argv'][3]
 expected=stages(h,uid);idx=0;previous=phase['start'];retry=False;outputs={};terminal=False
 for i,row in enumerate(rows):
  s.need(not terminal and idx<len(expected),'no commands after failure or all boot stages')
  label,args,seconds=expected[idx];is_inv=label in ('pre-boot-inventory','post-boot-inventory')
  timeout=120 if retry else seconds
  base={'label','argv','timeout','start','end'}
  s.need(type(row) is dict and (set(row)==base|{'rc','stdout','stderr'} or set(row)==base|{'error'} or set(row)==base|{'error','ownedChildExitConfirmed'}) and (row['label'],row['argv'],row['timeout'])==(label,args,timeout),'exact boot command order/argv/budget')
  a,z=h.num(row['start']),h.num(row['end']);s.need(previous<=a<=z<=phase['end'],'actual monotonic boot chronology');previous=z
  result['lastStage']=label
  if 'error' in row:
   err=row['error'];s.need(type(err) is dict and set(err)=={'type','detail'} and type(err['type']) is type(err['detail']) is str and len(err['detail'])<=500,'bounded boot command error')
   if 'ownedChildExitConfirmed' in row:
    s.need(is_inv and row['ownedChildExitConfirmed'] is True and err==dict(type='TimeoutExpired',detail=str(sp.TimeoutExpired(LIST,timeout))),'exact verified inventory timeout')
    result['inventoryTimeouts'].append(dict(stage=label,seconds=timeout))
    if not result['retryAttempted'] and not retry:
     if i+1<len(rows):result['retryAttempted']=True;retry=True;continue
    terminal=True
   else:terminal=True
  else:
   raw=h.unblob(row['stdout'],1<<20);h.unblob(row['stderr'],1<<20);s.need(type(row['rc']) is int,'actual boot command rc')
   if row['rc']!=0:terminal=True
   elif is_inv:
    try:
     rt,x=h.inventory(raw,mods[7])[uid.lower()];s.need(rt==h.RT and x.get('name')==name and x.get('deviceTypeIdentifier')==h.TYPE and x.get('isAvailable') is True and x.get('state')==('Shutdown' if idx==0 else 'Booted'),'exact owned boot inventory')
    except Exception:terminal=True
    else:
     if idx==3:result['bootedInventoryVerified']=True
   elif label=='model' and raw.decode().strip()!='iPhone18,3':terminal=True
   elif label=='runtime-version' and raw.decode().strip()!='27.3':terminal=True
   elif label=='fresh-apps' and any(n.encode() in raw for n in (b.BUNDLE,b.RUNNER,*b.DONORS)):terminal=True
   elif label=='bootstatus':result['bootstatusSucceeded']=True
   outputs[label]=raw;idx+=1;retry=False
  if terminal:s.need(i+1==len(rows) and phase['status']=='error','actual failed boot stage must terminate')
 if phase['status']=='ok':
  s.need(idx==len(expected) and not terminal and result['bootstatusSucceeded'] and result['bootedInventoryVerified'],'all exact original boot gates')
  p=report['preflight'];s.need(outputs['post-boot-inventory']==h.unblob(p['booted']) and outputs['fresh-apps']==h.unblob(p['appsBefore']) and report['device']==uid and report['name']==name,'exact original boot evidence bytes')
 return result
def replay_with_full(report,mods,old,h,b,repo,metal_evidence):
 log=report.get('buildLog',[]);full=report.get('buildRuntimeFull')
 rows=[x for x in log if x['label']=='runtimes'];s.need(len(rows)<=1 and ((full is None)==(not rows)),'one full actual current build runtime')
 prior=old.stream
 if rows:
  rec=rows[0]['stdout'];stored=prior(rec);raw=h.unblob(full,1<<20)
  s.need(len(raw)==rec['bytes'] and h.sha(raw)==rec['sha256'] and raw[-(16<<10):]==h.unblob(rec['tail'],16<<10) and (stored is None or stored==raw),'exact complete current runtime matches original bounded descriptor')
  def complete(row):
   result=prior(row)
   return raw if row is rec else result
  old.stream=complete
 try:
  result=old.replay(repo,report);metal=metal_evidence(report,mods,old,h);compiled=False
  phase=next((x for x in report.get('setupLedger',[]) if x['phase']=='build'),None)
  if phase is not None and phase['status']=='ok':
   lease=next(x for x in report['setupLedger'] if x['phase']=='lease-create');uid=h.uid(h.unblob(lease['commands'][1]['stdout']).decode().strip())
   if report.get('device') is not None:s.need(report['device']==uid,'same original device identity')
   if report['diagnosticCompleted'] is not True:old.build_replay(repo,{**report,'device':uid},mods)
   compiled=True
  return result,metal,compiled
 finally:old.stream=prior
