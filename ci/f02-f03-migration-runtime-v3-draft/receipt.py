"""Independent V3 validated official runtime admission; original replay mandatory."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import support as s,runtime_policy
SHA='8ef9f8257b54481c0517c507bb054df6a64548e56b3d25edbc9aa46533e6a4c4'
def derive(raw):
 s.need(s.sha(raw)==SHA,'exact V2 private receiver')
 t=raw.decode()
 # Old chronological and raw blob validation, lease and original state
 # replay preserved. Only the bounded runtime command prefix and proof grow.
 changes=(
 ("DIR='ci/f02-f03-migration-preflight-v2-draft'","DIR='ci/f02-f03-migration-runtime-v3-draft'"),
 ("return dict(blockedStage='outer-invocation',runtimeObservation='not-observed')","return dict(blockedStage='outer-invocation',runtimeObservation='not-observed',runtimeProvision=dict(initialObservation='not-observed',installAttempted=False,installSucceeded=False,postObservation='not-observed'))"),
 ("prior=None;fail=None;observed='not-observed'","prior=None;fail=None;observed='not-observed';provision=dict(initialObservation='not-observed',installAttempted=False,installSucceeded=False,postObservation='not-observed')"),
 ("expected=('xcode','developer','sdk','sdk-version','swift-version','runtimes')","expected=('xcode','developer','sdk','sdk-version','swift-version','runtimes')+(('runtime-install','runtimes-post-install') if len(commands)>6 else ())"),
 ("'runtimes':[*h.SIM,'list','runtimes','-j'],'lease-list'","'runtimes':[*h.SIM,'list','runtimes','-j'],'runtime-install':list(runtime_policy.INSTALL),'runtimes-post-install':list(runtime_policy.LIST),'lease-list'"),
 ("   if label=='runtimes':observed=runtime_observation(out,h) if x['rc']==0 else 'runtime-command-failed'\n",""),
 ("  if phase=='pre-create-toolchain-runtime' and status=='ok':\n   dev=outputs['developer'].decode().strip()\n   s.need(outputs['xcode'].decode().strip()==v.XCODE and v.developer_valid(dev) and outputs['sdk'].decode().strip()==dev+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk' and outputs['sdk-version'].decode().strip()=='27.3' and v.swift_valid(outputs['swift-version'].decode().strip()) and p.runtime(outputs['runtimes'],h),'exact actual pre-create runtime/toolchain')","  if phase=='pre-create-toolchain-runtime':\n   observed,provision=runtime_policy.evidence(row,outputs,h,v)\n   if status!='ok':s.need('lease-create' not in names,'blocked runtime before any create')"),
 ("runtimeObservation=observed)\ndef parse","runtimeObservation=observed,runtimeProvision=provision)\ndef parse"),
 ("evidence=validate_ledger(r,b.modules(repo),b,h);result=old.replay(repo,r)","s.need(r.get('runtimeAdmissionVersion')==runtime_policy.VERSION,'exact distinct V3 runtime admission evidence')\n evidence=validate_ledger(r,b.modules(repo),b,h);result=old.replay(repo,r)"),
 ("for m in (s,p,diagnostic,sys.modules[__name__]):","for m in (s,p,diagnostic,runtime_policy,sys.modules[__name__]):"),
 ("F02 F03 PRIVATE MIGRATION V2 RECEIPT REJECTED","F02 F03 PRIVATE MIGRATION V3 RECEIPT REJECTED"),
 )
 for a,b in changes:
  s.need(t.count(a)==1,'exact prior receiver transform anchor '+a[:70]);t=t.replace(a,b)
 return t
exec(compile(derive(s.prior_bytes('receipt.py',SHA)),__file__,'exec'),globals())
