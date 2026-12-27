"""Independent V4 runtime and Metal admission; original replay mandatory."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import support as s,runtime_policy,boot_policy
SHA='8ef9f8257b54481c0517c507bb054df6a64548e56b3d25edbc9aa46533e6a4c4'
def metal_evidence(report,mods,old,h):
 log=report.get('buildLog',[]);s.need(type(log) is list and len(log)<80,'bounded build Metal evidence')
 labels=[r['label'] for r in log];prefix=['xcode','developer','sdk','sdk-version','swift-version','runtimes']
 result=dict(initialObservation='not-observed',installAttempted=False,installSucceeded=False,postObservation='not-observed',compileSucceeded=False,linkSucceeded=False)
 phase=next((r for r in report.get('setupLedger',[]) if r['phase']=='build'),None)
 s.need(phase is not None or not log,'no build commands before build phase')
 if not log:
  s.need(phase is None or phase['status']=='error','complete build requires actual commands');return result
 s.need(labels[:min(6,len(labels))]==prefix[:len(labels)],'exact initial build prefix')
 if len(log)<=6:
  s.need(phase['status']=='error','complete build requires Metal evidence');return result
 metal=mods[4]
 def check(row,argv):
  s.need(set(row)=={'label','argv','cwd','rc','stdout','stderr'} and row['argv']==argv and row['cwd'] is None and type(row['rc']) is int,'exact Metal command evidence')
  return old.stream(row['stdout']),old.stream(row['stderr'])
 def observe(row):
  a,b=check(row,metal.PROBE);s.need(a is not None and b is not None,'full actual Metal probe streams');return metal.metal_status(row['rc'],a.decode('utf8','strict'),b.decode('utf8','strict'))
 s.need(labels[6]=='metal-probe' and all(row['rc']==0 for row in log[:6]),'Metal probe after successful toolchain')
 v=mods[3]
 fixed=[['xcodebuild','-version'],None,['xcrun','--sdk','iphonesimulator','--show-sdk-path'],['xcrun','--sdk','iphonesimulator','--show-sdk-version'],['xcrun','--sdk','iphonesimulator','swiftc','--version'],list(runtime_policy.LIST)]
 devargs=log[1]['argv'];s.need(len(devargs)==6 and Path(devargs[0]).is_absolute() and devargs[1:]==['-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER],'exact actual selected developer command')
 fixed[1]=devargs
 raw=[]
 for row,argv in zip(log[:6],fixed):
  a,_=check(row,argv);s.need(a is not None,'full actual toolchain output');raw.append(a)
 dev=raw[1].decode().strip()
 s.need(raw[0].decode().strip()==v.XCODE and v.developer_valid(dev) and raw[2].decode().strip()==dev+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk' and raw[3].decode().strip()=='27.3' and v.swift_valid(raw[4].decode().strip()),'exact build toolchain before Metal')
 hits=[x for x in h.obj(raw[5])['runtimes'] if x.get('identifier')==h.RT];s.need(len(hits)==1 and hits[0].get('isAvailable') is True and hits[0].get('version')=='27.3' and hits[0].get('buildversion')=='24C64','exact actual build runtime before Metal')
 first=log[6];state=observe(first);result['initialObservation']=state;at=7
 if state=='missing':
  if len(log)>at:
   row=log[at];s.need(row['label']=='metal-install','exact one official component install');check(row,metal.INSTALL);result['installAttempted']=True;result['installSucceeded']=row['rc']==0;at+=1
  if len(log)>at:
   s.need(result['installSucceeded'] and log[at]['label']=='metal-post-install','reprobe only after successful install')
   result['postObservation']=observe(log[at]);at+=1
  ready=result['postObservation']=='ready'
 else:ready=state=='ready'
 if not ready:
  s.need(len(log)==at and phase['status']=='error','unknown/missing Metal blocks before compile');return result
 if len(log)>at:
  row=log[at];args=row['argv'];s.need(row['label']=='metal-compile' and len(args)==10,'exact actual Metal compile');out=Path(args[-1]).parent
  s.need(out.is_absolute() and '..' not in out.parts,'absolute probe root')
  want=['xcrun','--sdk','iphonesimulator','metal','-c','-target','air64-apple-ios27.3-simulator',str(out/'probe.metal'),'-o',str(out/'probe.air')]
  check(row,want);result['compileSucceeded']=row['rc']==0;at+=1
  if len(log)>at:
   s.need(result['compileSucceeded'] and log[at]['label']=='metal-link','link only after actual compile')
   row=log[at];check(row,['xcrun','--sdk','iphonesimulator','metallib',str(out/'probe.air'),'-o',str(out/'probe.metallib')]);result['linkSucceeded']=row['rc']==0;at+=1
 s.need(result['linkSucceeded'] or len(log)==at and phase['status']=='error','successful Metal link before later builds')
 s.need(not any(label.startswith('metal-') for label in labels[at:]),'no duplicate Metal command')
 return result
def derive(raw):
 s.need(s.sha(raw)==SHA,'exact V2 private receiver')
 t=raw.decode()
 # Old chronological and raw blob validation, lease and original state
 # replay preserved. Only the bounded runtime command prefix and proof grow.
 changes=(
 ("DIR='ci/f02-f03-migration-preflight-v2-draft'","DIR='ci/f02-f03-migration-boot-v5-draft'"),
 ("return dict(blockedStage='outer-invocation',runtimeObservation='not-observed')","return dict(blockedStage='outer-invocation',runtimeObservation='not-observed',runtimeProvision=dict(initialObservation='not-observed',installAttempted=False,installSucceeded=False,postObservation='not-observed'))"),
 ("prior=None;fail=None;observed='not-observed'","prior=None;fail=None;observed='not-observed';provision=dict(initialObservation='not-observed',installAttempted=False,installSucceeded=False,postObservation='not-observed')"),
 ("expected=('xcode','developer','sdk','sdk-version','swift-version','runtimes')","expected=('xcode','developer','sdk','sdk-version','swift-version','runtimes')+(('runtime-install','runtimes-post-install') if len(commands)>6 else ())"),
 ("'runtimes':[*h.SIM,'list','runtimes','-j'],'lease-list'","'runtimes':[*h.SIM,'list','runtimes','-j'],'runtime-install':list(runtime_policy.INSTALL),'runtimes-post-install':list(runtime_policy.LIST),'lease-list'"),
 ("   if label=='runtimes':observed=runtime_observation(out,h) if x['rc']==0 else 'runtime-command-failed'\n",""),
 ("  if phase=='pre-create-toolchain-runtime' and status=='ok':\n   dev=outputs['developer'].decode().strip()\n   s.need(outputs['xcode'].decode().strip()==v.XCODE and v.developer_valid(dev) and outputs['sdk'].decode().strip()==dev+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk' and outputs['sdk-version'].decode().strip()=='27.3' and v.swift_valid(outputs['swift-version'].decode().strip()) and p.runtime(outputs['runtimes'],h),'exact actual pre-create runtime/toolchain')","  if phase=='pre-create-toolchain-runtime':\n   observed,provision=runtime_policy.evidence(row,outputs,h,v)\n   if status!='ok':s.need('lease-create' not in names,'blocked runtime before any create')"),
 ("runtimeObservation=observed)\ndef parse","runtimeObservation=observed,runtimeProvision=provision)\ndef parse"),
 ("evidence=validate_ledger(r,b.modules(repo),b,h);result=old.replay(repo,r)","s.need(r.get('runtimeAdmissionVersion')==runtime_policy.VERSION,'exact distinct V3 runtime admission evidence')\n s.need(r.get('metalAdmissionVersion')==s.METAL_VERSION,'exact V4 Metal admission marker')\n s.need(r.get('bootInventoryVersion')==s.BOOT_VERSION,'exact V5 boot admission marker')\n mods=b.modules(repo);evidence=validate_ledger(r,mods,b,h);boot=boot_policy.evidence(r,h,mods,b);result,metal,compiled=boot_policy.replay_with_full(r,mods,old,h,b,repo,metal_evidence)"),
 ("return {**result,'preCreateEvidence':evidence}","return {**result,'preCreateEvidence':evidence,'metalProvision':metal,'bootInventoryEvidence':boot,'actualExactBuildReplay':compiled}"),
 ("for m in (s,p,diagnostic,sys.modules[__name__]):","for m in (s,p,diagnostic,runtime_policy,boot_policy,sys.modules[__name__]):"),
 ("F02 F03 PRIVATE MIGRATION V2 RECEIPT REJECTED","F02 F03 PRIVATE MIGRATION V5 RECEIPT REJECTED"),
 )
 for a,b in changes:
  s.need(t.count(a)==1,'exact prior receiver transform anchor '+a[:70]);t=t.replace(a,b)
 return t
exec(compile(derive(s.prior_bytes('receipt.py',SHA)),__file__,'exec'),globals())
