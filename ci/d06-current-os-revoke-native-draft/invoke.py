"""Dormant single owned simulator current OS transaction; state-only intentional red."""
import argparse,os,platform,re,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import support as s,transaction as t,replay
SCHEMA='D06-CURRENT-OS-REVOKE-STATE-1';SCOPE='actual-current-source-real-simulator-authorization-revoke-state-only'
def guard(m,root,manifest,app):
 folder=root/'app';derived=folder/'build';m.scope.source_guard(folder,manifest,True)
 s.need(m.scope.generated(folder,m.audit)==app['generated'] and m.scope.filelists(folder,derived,manifest,m.fl)==app['filelists'] and m.scope.artifacts(derived)==app['artifacts'],'actual source/artifact drift')
def run(repo,root,out,run_id,commit):
 repo,root,out=map(lambda x:Path(x).resolve(),(repo,root,out))
 s.need(Path.cwd().resolve()==repo and not root.exists() and not out.exists() and all(not x.is_relative_to(y) for x in (repo,root,out) for y in (repo,root,out) if x!=y),'fresh disjoint private paths')
 s.need(re.fullmatch(r'[1-9][0-9]{0,19}',run_id) and re.fullmatch(r'[a-f0-9]{40}',commit) and os.environ.get('GITHUB_RUN_ID')==run_id and os.environ.get('GITHUB_SHA')==commit and s.git(repo,'rev-parse','HEAD').decode().strip()==commit,'exact actual event identity')
 os.umask(0o077);out.mkdir(mode=0o700)
 r=dict(schema=SCHEMA,scope=SCOPE,run=run_id,commit=commit,productEvidence=False,recordingAttempted=False,visual='not-evaluated',diagnosticCompleted=False,preCreate=[],buildLog=[])
 m=None;lease=None
 try:
  s.need(platform.system()=='Darwin' and platform.machine()=='arm64' and os.geteuid()!=0,'actual nonroot Apple Silicon only')
  m=s.modules(repo)
  own=repo/s.DIR
  for n in ('invoke.py','support.py','transaction.py','replay.py'):
   p=own/n;s.need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and p.read_bytes()==s.git(repo,'show',commit+':'+s.DIR+'/'+n),'tracked exact activation execution modules')
  s.need(Path(__file__).resolve()==own/'invoke.py' and Path(s.__file__).resolve()==own/'support.py' and Path(t.__file__).resolve()==own/'transaction.py' and Path(replay.__file__).resolve()==own/'replay.py','actual tracked module paths')
  r['stage']='source';manifest=s.stage(repo,root,m);r['source']=manifest
  r['stage']='pre-create';t.preflight(m,r['preCreate'])
  r['stage']='create';lease=m.h.Lease(m.collector);lease.name=s.PREFIX+lease.name.removeprefix(m.h.PREFIX);u=lease.create()
  r.update(device=u,name=lease.name)
  r['stage']='build';app=m.build.execute_build(repo,root,out,s.build_tuple(m),lease,{'app':manifest},r['buildLog']);r['app']=app
  r['stage']='boot';lease.boot();apps=lease.cmd('listapps',u);s.need(s.BUNDLE not in apps and s.RUNNER not in apps,'fresh dedicated simulator app inventory')
  r['lease']=dict(before=m.h.blob(lease.before),created=m.h.blob(lease.created),booted=m.h.blob(lease.booted),appsBefore=m.h.blob(apps.encode()),model='iPhone18,3',runtime='27.3')
  r['stage']='install';guard(m,root,manifest,app);lease.row('Booted');r['install']=m.life.install(lease,Path(app['derived'])/m.scope.APP)
  bins=app['artifacts']['binaries'];native=m.h.Native(lease,m.host,{s.BUNDLE:bins['app']['binarySHA256'],s.RUNNER:bins['runner']['binarySHA256']},bins['xctest']['binarySHA256'],time.time())
  container=native.app(s.BUNDLE,'data');exe=native.app(s.BUNDLE,'app');r['initial']=t.snapshot(m,native,'initial',container,exe)
  r['stage']='grant';guard(m,root,manifest,app);r['grant']={};t.run_case(m,root/'app',out/'grant',native,'grant',r['initial'],r['grant'])
  r['stage']='revoke';guard(m,root,manifest,app);r['revoke']={};t.revoke(m,native,r['grant'],r['initial'],r['revoke'])
  r['stage']='deny';guard(m,root,manifest,app);r['deny']={};t.run_case(m,root/'app',out/'deny',native,'deny',r['initial'],r['deny'])
  guard(m,root,manifest,app);r['diagnosticCompleted']=True;r['stage']='cleanup'
 except Exception as e:r.update(blocker=type(e).__name__,diagnosticCompleted=False)
 finally:
  try:
   if lease is None:r['cleanup']=dict(cleanupConfirmed=False,creationAttempted=False)
   elif lease.udid is None:r['cleanup']=lease.cleanup()
   else:
    lease.row() # never clean up an unverified or drifted device identity
    r['cleanup']=lease.cleanup();r['finalInventory']=m.h.blob(lease.final) if lease.final is not None else None
  except Exception as e:r['cleanup']=dict(cleanupConfirmed=False,error=type(e).__name__)
  if m is None or r['cleanup']!=m.h.STRICT:r['diagnosticCompleted']=False
 if r['diagnosticCompleted']:
  try:
   r['stage']='complete';replay.validate(repo,r,m)
  except Exception as e:r.update(stage='replay-blocked',blocker=type(e).__name__,diagnosticCompleted=False)
 import json
 raw=json.dumps(r,sort_keys=True,separators=(',',':'),allow_nan=False).encode();s.need(len(raw)<=8<<20,'bounded private report')
 with (out/'report.json').open('xb') as f:f.write(raw)
 return 2 # intentional red, not full UI/optical/product acceptance
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',required=True);p.add_argument('--commit',required=True);a=p.parse_args();raise SystemExit(run(a.repo,a.root,a.out,a.run,a.commit))
