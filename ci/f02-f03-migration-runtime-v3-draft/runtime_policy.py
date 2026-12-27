"""Exact actual-tested ordinary-phone runtime admission; only proved absence."""
import types
from pathlib import Path
import support as s
VERSION='F02-F03-RUNTIME-ABSENT-V3'
CAP='ci/coredevice-phone-capability-runtime-v2-draft/diagnostic.py';CAP_SHA='cdceb727244f297813599ca8f45657ffbf48dac209e47f80780083c6164d506f';CAP_FREEZE='8d295cb83805a06a1823a984781165502069bf05'
RT='ci/duo-pose-runtime-install-draft/run.py';RT_SHA='d6c57e1c3c9b792a2acb72378beb6a7423b6e85e3e2710da97023e68ee021649';RT_FREEZE='a6351de1e69a93fae2b8ef6fded8af04e3927257'
def policies(repo):
 repo=Path(repo).resolve()
 for ref,tree in ((CAP_FREEZE,'ac21356596221ea38a2c86f3a2010defd3084e1f'),(RT_FREEZE,'a7709e73cd6e0f9d279a5c4c1462f043480f76f3')):
  s.need(s.git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact official runtime prerequisite source');s.git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 rtm=types.ModuleType('f23m_exact_runtime');rtm.__file__=str(repo/RT);exec(compile(s.exact(repo,RT,RT_SHA,RT_FREEZE),rtm.__file__,'exec'),rtm.__dict__)
 raw=s.exact(repo,CAP,CAP_SHA,CAP_FREEZE).decode();a=raw.index('def checked_runtime(');b=raw.index('def runtime_admit(',a)
 pure=types.ModuleType('f23m_exact_phone_runtime_gate');pure.__dict__.update(_need=s.need,RT=rtm.RT,MODEL_TYPE='com.apple.CoreSimulator.SimDeviceType.iPhone-17')
 exec(compile(raw[a:b],CAP,'exec'),pure.__dict__)
 s.need(rtm.LIST==['xcrun','simctl','list','runtimes','-j'] and rtm.INSTALL==['xcodebuild','-downloadPlatform','iOS','-buildVersion','27.3'] and rtm.TIMEOUT==540,'exact approved official runtime command')
 return rtm,pure
rtm,pure=policies(s.ROOT)
LIST=rtm.LIST;INSTALL=rtm.INSTALL
def state(raw,h):
 s.need(h.RT==rtm.RT and h.TYPE==pure.MODEL_TYPE,'same original owned model/runtime')
 return pure.checked_runtime(rtm,h.obj(raw))
def observation(raw,h):
 try:status,row=state(raw,h)
 except Exception:return 'runtime-inventory-invalid-or-conflicting'
 if status=='missing':return 'exact-runtime-absent'
 if status=='unavailable':return 'exact-runtime-unavailable'
 try:s.need(status=='ready' and pure.model_supported(row),'exact supported ordinary phone')
 except Exception:return 'exact-runtime-model-unsupported'
 return 'exact-runtime-available'
def admit(ledger,mods,h):
 collector=mods[7]
 def query(label,seconds):return ledger.command(collector,h,label,list(LIST),seconds).encode()
 raw=query('runtimes',60);status,row=state(raw,h)
 if status=='missing':
  ledger.command(collector,h,'runtime-install',list(INSTALL),540)
  raw=query('runtimes-post-install',45);status,row=state(raw,h)
 else:s.need(status=='ready','exact runtime unavailable; no install')
 s.need(status=='ready' and row is not None and pure.model_supported(row),'exact available iOS27.3/24C64 with ordinary phone support')
def evidence(row,outputs,h,v):
 commands=row['commands'];labels=[x['label'] for x in commands]
 result=dict(initialObservation='not-observed',installAttempted=False,installSucceeded=False,postObservation='not-observed')
 if len(commands)<6:
  s.need(row['status']=='error','no runtime evidence cannot complete')
  return 'not-observed',result
 # A recorded runtime command must follow five real successful matching
 # toolchain reads, even if the subsequent installation fails.
 dev=outputs['developer'].decode().strip()
 s.need(outputs['xcode'].decode().strip()==v.XCODE and v.developer_valid(dev) and outputs['sdk'].decode().strip()==dev+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk' and outputs['sdk-version'].decode().strip()=='27.3' and v.swift_valid(outputs['swift-version'].decode().strip()),'exact actual pre-create toolchain before runtime admission')
 first=observation(outputs['runtimes'],h) if 'runtimes' in outputs else 'runtime-command-failed'
 result['initialObservation']=first;observed=first
 if len(commands)>6:
  s.need(first=='exact-runtime-absent' and labels[6]=='runtime-install','only confirmed absent admits one official runtime provision')
  result['installAttempted']=True;result['installSucceeded']='runtime-install' in outputs
  if len(commands)==8:
   s.need(result['installSucceeded'] and labels[7]=='runtimes-post-install','postinventory only after successful official runtime install')
   observed=observation(outputs['runtimes-post-install'],h) if 'runtimes-post-install' in outputs else 'runtime-command-failed'
   result['postObservation']=observed
  else:observed='runtime-install-completed-without-postinventory' if result['installSucceeded'] else 'runtime-install-failed'
 if row['status']=='ok':
  s.need(observed=='exact-runtime-available' and (first!='exact-runtime-absent' or result['installSucceeded'] and len(commands)==8),'exact ready runtime before create')
 return observed,result
