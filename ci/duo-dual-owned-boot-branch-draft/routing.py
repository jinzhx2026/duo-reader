"""One owned device, exact branch admission, private deadline evidence."""
import hashlib,json,math,os,re,time,subprocess as sp
from pathlib import Path
SIM=['xcrun','simctl'];RT='com.apple.CoreSimulator.SimRuntime.iOS-27-3'
KIND='com.apple.CoreSimulator.SimDeviceType.iPhone-Duo'
NAME='DuoNativePoseBracketedDisplay'
ALLOCATION=48*60;CLEAN_RESERVE=300;SEAL_RESERVE=300;GRACE=3
UUID=re.compile('[A-F0-9]{8}(?:-[A-F0-9]{4}){3}-[A-F0-9]{12}')
def need(ok,msg):
 if not ok:raise ValueError(msg)
def num(x):return type(x) in (int,float) and math.isfinite(x) and x>0
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def exact_uid(x):need(type(x) is str and UUID.fullmatch(x),'exact owned fresh UUID');return x
class Budget:
 def __init__(self,start,clock=time.monotonic):
  self.clock=clock;now=clock();need(num(start) and num(now) and 0<=now-start<ALLOCATION,'exact allocation start monotonic')
  self.start=start;self.deadline=start+ALLOCATION;self.cutoff=self.deadline-CLEAN_RESERVE-SEAL_RESERVE
  self.events=[];self.emit=lambda _:None
 def bind(self,emit):self.emit=emit
 def admit(self,scope,argv,cap):
  now=self.clock();need(num(now) and now>=self.start and num(cap) and cap<=900 and type(scope) is str and type(argv) is list and all(type(a) is str for a in argv),'bounded original native command cap')
  allowed=now+cap+GRACE<=self.cutoff
  row=dict(scope=scope,argv=argv,cap=cap,atMonotonic=now,admitted=allowed);self.events.append(row);self.emit({'dualBudget':row})
  need(allowed,'dual 48m reserve admission denied')
 def wrap(self,run,scope):
  def wrapped(args,*,timeout,**kw):
   self.admit(scope,args,timeout);return run(args,timeout=timeout,**kw)
  return wrapped
 def audit(self,owner):
  finish=self.clock()
  return dict(allocationStartMonotonic=self.start,deadlineMonotonic=self.deadline,nativeCutoffMonotonic=self.cutoff,cleanupStartMonotonic=owner.start,cleanupEndMonotonic=owner.end,finishedMonotonic=finish,events=self.events,cleanupAndSealReservePreserved=num(finish) and finish<=self.deadline-SEAL_RESERVE and (owner.start is None or owner.start<=self.cutoff+GRACE+20) and (owner.end is None or owner.end<=self.deadline-SEAL_RESERVE))
def validate_budget(a):
 keys={'allocationStartMonotonic','deadlineMonotonic','nativeCutoffMonotonic','cleanupStartMonotonic','cleanupEndMonotonic','finishedMonotonic','events','cleanupAndSealReservePreserved'}
 need(type(a) is dict and set(a)==keys,'exact dual budget audit')
 s,d,c,f=(a[k] for k in ('allocationStartMonotonic','deadlineMonotonic','nativeCutoffMonotonic','finishedMonotonic'))
 need(all(num(x) for x in (s,d,c,f)) and d==s+ALLOCATION and c==d-CLEAN_RESERVE-SEAL_RESERVE and f>=s,'exact 48m/cleanup/seal budget')
 last=s
 for row in a['events']:
  need(type(row) is dict and set(row)=={'scope','argv','cap','atMonotonic','admitted'} and type(row['scope']) is str and type(row['argv']) is list and all(type(x) is str for x in row['argv']) and num(row['cap']) and row['cap']<=900 and num(row['atMonotonic']) and last<=row['atMonotonic']<=f and row['admitted'] is (row['atMonotonic']+row['cap']+GRACE<=c),'exact original command admission arithmetic');last=row['atMonotonic']
 cs,ce=a['cleanupStartMonotonic'],a['cleanupEndMonotonic']
 need((cs is None and ce is None) or num(cs) and num(ce) and s<=cs<=ce<=f and cs>=last,'actual one cleanup clock')
 good=f<=d-SEAL_RESERVE and (cs is None or cs<=c+GRACE+20) and (ce is None or ce<=d-SEAL_RESERVE)
 need(a['cleanupAndSealReservePreserved'] is good,'exact no late proof flag');return good
class Owner:
 def __init__(self,cleanup,clock=time.monotonic):
  self.cleanup=cleanup;self.clock=clock;self.called=False;self.uid=None;self.result=None;self.start=None;self.end=None
 def clean(self,uid):
  exact_uid(uid);need(not self.called,'one owned device cleanup only');self.called=True;self.uid=uid;self.start=self.clock()
  try:self.result=self.cleanup(uid);return self.result
  finally:self.end=self.clock()
def boot_decision(uid,args,timeout,result=None,timeout_exc=None):
 exact_uid(uid);need(args==SIM+['bootstatus',uid,'-b'] and timeout==180,'exact unchanged bootstatus request')
 if timeout_exc is not None:
  need(isinstance(timeout_exc,sp.TimeoutExpired) and timeout_exc.cmd==args and timeout_exc.timeout==timeout,'exact strict owned-child timeout')
  return dict(route='timeout-only',argv=args,timeoutSeconds=timeout,status='timeout-owned-child-exited',code=None,ownedChildExitConfirmed=True,uid=uid)
 need(result is not None and type(result.returncode) is int,'actual bootstatus return')
 return dict(route='hinge' if result.returncode==0 else 'no-route',argv=args,timeoutSeconds=timeout,status='returned',code=result.returncode,ownedChildExitConfirmed=True,uid=uid)
def normalize(prefix,caps,decision,core):
 """Normalize ONLY actual successful shared prefix records; no raw invented."""
 uid=exact_uid(decision['uid']);need(decision==boot_decision(uid,SIM+['bootstatus',uid,'-b'],180,timeout_exc=sp.TimeoutExpired(SIM+['bootstatus',uid,'-b'],180)),'actual timeout decision shape')
 need(type(prefix) is list and type(caps) is list and len(prefix)==len(caps),'every actual prefix cap retained')
 names=[r.get('label') for r in prefix]
 base=['xcode','sdk','coredevice-details-help','coredevice-displays-help','runtimes']
 tail=['types','before-create','create','boot']
 extra=['runtime-install','runtimes-post-install']
 need(names in (base+tail,base+extra+tail),'exact canonical shared startup prefix')
 fixed={'xcode':(['xcodebuild','-version'],20),'sdk':(['xcrun','--sdk','iphonesimulator','--show-sdk-version'],20),
 'coredevice-details-help':(core.DEV+['details','--help'],20),'coredevice-displays-help':(core.DEV+['displays','--help'],20),
 'runtimes':(SIM+['list','runtimes','-j'],45),'runtime-install':(['xcodebuild','-downloadPlatform','iOS','-buildVersion','27.3'],540),'runtimes-post-install':(SIM+['list','runtimes','-j'],45),
 'types':(SIM+['list','devicetypes','-j'],45),'before-create':(SIM+['list','devices','-j'],45),'create':(SIM+['create',NAME,KIND,RT],45),'boot':(SIM+['boot',uid],90)}
 out=[]
 for row,cap in zip(prefix,caps):
  label=row['label'];argv,t=fixed[label]
  need(type(row) is dict and set(row)=={'label','argv','code','stdout','stderr'} and row['argv']==argv and type(row['code']) is int and row['code']==0 and type(row['stdout']) is type(row['stderr']) is str and cap==dict(label=label,argv=argv,timeoutSeconds=t),'actual raw prefix and exact cap')
  if label=='create':need(row['stdout'].strip().upper()==uid,'same actual created UUID')
  if label=='coredevice-displays-help':core.help_ok(row['stdout'],'displays');continue
  newlabel={'types':'device-types','coredevice-details-help':'details-help'}.get(label,label)
  out.append(dict(label=newlabel,argv=argv,timeoutSeconds=t,status='returned',code=row['code'],stdout=row['stdout'],stderr=row['stderr'],jsonState='not-requested',json=None))
 out.append(dict(label='bootstatus',argv=decision['argv'],timeoutSeconds=180,status='timeout-owned-child-exited',code=None,stdout='',stderr='',jsonState='not-requested',json=None))
 for r in out:core.valid_row(r)
 return out
class Bridge:
 """V4 plan consumes raw canonical prefix as logical validation only; real
 continuation delegated to same previously created owner; one cleanup."""
 def __init__(self,core,prefix,live,owner,uid):
  self.core=core;self.prefix=prefix;self.live=live;self.owner=owner;self.uid=exact_uid(uid);self.i=0
 def __getattr__(self,k):
  need(self.i==len(self.prefix),'no native continuation before full shared prefix');return getattr(self.live,k)
 def command(self,label,argv,timeout):
  if self.i<len(self.prefix):
   row=self.prefix[self.i];self.core.valid_row(row);need((label,argv,timeout)==(row['label'],row['argv'],row['timeoutSeconds']),'exact raw prefix replay; no second boot/create')
   self.i+=1;return row
  need(not ('create' in argv[:3] or 'boot' in argv[:3] or 'bootstatus' in argv[:3]),'no second device or boot in timeout continuation')
  return self.live.command(label,argv,timeout)
 def cleanup(self,uid):
  need(uid==self.uid,'same canonical cleanup UUID');return self.owner.clean(uid)
