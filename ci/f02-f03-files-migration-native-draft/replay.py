"""Independent migration structural state replay; no device API."""
import re,plistlib
from pathlib import Path
import build as b,bridge as h,lifecycle as life
def stream(c):
 h.need(type(c) is dict and set(c)=={'bytes','sha256','tail'} and type(c['bytes']) is int and 0<=c['bytes']<=1<<20 and re.fullmatch(r'[a-f0-9]{64}',c['sha256']),'actual tool stream shape')
 raw=h.unblob(c['tail'],16<<10);h.need(len(raw)==min(c['bytes'],16<<10) and (len(raw)!=c['bytes'] or h.sha(raw)==c['sha256']),'actual stream tail digest');return raw if len(raw)==c['bytes'] else None
def text(rec,key='stdout'):
 raw=stream(rec[key]);h.need(raw is not None,'actual short tool output retained');return raw.decode('utf8','strict').strip()
def build_replay(repo,report,mods):
 pre,c,scope,v,metal,fl,audit,collector,host=mods;m=b.facts(repo,mods);h.need(report['source']==m,'exact source map')
 builds=report['builds'];donors=report['donors'];h.need(set(builds)==set(b.CASES) and set(donors)==set(b.DONORS),'dual builds and two donors')
 roots={}
 for phase in b.CASES:
  x=builds[phase];root,derived=Path(x['root']),Path(x['derived'])
  h.need(root.is_absolute() and root.name==phase and derived==root/'build' and '..' not in root.parts,'exact isolated build root');roots[phase]=root
  scope.validate_generated(x['generated'],audit);scope.validate_lists(x['filelists'],root,derived,m[phase],fl);scope.validate_artifacts(x['artifacts'],derived)
 h.need(roots['legacy'].parent==roots['candidate'].parent,'same build family')
 for key,bundle in zip(('txt','epub'),b.DONORS):
  d=donors[bundle];root=Path(d['root']);h.need(root==roots['legacy'].parent/'donors'/key and Path(d['app'])==root/'build/Build/Products/Debug-iphonesimulator/OrbitCourier.app','exact donor build path')
  import plistlib
  info=plistlib.loads(scope.unpayload(d['info']));h.need(info.get('CFBundleIdentifier')==bundle and info.get('CFBundleExecutable')=='OrbitCourier' and re.fullmatch(r'[a-f0-9]{64}',d['binarySHA256']),'exact actual donor binary')
 log=report['buildLog'];h.need(type(log) is list and len(log)<80,'bounded actual build log')
 labels=[x['label'] for x in log];base=['xcode','developer','sdk','sdk-version','swift-version','runtimes','metal-probe']
 h.need(labels[:len(base)]==base,'exact toolchain prefix')
 at=len(base);probe=log[at-1]
 status=metal.metal_status(probe['rc'],text(probe),text(probe,'stderr'))
 if status=='missing':
  h.need(labels[at:at+2]==['metal-install','metal-post-install'] and metal.metal_status(log[at+1]['rc'],text(log[at+1]),text(log[at+1],'stderr'))=='ready','exact missing Metal recovery');at+=2
 else:h.need(status=='ready','exact ready Metal')
 expected=['metal-compile','metal-link','generator-fetch','generator-unzip','generator-version']
 for phase in b.CASES:expected+=['generate-'+phase,'build-'+phase]+['arch-'+phase+'-'+k for k in ('app','share','runner','xctest')]
 for key in ('txt','epub'):expected+=['generate-donor-'+key,'build-donor-'+key,'arch-donor-'+key]
 h.need(labels[at:]==expected,'exact dual build command sequence')
 by={}
 for row in log:
  h.need(set(row)=={'label','argv','cwd','rc','stdout','stderr'} and type(row['argv']) is list and type(row['rc']) is int and (row['rc']==0 or row is probe and status=='missing'),'actual build/tool exit')
  stream(row['stdout']);stream(row['stderr']);by[row['label']]=row
 developer=text(by['developer']);h.need(text(by['xcode'])==v.XCODE and v.developer_valid(developer) and text(by['sdk'])==developer+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk' and text(by['sdk-version'])=='27.3' and v.swift_valid(text(by['swift-version'])),'actual toolchain')
 runtime=h.obj(stream(by['runtimes']['stdout']))['runtimes'];h.need(len([x for x in runtime if x.get('identifier')==h.RT and x.get('isAvailable') is True and x.get('version')=='27.3' and x.get('buildversion')=='24C64'])==1,'actual exact runtime')
 h.need(by['metal-probe']['argv']==metal.PROBE and (status!='missing' or by['metal-install']['argv']==metal.INSTALL and by['metal-post-install']['argv']==metal.PROBE),'exact Metal commands')
 h.need(re.fullmatch(r'(?:Version: )?2\.46\.0',text(by['generator-version'])),'exact actual generator version')
 gen=Path(by['generator-version']['argv'][0]);h.need(gen.is_absolute() and gen.parts[-3:]==('xcodegen','bin','xcodegen'),'exact pinned generator layout')
 h.need(by['generator-version']['argv']==[str(gen),'--version'],'exact generator version command')
 fetch=by['generator-fetch']['argv'];archive=Path(fetch[-1]);h.need(fetch==['/usr/bin/curl','--fail','--silent','--location','--proto','=https','--proto-redir','=https','--max-time','90','--max-filesize','60000000','https://github.com/yonaskolb/XcodeGen/releases/download/2.46.0/xcodegen.zip','-o',str(archive)] and archive.name=='xcodegen.zip' and archive.is_absolute(),'exact generator archive command')
 h.need(by['generator-unzip']['argv']==['/usr/bin/ditto','-x','-k',str(archive),str(archive.parent/'xcodegen-dist')] and gen==archive.parent/'xcodegen-dist/xcodegen/bin/xcodegen','exact generator extraction')
 out=archive.parent
 h.need(by['metal-compile']['argv']==['xcrun','--sdk','iphonesimulator','metal','-c','-target','air64-apple-ios27.3-simulator',str(out/'probe.metal'),'-o',str(out/'probe.air')] and by['metal-link']['argv']==['xcrun','--sdk','iphonesimulator','metallib',str(out/'probe.air'),'-o',str(out/'probe.metallib')],'exact simulator Metal compile/link probes')
 for phase,root in roots.items():
  h.need(by['build-'+phase]['argv']==b.build_args(root,report['device']) and by['build-'+phase]['cwd']==str(root),'exact actual product build command')
  h.need(by['generate-'+phase]['argv']==[str(gen),'generate','--spec','project.yml'] and by['generate-'+phase]['cwd']==str(root),'exact product generation')
  for k in ('app','share','runner','xctest'):
   path=Path(builds[phase]['derived'])/builds[phase]['artifacts']['binaries'][k]['executable']
   h.need(text(by['arch-'+phase+'-'+k])=='arm64' and by['arch-'+phase+'-'+k]['argv']==['xcrun','lipo','-archs',str(path)],'actual exact binary arch')
 for key,bundle in zip(('txt','epub'),b.DONORS):
  root=Path(donors[bundle]['root']);h.need(by['build-donor-'+key]['argv']==b.build_args(root,report['device'],True) and by['build-donor-'+key]['cwd']==str(root) and text(by['arch-donor-'+key])=='arm64','actual donor command/architecture')
  h.need(by['generate-donor-'+key]['argv']==[str(gen),'generate','--spec','project.yml'] and by['generate-donor-'+key]['cwd']==str(root) and by['arch-donor-'+key]['argv']==['xcrun','lipo','-archs',str(Path(donors[bundle]['app'])/'OrbitCourier')],'exact donor generation/arch command')
 return builds,donors
def app_identity(row,device,exe,container,binary):
 h.need(row['device']==device.parent.name and row['appContainer']==str(container) and row['appExecutable']==str(exe) and row['appBinarySHA256']==binary,'actual per-stage installed app/container identity')
 meta=plistlib.loads(h.unblob(row['appDataMetadata'],1<<20));h.need(meta.get('MCMMetadataIdentifier')==b.BUNDLE,'actual data container metadata identity')
def closed_row(row,device,exe,container,binary,stage):
 h.need(set(row)=={'stage','device','appContainer','appExecutable','appBinarySHA256','appDataMetadata','observedAt','processBefore','processAfter','state'},'exact closed observation schema')
 app_identity(row,device,exe,container,binary)
 h.need(row['stage']==stage and h.process_ids(row['processBefore'],device,exe)==h.process_ids(row['processAfter'],device,exe)==[] and h.num(row['processBefore']['end'])<=h.num(row['processAfter']['start'])<=h.num(row['processAfter']['end'])<=h.num(row['observedAt']),'actual stable closed process observations')
 state=h.decode_state(row['state'])
 return dict(stage=stage,device=device.parent.name,container=str(container),binarySHA256=binary,processVerifiedAbsent=True,observedAt=row['observedAt'],**state)
def phase_rows(repo,phase,report,phase_report,contract,values,device,exe,container,binary,processes,since,baseline,previous_events):
 case=b.CASES[phase];pr=phase_report
 h.need(pr['phase']==phase and pr['case']==case and pr['complete'] is True and pr['testGroupCleaned'] is True and 'blocker' not in pr,'exact actual phase result')
 start,finish=h.num(pr['start']),h.num(pr['finish']);h.need(start<finish,'actual phase chronology')
 raw=h.unblob(pr['xctest'],2<<20);life.invocation(raw,case,report['device']);life.exact_tests(h.obj(h.unblob(pr['tree'],1<<20)),h.obj(h.unblob(pr['summary'],1<<20)),case,report['device'],report['name'],start,finish)
 launches=life.launch_markers(raw,phase);h.need(launches==pr['launches'] and all(start<=x<=finish for x in launches),'actual exact fresh launch markers')
 transitions=pr['transitions'];h.need(type(transitions) is list and 1<=len(transitions)<=8,'bounded actual process transitions')
 prev=start;sequence=[]
 for r in transitions:
  ids=h.process_ids(r,device,exe);h.need(prev<=r['start']<=r['end']<=finish and (not sequence or sequence[-1]!=ids),'actual process transition order');prev=r['end'];sequence.append(ids)
 live=[x[0] for x in sequence if x]
 h.need(len(live)==(1 if phase=='legacy' else 2) and len(set(live))==len(live) and sequence[-1]==[],'actual distinct process launch/stop sequence')
 # Initial absent may be sampled before first live; install boundary also proves absence.
 h.need(sequence in (([[],[live[0]],[]] if phase=='legacy' else [[],[live[0]],[],[live[1]],[]]),([ [live[0]],[]] if phase=='legacy' else [[live[0]],[],[live[1]],[]])),'exact process transition shape')
 wanted=[n for p,n in contract.REQUESTS if p==phase];h.need(type(pr['rows']) is list and [r['stage'] for r in pr['rows']]==wanted,'exact phase request rows')
 rows=[];snaps=[];seen=set();events=previous_events;runner=None;directory=None;previous=start
 for r in pr['rows']:
  h.need(set(r)=={'phase','stage','device','appContainer','appExecutable','appBinarySHA256','appDataMetadata','runnerBinarySHA256','runnerPluginSHA256','directory','runnerContainer','request','mtime','observedAt','ack','ackAt','processBefore','processAfter','processFinal','state','callbacks'},'exact actual checkpoint schema')
  app_identity(r,device,exe,container,binary)
  bins=report['builds'][phase]['artifacts']['binaries'];h.need(r['runnerBinarySHA256']==bins['runner']['binarySHA256'] and r['runnerPluginSHA256']==bins['xctest']['binarySHA256'],'exact observed phase runner/plugin hashes')
  stage=r['stage'];h.need(r['phase']==phase and r['directory'].startswith('f02-f03-files-migration-'+phase+'-'),'actual phase runner directory')
  h.uid(r['directory'].removeprefix('f02-f03-files-migration-'+phase+'-'));h.need(directory in (None,r['directory']),'one phase directory');directory=r['directory']
  rr=h.uid(r['runnerContainer']);h.need(rr!=container.name and runner in (None,rr),'same phase runner container');runner=rr
  req=h.obj(h.unblob(r['request'],1024));nonce=h.uid(req['nonce']);h.need(set(req)=={'phase','name','nonce','time'} and (req['phase'],req['name'])==(phase,stage) and nonce not in seen and h.unblob(r['ack'],128)==nonce.encode(),'actual request and exclusive ACK');seen.add(nonce)
  t=float(req['time']);ack=h.num(r['ackAt']);observed=h.num(r['observedAt']);before,after,final=(r[k] for k in ('processBefore','processAfter','processFinal'))
  ids=h.process_ids(before,device,exe);h.need(ids==h.process_ids(after,device,exe)==h.process_ids(final,device,exe),'actual stable process across read/ACK')
  h.need(previous<=t<=before['start']<=before['end']<=after['start']<=after['end']<=observed<=final['start']<=final['end']<=ack<=finish and ack-t<=90 and abs(h.num(r['mtime'])-t)<=5,'actual request/read/ACK chronology');previous=ack
  export=stage.endswith('-export-confirmed');closed=stage.endswith('-closed')
  h.need(ids==[] if closed or export else ids==[live[0]],'actual stage process')
  rows.append(dict(phase=phase,name=stage,nonce=nonce,time=req['time'],requestMTIME=r['mtime'],ackTime=ack,ackNonce=nonce,directory=directory))
  actual=h.events(h.unblob(r['callbacks'],1<<20),processes,since);count={'txt-export-confirmed':2,'epub-export-confirmed':4,'txt-import-returned':5,'epub-import-returned':6}.get(stage,6)
  h.event_prefix(actual,values,count,events,t,since);events=actual
  if export:h.need(r['state'] is None,'no app state at donor export')
  else:
   state=h.decode_state(r['state'])
   if closed:
    h.closed_check(repo,contract,values,state,baseline,phase=='candidate')
    if phase=='legacy':baseline=state
    snaps.append(dict(stage=stage,device=report['device'],container=str(container),binarySHA256=binary,processVerifiedAbsent=True,observedAt=observed,**state))
   else:h.imports(contract,values,state,1 if stage.startswith('txt') else 2)
 if phase=='legacy':
  h.need(rows[1]['ackTime']<=launches[0]<=float(rows[2]['time']) and next(x for x in transitions if h.process_ids(x,device,exe))['start']<=float(rows[2]['time']),'actual legacy donor-to-product launch boundary')
 if phase=='candidate':
  first,second=launches
  live_records=[r for r in transitions if h.process_ids(r,device,exe)]
  h.need(first<=float(rows[0]['time']) and live_records[0]['start']<=float(rows[0]['time']) and rows[0]['ackTime']<=second<=float(rows[1]['time']) and rows[0]['ackTime']<=live_records[1]['start']<=float(rows[1]['time']),'two distinct actual candidate live processes bounded by normal stop/ACK')
 return rows,snaps,events,baseline,launches
def replay(repo,r):
 mods=b.modules(repo);pre,c,scope,v,metal,fl,audit,collector,host=mods
 h.need(r.get('schema')==life.SCHEMA and r.get('scope')==life.SCOPE and r.get('productEvidence') is False and r.get('recordingAttempted') is False and r.get('visual')=='not-evaluated','structural-only scope')
 if r.get('diagnosticCompleted') is not True:return dict(classification='blocked-or-incomplete-no-migration-state-proof',productEvidence=False,visual='not-evaluated')
 h.need('blocker' not in r and r['cleanup']==h.STRICT,'actual strict cleanup')
 builds,donors=build_replay(repo,r,mods);device=Path(r['deviceRoot']);uid=h.uid(r['device']);container=Path(r['container']);oldexe=Path(r['legacyExecutable']);newexe=Path(r['candidateExecutable'])
 h.need(device.parts[-2:]==(uid,'data') and container.parent==device/'Containers/Data/Application','exact same owned device/container root');h.uid(container.name)
 oldhash=builds['legacy']['artifacts']['binaries']['app']['binarySHA256'];newhash=builds['candidate']['artifacts']['binaries']['app']['binarySHA256'];h.need(oldhash!=newhash,'distinct actual old/new binary')
 pf=r['preflight'];before=h.inventory(h.unblob(pf['before']),collector);h.need(uid.lower() not in before and r['name'].startswith(h.PREFIX) and all(x['name']!=r['name'] for _,x in before.values()),'fresh actual simulator')
 h.uid(r['name'].removeprefix(h.PREFIX))
 for k,st in (('created','Shutdown'),('booted','Booted')):
  rt,row=h.inventory(h.unblob(pf[k]),collector)[uid.lower()]
  h.need(rt==h.RT and row.get('name')==r['name'] and row.get('deviceTypeIdentifier')==h.TYPE and row.get('state')==st and row.get('isAvailable') is True,'actual owned simulator state')
  if k=='booted':h.need(row.get('dataPath')==str(device),'exact booted device root')
 h.need(pf['model']=='iPhone18,3' and pf['runtime']=='27.3' and all(x.encode() not in h.unblob(pf['appsBefore']) for x in (b.BUNDLE,b.RUNNER,*b.DONORS)),'actual fresh apps/model/runtime')
 h.need(uid.lower() not in h.inventory(h.unblob(r['finalInventory']),collector),'actual final device absence')
 for phase,key,exe,art in (('legacy','legacyInstall',oldexe,builds['legacy']),('candidate','candidateInstall',newexe,builds['candidate'])):
  x=r[key];h.need(x['argv']==[*h.SIM,'install',uid,str(Path(art['derived'])/scope.APP)] and x['rc']==0 and h.num(x['start'])<=h.num(x['end']),'exact actual app install command')
  h.target_executable(device,exe)
 for k,x in r['donorInstalls'].items():h.need(k in donors and x['argv']==[*h.SIM,'install',uid,donors[k]['app']] and x['rc']==0 and h.num(x['end'])<=r['legacyInstall']['start'],'actual donor install before legacy')
 h.need(set(r['donorInstalls'])==set(donors),'two actual donor installs')
 processes=r['callbackProcesses'];h.need(processes.get(str(oldexe))==b.BUNDLE and set(processes.values())=={b.BUNDLE,*b.DONORS} and len(processes)==3,'actual legacy callback identities')
 for path,bundle in processes.items():
  p=Path(path);tail=('DuoReader.app','DuoReader') if bundle==b.BUNDLE else ('OrbitCourier.app','OrbitCourier')
  h.need(p.is_absolute() and p.parts[-2:]==tail and p.parent.parent.parent==device/'Containers/Bundle/Application','exact owned callback executable path');h.uid(p.parent.parent.name)
 phases=r['phases'];h.need(type(phases) is list and [x['phase'] for x in phases]==['legacy','candidate'],'exact two native phases')
 _,values=c.specs(repo);since=h.num(r['start']);finish=h.num(r['finish'])
 requests,oldsnaps,events,baseline,_=phase_rows(repo,'legacy',r,phases[0],c,values,device,oldexe,container,oldhash,processes,since,None,[])
 post=r['legacyPostTest'];closed=closed_row(post,device,oldexe,container,oldhash,'legacy-post-test-closed')
 h.need(h.decode_state(post['state'])==baseline and phases[0]['finish']<=post['processBefore']['start']<=post['observedAt']<=r['candidateInstall']['start'],'actual same legacy closed state after old test')
 installed=closed_row(r['installed'],device,newexe,container,newhash,'installed-before-launch')
 h.need(r['candidateInstall']['end']<=r['installed']['processBefore']['start']<=installed['observedAt']<=phases[1]['start'],'actual update before new launch')
 req2,newsnaps,new_events,_,launches=phase_rows(repo,'candidate',r,phases[1],c,values,device,newexe,container,newhash,processes,since,baseline,events)
 h.need(events==new_events and len(events)==6,'no candidate import callbacks')
 expected=dict(device=uid,container=str(container),legacyBinarySHA256=oldhash,candidateBinarySHA256=newhash,start=since,finish=finish,installStarted=r['candidateInstall']['start'],installFinished=r['candidateInstall']['end'],candidateLaunches=launches)
 summary=c.validate_sequence(repo,oldsnaps+[installed]+newsnaps,requests+req2,new_events,expected)
 return dict(classification='actual-native-files-migration-structural-state-only',productEvidence=False,visual='not-evaluated',recordingAttempted=False,strictCleanup=True,sourceMigration=summary)
