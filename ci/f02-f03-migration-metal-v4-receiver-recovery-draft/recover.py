"""Read-only exact run 52111244722 partial receipt replay; never native acceptance."""
import argparse,hashlib,json,subprocess as sp,sys
from pathlib import Path
ACT='5bf0db658df31f95ec12d2cdbbc9663e24142dd3';TREE='6b6cb9f193931e2e2d4d9c2f32d2fbe0112581b8'
PARENT='99f901b528d771422235c61f47d8d7acb1877810';RUN='52111244722'
WORKFLOW='.github/workflows/duo-f02-f03-real-files-migration-state-v4.yml'
WF_SHA='00c8014ccb8f43c8372b3ea455acec37f86897c7cb9c7c45f7ea0f38dcf7c68a'
DIR='ci/f02-f03-migration-metal-v4-draft'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120)
def provenance(repo):
 need(git(repo,'rev-parse',ACT+'^{tree}').decode().strip()==TREE and git(repo,'show','-s','--format=%P',ACT).decode().strip()==PARENT,'exact actual activation')
 git(repo,'merge-base','--is-ancestor',ACT,'HEAD')
 need(git(repo,'diff','--name-status',PARENT,ACT,'--').decode().strip()=='A\t'+WORKFLOW and sha(git(repo,'show',ACT+':'+WORKFLOW))==WF_SHA,'exact actual workflow')
 need(git(repo,'ls-tree','-r',ACT,'--',DIR)==git(repo,'ls-tree','-r','HEAD','--',DIR),'unchanged actual V4 source')
 for path in git(repo,'ls-tree','-r','--name-only',ACT,'--',DIR).decode().splitlines():
  p=repo/path;need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and p.read_bytes()==git(repo,'show',ACT+':'+path),'exact original tracked source')
def full_runtime(report,h,stream):
 # Never inflate a truncated tail using a similar runtime. Exact length,
 # full digest, and retained tail must match independently validated bytes.
 rec=report['buildLog'][5]['stdout'];need(stream(rec) is None and rec['bytes']>16<<10,'exact observed truncated build-runtime descriptor')
 row=next(x for x in report['setupLedger'] if x['phase']=='pre-create-toolchain-runtime')
 need(row['status']=='ok','actual available pre-create runtime')
 cmd=row['commands'][-1];need(cmd['label']=='runtimes-post-install' and cmd['rc']==0,'exact subsequent full post-install inventory')
 raw=h.unblob(cmd['stdout'],1<<20)
 need(len(raw)==rec['bytes'] and sha(raw)==rec['sha256'] and raw[-(16<<10):]==h.unblob(rec['tail'],16<<10),'identical complete runtime bytes by SHA and retained tail')
 return rec,raw
def replay(repo,raw,expected_sha):
 repo=Path(repo).resolve();provenance(repo)
 need(type(raw) is bytes and 0<len(raw)<=8<<20 and sha(raw)==expected_sha,'already age-authenticated report digest')
 sys.path.insert(0,str(repo/DIR))
 import support as s,receipt as q,runtime_policy as rp
 try:b,h,life,old=s.modules(repo);mods=b.modules(repo)
 finally:sys.path.pop(0)
 r=h.obj(raw)
 need(b.canon(r)==raw and (r['schema'],r['run'],r['commit'])==(life.SCHEMA,RUN,ACT),'exact canonical actual report')
 need(r['runtimeAdmissionVersion']==rp.VERSION and r['metalAdmissionVersion']==s.METAL_VERSION,'exact original double admission marker')
 need(r['diagnosticCompleted'] is False and r['productEvidence'] is False and r['recordingAttempted'] is False and r['visual']=='not-evaluated' and r['phases']==[],'blocked-only no native/visual acceptance')
 original=old.replay(repo,r);need(original['classification']=='blocked-or-incomplete-no-migration-state-proof','original blocked replay')
 ledger=q.validate_ledger(r,mods,b,h)
 need(ledger['blockedStage']=='boot' and ledger['runtimeObservation']=='exact-runtime-available' and ledger['runtimeProvision']['installSucceeded'] is True,'exact successful pre-create and boot block')
 rows=r['setupLedger'];need([x['phase'] for x in rows]==['source-prepare','pre-create-toolchain-runtime','lease-create','build','boot','cleanup'] and [x['status'] for x in rows]==['ok','ok','ok','ok','error','ok'],'exact observed phase envelope')
 need(rows[4]['error']=={'type':'TimeoutExpired','detail':"Command '['xcrun', 'simctl', 'list', 'devices', '-j']' timed out after 45 seconds"} and r['blocker']=='TimeoutExpired','actual original boot timeout')
 uid=h.uid(h.unblob(rows[2]['commands'][1]['stdout']).decode().strip())
 need(r['cleanup']==h.STRICT and uid.lower() not in h.inventory(h.unblob(r['finalInventory']),mods[7]),'strict owned cleanup and final exact UUID absence')
 rec,recovered=full_runtime(r,h,old.stream)
 previous=old.stream
 def checked_stream(row):
  value=previous(row)
  if row is rec:need(value is None,'original bounded stream remains truncated');return recovered
  return value
 # Only augment the one exact descriptor in-memory for original build replay.
 # The raw report stays byte-identical and original blocked replay stays blocked.
 old.stream=checked_stream
 try:
  metal=q.metal_evidence(r,mods,old,h)
  need(metal['initialObservation']=='missing' and metal['installSucceeded'] and metal['postObservation']=='ready' and metal['compileSucceeded'] and metal['linkSucceeded'],'actual strict Metal chain')
  builds,donors=old.build_replay(repo,{**r,'device':uid},mods)
 finally:old.stream=previous
 need(b.canon(r)==raw,'never mutate original canonical report')
 return {**original,'preCreateEvidence':{k:v for k,v in ledger.items() if k!='blockerDetail'},'metalProvision':metal,'buildRuntimeExactByFullDigestAndTail':True,'actualExactBuildReplay':True,'actualAppBuilds':len(builds),'actualDonorBuilds':len(donors),'strictCleanup':True,'bootInventoryTimeoutSeconds':45,'bootInventoryPosition':'not-distinguishable-in-original-ledger','actualNativeMigration':False,'recordingAttempted':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--authenticated-report',type=Path,required=True);p.add_argument('--expected-sha',required=True);a=p.parse_args()
 try:print(json.dumps(replay(a.repo,a.authenticated_report.read_bytes(),a.expected_sha),sort_keys=True,separators=(',',':')))
 except Exception:print('F02 F03 EXACT V4 PARTIAL REPLAY REJECTED');raise SystemExit(1)
