"""Independent actual K2 build/checkpoint replay; no native or writes."""
import re,plistlib
from pathlib import Path
import support as s,lifecycle as life,host
def build_replay(repo,report,mods):
 pre,c,b,h,old,r,scope,v,metal,fl,audit,collector,hs=mods;m=s.facts(repo,mods);h.need(report['source']==m,'exact actual source map')
 app,donor=report['app'],report['donor'];root,derived=Path(app['root']),Path(app['derived'])
 h.need(root.is_absolute() and root.name=='app' and derived==root/'build','actual isolated app build root')
 scope.validate_generated(app['generated'],audit);scope.validate_lists(app['filelists'],root,derived,m['app'],fl);scope.validate_artifacts(app['artifacts'],derived)
 droot=root.parent/'donor';h.need(Path(donor['root'])==droot and Path(donor['app'])==droot/'build/Build/Products/Debug-iphonesimulator/OrbitCourier.app','exact donor build root')
 info=plistlib.loads(scope.unpayload(donor['info']));h.need(info.get('CFBundleIdentifier')==s.DONOR and info.get('CFBundleExecutable')=='OrbitCourier' and re.fullmatch('[a-f0-9]{64}',donor['binarySHA256']),'actual donor binary')
 log=report['buildLog'];h.need(type(log) is list and len(log)<80,'bounded actual build log')
 labels=[x['label'] for x in log];base=['xcode','developer','sdk','sdk-version','swift-version','runtimes','metal-probe']
 h.need(labels[:len(base)]==base,'exact toolchain prefix')
 at=len(base);probe=log[at-1]
 status=metal.metal_status(probe['rc'],r.text(probe),r.text(probe,'stderr'))
 if status=='missing':
  h.need(labels[at:at+2]==['metal-install','metal-post-install'] and metal.metal_status(log[at+1]['rc'],r.text(log[at+1]),r.text(log[at+1],'stderr'))=='ready','exact missing Metal recovery');at+=2
 else:h.need(status=='ready','exact ready Metal')
 expected=['metal-compile','metal-link','generator-fetch','generator-unzip','generator-version']
 expected+=['generate-app','build-app']+['arch-app-'+k for k in ('app','share','runner','xctest')]+['generate-donor','build-donor','arch-donor']
 h.need(labels[at:]==expected,'exact single app/donor command sequence')
 by={}
 for row in log:
  h.need(set(row)=={'label','argv','cwd','rc','stdout','stderr'} and type(row['argv']) is list and type(row['rc']) is int and (row['rc']==0 or row is probe and status=='missing'),'actual build/tool exit')
  r.stream(row['stdout']);r.stream(row['stderr']);by[row['label']]=row
 developer=r.text(by['developer']);h.need(r.text(by['xcode'])==v.XCODE and v.developer_valid(developer) and r.text(by['sdk'])==developer+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk' and r.text(by['sdk-version'])=='27.3' and v.swift_valid(r.text(by['swift-version'])),'actual toolchain')
 h.need(by['xcode']['argv']==['xcodebuild','-version'] and by['sdk']['argv']==['xcrun','--sdk','iphonesimulator','--show-sdk-path'] and by['sdk-version']['argv']==['xcrun','--sdk','iphonesimulator','--show-sdk-version'] and by['swift-version']['argv']==['xcrun','--sdk','iphonesimulator','swiftc','--version'] and by['runtimes']['argv']==[*h.SIM,'list','runtimes','-j'],'actual exact toolchain commands')
 developer_cmd=by['developer']['argv'];h.need(len(developer_cmd)==6 and Path(developer_cmd[0]).is_absolute() and developer_cmd[1:]==['-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER],'actual selected developer resolver')
 runtime=h.obj(r.stream(by['runtimes']['stdout']))['runtimes'];h.need(len([x for x in runtime if x.get('identifier')==h.RT and x.get('isAvailable') is True and x.get('version')=='27.3' and x.get('buildversion')=='24C64'])==1,'actual exact runtime')
 h.need(by['metal-probe']['argv']==metal.PROBE and (status!='missing' or by['metal-install']['argv']==metal.INSTALL and by['metal-post-install']['argv']==metal.PROBE),'exact Metal commands')
 h.need(re.fullmatch(r'(?:Version: )?2\.46\.0',r.text(by['generator-version'])),'exact actual generator version')
 gen=Path(by['generator-version']['argv'][0]);h.need(gen.is_absolute() and gen.parts[-3:]==('xcodegen','bin','xcodegen'),'exact pinned generator layout')
 h.need(by['generator-version']['argv']==[str(gen),'--version'],'exact generator version command')
 fetch=by['generator-fetch']['argv'];archive=Path(fetch[-1]);h.need(fetch==['/usr/bin/curl','--fail','--silent','--location','--proto','=https','--proto-redir','=https','--max-time','90','--max-filesize','60000000','https://github.com/yonaskolb/XcodeGen/releases/download/2.46.0/xcodegen.zip','-o',str(archive)] and archive.name=='xcodegen.zip' and archive.is_absolute(),'exact generator archive command')
 h.need(by['generator-unzip']['argv']==['/usr/bin/ditto','-x','-k',str(archive),str(archive.parent/'xcodegen-dist')] and gen==archive.parent/'xcodegen-dist/xcodegen/bin/xcodegen','exact generator extraction')
 out=archive.parent
 h.need(by['metal-compile']['argv']==['xcrun','--sdk','iphonesimulator','metal','-c','-target','air64-apple-ios27.3-simulator',str(out/'probe.metal'),'-o',str(out/'probe.air')] and by['metal-link']['argv']==['xcrun','--sdk','iphonesimulator','metallib',str(out/'probe.air'),'-o',str(out/'probe.metallib')],'exact simulator Metal compile/link probes')
 h.need(by['build-app']['argv']==b.build_args(root,report['device']) and by['build-app']['cwd']==str(root),'exact selected app build');h.need(by['generate-app']['argv']==[str(gen),'generate','--spec','project.yml'] and by['generate-app']['cwd']==str(root),'exact app generate')
 for k in ('app','share','runner','xctest'):
  path=derived/app['artifacts']['binaries'][k]['executable'];h.need(r.text(by['arch-app-'+k])=='arm64' and by['arch-app-'+k]['argv']==['xcrun','lipo','-archs',str(path)],'actual exact app arch')
 h.need(by['build-donor']['argv']==b.build_args(droot,report['device'],True) and by['build-donor']['cwd']==str(droot) and r.text(by['arch-donor'])=='arm64','actual donor build/arch')
 h.need(by['generate-donor']['argv']==[str(gen),'generate','--spec','project.yml'] and by['generate-donor']['cwd']==str(droot) and by['arch-donor']['argv']==['xcrun','lipo','-archs',str(Path(donor['app'])/'OrbitCourier')],'exact donor generation/arch')
 return app,donor
def replay(repo,report):
 mods=s.modules(repo);pre,c,b,h,old,r,scope,v,metal,fl,audit,collector,hs=mods
 h.need(report.get('schema')==life.SCHEMA and report.get('scope')==life.SCOPE and report.get('productEvidence') is False and report.get('recordingAttempted') is False and report.get('visual')=='not-evaluated','structural-only scope')
 if report.get('diagnosticCompleted') is not True:return dict(classification='blocked-or-incomplete-no-mounted-note-state-proof',productEvidence=False,visual='not-evaluated')
 h.need('blocker' not in report and report['cleanup']==h.STRICT and report['testGroupCleaned'] is True,'actual strict cleanup')
 app,donor=build_replay(repo,report,mods);bins=app['artifacts']['binaries'];device=Path(report['deviceRoot']);udid=h.uid(report['device']);container=Path(report['container']);exe=Path(report['executable'])
 h.need(device.parts[-2:]==(udid,'data') and container.parent==device/'Containers/Data/Application','actual same device/data container');cid=h.uid(container.name);appuid=h.uid(exe.parent.parent.name);h.target_executable(device,exe)
 pf=report['preflight'];before=h.inventory(h.unblob(pf['before']),collector)
 h.need(udid.lower() not in before and report['name'].startswith(life.PREFIX) and all(x['name']!=report['name'] for _,x in before.values()),'fresh owned actual device')
 h.uid(report['name'].removeprefix(life.PREFIX))
 for key,st in (('created','Shutdown'),('booted','Booted')):
  rt,row=h.inventory(h.unblob(pf[key]),collector)[udid.lower()]
  h.need(rt==h.RT and row.get('name')==report['name'] and row.get('deviceTypeIdentifier')==h.TYPE and row.get('state')==st and row.get('isAvailable') is True,'actual owned device state')
  if key=='booted':h.need(row.get('dataPath')==str(device),'exact owned root')
 h.need(pf['model']=='iPhone18,3' and pf['runtime']=='27.3' and all(x.encode() not in h.unblob(pf['appsBefore']) for x in (s.BUNDLE,s.RUNNER,s.DONOR)),'actual fresh model/runtime/apps')
 h.need(udid.lower() not in h.inventory(h.unblob(report['finalInventory']),collector),'actual owned final absence')
 install=[]
 for k,path in (('donorInstall',donor['app']),('appInstall',str(Path(app['derived'])/scope.APP))):
  x=report[k];h.need(x['argv']==[*h.SIM,'install',udid,path] and x['rc']==0 and h.num(x['start'])<=h.num(x['end']),'actual exact install command');install.append(x)
 since,start,finish=(h.num(report[k]) for k in ('since','start','finish'))
 h.need(install[0]['end']<=install[1]['start']<=install[1]['end']<=since<=start<finish,'actual install/test order')
 paths=report['callbackProcesses'];h.need(paths.get(str(exe))==s.BUNDLE and len(paths)==2 and set(paths.values())=={s.BUNDLE,s.DONOR},'actual exact two callback identities')
 for path,bundle in paths.items():
  p=Path(path);tail=('DuoReader.app','DuoReader') if bundle==s.BUNDLE else ('OrbitCourier.app','OrbitCourier')
  h.need(p.parts[-2:]==tail and p.parent.parent.parent==device/'Containers/Bundle/Application','exact installed callback image');h.uid(p.parent.parent.name)
 raw=h.unblob(report['xctest'],2<<20);old.invocation(raw,s.CASE,udid)
 old.exact_tests(h.obj(h.unblob(report['tree'],1<<20)),h.obj(h.unblob(report['summary'],1<<20)),s.CASE,udid,report['name'],start,finish)
 markers=re.findall(r'(?m)^\s*K2NOTE ([a-z-]+) ([0-9.]+)\s*$',raw.decode('utf8','strict'))
 h.need([x[0] for x in markers]==list(c.STAGES) and type(report['rows']) is list and len(report['rows'])==len(markers),'actual exact XCTest checkpoint rows/markers')
 rows=[];rid=None;directory=None;prev=start
 for x,marker in zip(report['rows'],markers):
  h.need(set(x)=={'stage','device','appContainer','appExecutable','appBinarySHA256','appDataMetadata','runnerBinarySHA256','runnerPluginSHA256','directory','runnerContainer','request','mtime','ack','ackAt','processBefore','processAfter','processFinal','before','after','callbacks','normalizedCallbacks'},'actual exact checkpoint row')
  r.app_identity(x,device,exe,container,bins['app']['binarySHA256'])
  h.need(x['runnerBinarySHA256']==bins['runner']['binarySHA256'] and x['runnerPluginSHA256']==bins['xctest']['binarySHA256'],'actual exact runner and plugin identity')
  rid0=h.uid(x['runnerContainer']);h.need(rid in (None,rid0) and rid0 not in (cid,appuid),'same actual runner container');rid=rid0
  d=x['directory'];h.need(d.startswith(host.PREFIX) and directory in (None,d),'unique actual runner directory');h.uid(d.removeprefix(host.PREFIX));directory=d
  reqraw=h.unblob(x['request'],1024);rq=h.obj(reqraw);t=h.num(float(rq['time']));ack=h.num(x['ackAt'])
  p0,p1,p2=(x[k] for k in ('processBefore','processAfter','processFinal'));ids=h.process_ids(p0,device,exe)
  h.need(ids==h.process_ids(p1,device,exe)==h.process_ids(p2,device,exe),'same actual process throughout read/write/ACK')
  h.need(prev<=t<=p0['start']<=p0['end']<=p1['start']<=p1['end']<=p2['start']<=p2['end']<=ack<=float(marker[1])<=finish and marker[0]==x['stage'],'actual checkpoint/process/marker chronology');prev=float(marker[1])
  cb=host.callbacks(h,h.unblob(x['callbacks'],1<<20),paths,since);h.need(cb==x['normalizedCallbacks'],'actual callback raw replay')
  rows.append(dict(stage=x['stage'],request=reqraw,ack=h.unblob(x['ack'],128),requestMtime=x['mtime'],ackTime=ack,container=cid,app=appuid,runner=rid,pid=ids[0] if ids else None,callbacks=cb,before=None if x['before'] is None else h.decode_state(x['before']),after=None if x['after'] is None else h.decode_state(x['after'])))
 facts=c.check(rows,cid,appuid,rid)
 return dict(classification='actual-native-mounted-note-source-structural-state-only',productEvidence=False,recordingAttempted=False,visual='not-evaluated',facts=facts)
