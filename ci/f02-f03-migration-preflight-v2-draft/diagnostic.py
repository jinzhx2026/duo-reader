"""V2 captures exact pre-create diagnostic evidence; no new runtime provision."""
import os,platform,re,plistlib,time
from pathlib import Path
import support as s,preflight as p
def diagnostic(repo,root,out,run,commit):
 repo,root,out=map(lambda x:Path(x).resolve(),(repo,root,out));b,h,life,replay=s.modules(repo);h.need(platform.system()=='Darwin' and platform.machine()=='arm64','native Apple Silicon only')
 h.need(not root.exists() and not out.exists() and all(not x.is_relative_to(y) for x in (repo,root,out) for y in (repo,root,out) if x!=y),'fresh disjoint locations')
 h.need(re.fullmatch(r'[1-9][0-9]{0,19}',run) and re.fullmatch(r'[a-f0-9]{40}',commit) and os.environ.get('GITHUB_RUN_ID')==run and os.environ.get('GITHUB_SHA')==commit and b.git(repo,'rev-parse','HEAD').decode().strip()==commit,'actual event identity')
 mods=b.modules(repo);pre,c,scope,v,metal,fl,audit,collector,host=mods
 os.umask(0o077);out.mkdir(mode=0o700);ledger=p.Ledger();lease=p.lease_type(h,ledger)(collector)
 report=dict(schema=life.SCHEMA,run=run,commit=commit,scope=life.SCOPE,productEvidence=False,recordingAttempted=False,visual='not-evaluated',diagnosticCompleted=False,buildLog=[],phases=[],setupLedger=ledger.rows)
 try:
  ledger.begin('source-prepare');manifest=b.prepare(repo,root,mods);ledger.finish()
  ledger.begin('pre-create-toolchain-runtime');h.need(os.environ.get('DEVELOPER_DIR')==v.DEVELOPER,'exact selected developer environment');p.check(ledger,mods,h);ledger.finish()
  ledger.begin('lease-create');u=lease.create();ledger.finish();lease.diagnosing=False
  ledger.begin('build')
  builds,donors=life.execute_build(repo,root,out,mods,lease,manifest,report['buildLog']);report.update(source=manifest,builds=builds,donors=donors);ledger.finish();ledger.begin('boot')
  lease.boot();apps=lease.cmd('listapps',u);h.need(all(n not in apps for n in (b.BUNDLE,b.RUNNER,*b.DONORS)),'fresh dedicated device apps')
  report.update(device=u,name=lease.name,preflight=dict(before=h.blob(lease.before),created=h.blob(lease.created),booted=h.blob(lease.booted),appsBefore=h.blob(apps.encode()),model='iPhone18,3',runtime='27.3'))
  ledger.finish();ledger.begin('install-legacy')
  report['donorInstalls']={bundle:life.install(lease,Path(donors[bundle]['app'])) for bundle in b.DONORS}
  old=builds['legacy'];new=builds['candidate'];oldapp=Path(old['derived'])/scope.APP;newapp=Path(new['derived'])/scope.APP
  report['legacyInstall']=life.install(lease,oldapp);since=time.time();native=h.Native(lease,host,life.pin_map(old,donors),old['artifacts']['binaries']['xctest']['binarySHA256'],since)
  container=native.app(b.BUNDLE,'data');exe=native.app(b.BUNDLE,'app');processes={str(exe):b.BUNDLE}
  for bundle in b.DONORS:processes[str(native.app(bundle,'app'))]=bundle;native.app(bundle,'data')
  # Fresh product app never launched and no old catalog/cache/owned keys.
  h.need(h.process_ids(h.process(native,exe),native.root,exe)==[],'fresh legacy app already running')
  col=container/'Library/Application Support/Collection';pref=container/'Library/Preferences'/(b.BUNDLE+'.plist')
  h.need(not col.exists() and (not pref.exists() or not any(k.startswith('owned.') for k in plistlib.loads(host.safe(pref,4<<20,container)))),'fresh no product source/cache/owned keys')
  report.update(start=since,deviceRoot=str(native.root),container=str(container),legacyExecutable=str(exe),callbackProcesses=processes)
  life.verify_build(scope,fl,audit,root/'legacy',manifest['legacy'],old)
  ledger.finish();ledger.begin('legacy-test');legacy=life.run_phase(repo,mods,'legacy',root/'legacy',out/'legacy',lease,native,container,exe,processes,None,None);report['phases'].append(legacy)
  h.need(legacy['complete'] and legacy['testGroupCleaned'],'actual legacy phase incomplete')
  life.verify_build(scope,fl,audit,root/'legacy',manifest['legacy'],old)
  ledger.finish();ledger.begin('legacy-closed');baseline=h.decode_state(legacy['rows'][-1]['state']);check=life.snapshot_row(native,container,exe,'legacy-post-test-closed')
  h.need(h.decode_state(check['state'])==baseline,'legacy state changed after actual test');report['legacyPostTest']=check
  ledger.finish();ledger.begin('install-candidate');timing=life.install(lease,newapp);report['candidateInstall']=timing
  native2=h.Native(lease,host,life.pin_map(new,donors),new['artifacts']['binaries']['xctest']['binarySHA256'],since)
  candidate_exe=native2.app(b.BUNDLE,'app');h.need(native2.app(b.BUNDLE,'data')==container,'same app data UUID across actual install')
  installed=life.snapshot_row(native2,container,candidate_exe,'installed-before-launch');installed_state=h.decode_state(installed['state'])
  h.closed_check(repo,c,c.specs(repo)[1],installed_state,baseline,False,True)
  report.update(candidateExecutable=str(candidate_exe),installed=installed)
  previous=h.events(h.unblob(legacy['rows'][-1]['callbacks']),processes,since)
  life.verify_build(scope,fl,audit,root/'candidate',manifest['candidate'],new)
  ledger.finish();ledger.begin('candidate-test');candidate=life.run_phase(repo,mods,'candidate',root/'candidate',out/'candidate',lease,native2,container,candidate_exe,processes,baseline,previous);report['phases'].append(candidate)
  h.need(candidate['complete'] and candidate['testGroupCleaned'],'actual candidate phase incomplete')
  life.verify_build(scope,fl,audit,root/'candidate',manifest['candidate'],new)
  report['finish']=time.time();ledger.finish();report['diagnosticCompleted']=True
 except Exception as exc:ledger.finish(exc);report.update(blocker=type(exc).__name__,diagnosticCompleted=False)
 finally:
  lease.diagnosing=False;ledger.begin('cleanup')
  try:report['cleanup']=lease.cleanup();report['finalInventory']=h.blob(lease.final) if lease.final is not None else None
  except Exception as exc:report['cleanup']=dict(cleanupConfirmed=False,error=type(exc).__name__);ledger.finish(exc)
  if report['cleanup']!=h.STRICT:report['diagnosticCompleted']=False;ledger.finish(ValueError('strict owned cleanup not confirmed'))
  else:ledger.finish()
 if report['diagnosticCompleted']:
  try:
   ledger.begin('replay');replay.replay(repo,report);ledger.finish()
  except Exception as exc:ledger.finish(exc);report.update(diagnosticCompleted=False,blocker=type(exc).__name__)
 raw=b.canon(report);h.need(len(raw)<=8<<20,'bounded private structural report')
 with (out/'checks.json').open('xb') as f:f.write(raw)
 return 2 # state-only diagnostic, never silently promote optical/full product acceptance
