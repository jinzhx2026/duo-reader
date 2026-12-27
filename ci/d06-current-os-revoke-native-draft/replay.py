"""Independent private host transaction replay, no OS access."""
import plistlib,re
from pathlib import Path
import support as s,transaction as t
def commands(m,rows,labels):
 s.need(type(rows) is list and [x['label'] for x in rows]==labels,'exact actual command order')
 by={}
 past=0
 for x in rows:
  s.need(set(x)=={'label','argv','start','end','monoStart','monoEnd','rc','stdout','stderr'} and type(x['argv']) is list and type(x['rc']) is int and x['rc']==0,'actual command facts')
  s.need(past<=m.h.num(x['start'])<=m.h.num(x['end']) and m.h.num(x['monoStart'])<=m.h.num(x['monoEnd']),'actual command clocks')
  past=x['end'];m.h.unblob(x['stdout'],1<<20);m.h.unblob(x['stderr'],1<<20);by[x['label']]=x
 return by
def preflight(m,rows):
 labels=[x['label'] for x in rows];base=['xcode','developer','sdk','sdk-version','swift-version','runtimes']
 is_install=labels==base+['runtime-install','runtimes-post-install','privacy-help']
 by=commands(m,rows,base+(['runtime-install','runtimes-post-install'] if is_install else [])+['privacy-help'])
 def raw(k):return m.h.unblob(by[k]['stdout'])
 def text(k):return raw(k).decode('utf8','strict').strip()
 v=m.v;dev=text('developer');py=by['developer']['argv'][0]
 expected={'xcode':['xcodebuild','-version'],'developer':[py,'-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER],'sdk':['xcrun','--sdk','iphonesimulator','--show-sdk-path'],'sdk-version':['xcrun','--sdk','iphonesimulator','--show-sdk-version'],'swift-version':['xcrun','--sdk','iphonesimulator','swiftc','--version'],'runtimes':m.rtm.LIST,'privacy-help':t.HELP}
 s.need(Path(py).is_absolute() and all(by[k]['argv']==a for k,a in expected.items()),'exact pre-create commands')
 s.need(text('xcode')==v.XCODE and v.developer_valid(dev) and text('sdk')==dev+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk' and text('sdk-version')=='27.3' and v.swift_valid(text('swift-version')),'actual pre-create toolchain')
 status,row=m.pure.checked_runtime(m.rtm,m.h.obj(raw('runtimes')))
 if is_install:
  s.need(status=='missing' and by['runtime-install']['argv']==m.rtm.INSTALL and by['runtimes-post-install']['argv']==m.rtm.LIST,'only exact absent permits runtime provision')
  status,row=m.pure.checked_runtime(m.rtm,m.h.obj(raw('runtimes-post-install')))
 s.need(status=='ready' and m.pure.model_supported(row) and t.help_ok(raw('privacy-help')),'actual runtime and privacy help')
def build(m,r,manifest):
 x=r['app'];root=Path(x['root']);derived=Path(x['derived']);s.need(root.is_absolute() and root.name=='app' and derived==root/'build','exact candidate root')
 m.scope.validate_generated(x['generated'],m.audit);m.scope.validate_lists(x['filelists'],root,derived,manifest,m.fl);m.scope.validate_artifacts(x['artifacts'],derived)
 log=r['buildLog'];labels=[x['label'] for x in log];base=['xcode','developer','sdk','sdk-version','swift-version','runtimes','metal-probe']
 s.need(labels[:len(base)]==base,'exact build toolchain prefix')
 probe=log[len(base)-1];by={y['label']:y for y in log}
 def raw(k,key='stdout'):return m.replay.stream(by[k][key])
 def text(k):return raw(k).decode('utf8','strict').strip()
 status=m.metal.metal_status(probe['rc'],raw('metal-probe').decode('utf8','strict'),raw('metal-probe','stderr').decode('utf8','strict'))
 extra=['metal-install','metal-post-install'] if status=='missing' else []
 s.need(status in ('missing','ready') and labels==base+extra+['metal-compile','metal-link','generator-fetch','generator-unzip','generator-version','generate-app','build-app']+['arch-app-'+k for k in ('app','share','runner','xctest')],'one exact candidate build sequence')
 for y in log:
  s.need(set(y)=={'label','argv','cwd','rc','stdout','stderr'} and type(y['rc']) is int and (y['rc']==0 or y is probe and status=='missing'),'actual command success')
  m.replay.stream(y['stdout']);m.replay.stream(y['stderr'])
 v=m.v;dev=text('developer');py=by['developer']['argv'][0];expected={'xcode':['xcodebuild','-version'],'developer':[py,'-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER],'sdk':['xcrun','--sdk','iphonesimulator','--show-sdk-path'],'sdk-version':['xcrun','--sdk','iphonesimulator','--show-sdk-version'],'swift-version':['xcrun','--sdk','iphonesimulator','swiftc','--version'],'runtimes':m.rtm.LIST};s.need(Path(py).is_absolute() and all(by[k]['argv']==a and by[k]['cwd'] is None for k,a in expected.items()),'exact actual build toolchain argv');s.need(text('xcode')==v.XCODE and v.developer_valid(dev) and text('sdk')==dev+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk' and text('sdk-version')=='27.3' and v.swift_valid(text('swift-version')),'actual build toolchain')
 status_rt,row=m.pure.checked_runtime(m.rtm,m.h.obj(raw('runtimes')));s.need(status_rt=='ready' and m.pure.model_supported(row),'actual build runtime')
 s.need(probe['argv']==m.metal.PROBE,'exact Metal probe')
 if extra:
  s.need(by['metal-install']['argv']==m.metal.INSTALL and by['metal-post-install']['argv']==m.metal.PROBE and m.metal.metal_status(by['metal-post-install']['rc'],raw('metal-post-install').decode('utf8','strict'),raw('metal-post-install','stderr').decode('utf8','strict'))=='ready','one exact missing Metal provision')
 gen=Path(by['generator-version']['argv'][0]);archive=Path(by['generator-fetch']['argv'][-1]);out=archive.parent
 s.need(archive.is_absolute() and archive.name=='xcodegen.zip' and gen==out/'xcodegen-dist/xcodegen/bin/xcodegen' and re.fullmatch(r'(?:Version: )?2\.46\.0',text('generator-version')),'actual pinned generator path/version')
 s.need(by['generator-fetch']['argv']==['/usr/bin/curl','--fail','--silent','--location','--proto','=https','--proto-redir','=https','--max-time','90','--max-filesize','60000000','https://github.com/yonaskolb/XcodeGen/releases/download/2.46.0/xcodegen.zip','-o',str(archive)] and by['generator-unzip']['argv']==['/usr/bin/ditto','-x','-k',str(archive),str(out/'xcodegen-dist')] and by['generator-version']['argv']==[str(gen),'--version'],'exact generator setup')
 s.need(by['metal-compile']['argv']==['xcrun','--sdk','iphonesimulator','metal','-c','-target','air64-apple-ios27.3-simulator',str(out/'probe.metal'),'-o',str(out/'probe.air')] and by['metal-link']['argv']==['xcrun','--sdk','iphonesimulator','metallib',str(out/'probe.air'),'-o',str(out/'probe.metallib')],'actual Metal compile/link')
 s.need(by['generate-app']['argv']==[str(gen),'generate','--spec','project.yml'] and by['generate-app']['cwd']==str(root) and by['build-app']['argv']==m.b.build_args(root,r['device']) and by['build-app']['cwd']==str(root),'one exact candidate build')
 for k,y in x['artifacts']['binaries'].items():s.need(text('arch-app-'+k)=='arm64' and by['arch-app-'+k]['argv']==['xcrun','lipo','-archs',str(derived/y['executable'])],'actual arm64 binary')
 return root,derived,out
def snap(m,row,prior,stage,audit=True,runner=True):
 s.need(set(row)=={'stage','device','deviceRoot','appExecutable','appContainer','appBinarySHA256','metadata','info','processBefore','processAfter','observed','audit','runner'} and row['stage']==stage,'exact actual snapshot')
 t.identity(row,m,prior);device=Path(row['deviceRoot']);exe=Path(row['appExecutable']);container=Path(row['appContainer']);uid=m.h.uid(row['device'])
 s.need(device.parts[-2:]==(uid,'data') and container.parent==device/'Containers/Data/Application','actual owned container path');m.h.uid(container.name);m.h.target_executable(device,exe)
 md=plistlib.loads(m.h.unblob(row['metadata'],1<<20));info=plistlib.loads(m.h.unblob(row['info'],256<<10))
 s.need(md.get('MCMMetadataIdentifier')==s.BUNDLE and info.get('CFBundleIdentifier')==s.BUNDLE and info.get('CFBundleExecutable')=='DuoReader','actual installed metadata')
 a,z=row['processBefore'],row['processAfter'];s.need(m.h.process_ids(a,device,exe)==m.h.process_ids(z,device,exe)==[] and a['end']<=z['start']<=z['end']<=m.h.num(row['observed']),'actual stopped observation')
 if audit: m.h.unblob(row['audit'],2<<20)
 else:s.need(row['audit'] is None,'fresh app raw audit absent')
 if runner:
  v=row['runner'];s.need(type(v) is dict and set(v)=={'container','executable','binary','plugin'},'actual runner snapshot')
  c=Path(v['container']);e=Path(v['executable']);s.need(c.parent==device/'Containers/Data/Application' and c!=container and e.parent.parent.parent==device/'Containers/Bundle/Application' and e.parts[-2:]==('DuoReaderUITests-Runner.app','DuoReaderUITests-Runner'),'actual owned runner paths');m.h.uid(c.name);m.h.uid(e.parent.parent.name)
 else:s.need(row['runner'] is None,'no prior runner')
def phase(m,r,prior,kind,root,out,device,name,bins):
 case=m.prep.CASES[0 if kind=='grant' else 1];s.need(r['kind']==kind and r['case']==case and r['complete'] is r['groupCleaned'] is True and r['rc']==0 and 'blocker' not in r,'actual selected XCTest success')
 cmd=t.case_command(m,root,out/kind,device,case);s.need(r['argv']==cmd and m.h.num(r['start'])<m.h.num(r['finish']),'actual exact XCTest invocation')
 raw=m.h.unblob(r['log'],2<<20);m.life.invocation(raw,case,device)
 by=commands(m,r['resultCommands'],['tests','summary'])
 for k in ('tests','summary'):
  s.need(by[k]['argv']==['xcrun','xcresulttool','get','test-results',k,'--path',str(out/kind/'Phone.xcresult')] and by[k]['stdout']==r[k],'actual exact xcresult command/raw')
 m.life.exact_tests(m.h.obj(m.h.unblob(r['tests'])),m.h.obj(m.h.unblob(r['summary'])),case,device,name,r['start'],r['finish'])
 row=r['closed'];snap(m,row,prior,kind+'-closed');s.need(r['finish']<=row['processBefore']['start'] and row['observed']<=by['tests']['start'],'closed raw audit captured before later query/launch')
 s.need(row['runner']['binary']==bins['runner']['binarySHA256'] and row['runner']['plugin']==bins['xctest']['binarySHA256'],'exact actual runner binary/plugin')
 raw_a=m.h.unblob(row['audit']).decode('utf8','strict');facts=m.evidence.phase(raw.decode('utf8','strict'),raw_a,kind)
 trans=r['transitions'];s.need(type(trans) is list and 1<=len(trans)<=8,'bounded actual app PID transitions')
 last=None;seen=[];past=r['start']
 for x in trans:
  ids=m.h.process_ids(x,Path(prior['deviceRoot']),Path(prior['appExecutable']));s.need(past<=x['start']<=x['end']<=r['finish'] and ids!=last,'actual process transition order');past=x['end'];last=ids
  if ids:seen.extend(ids)
 s.need(seen==[facts['pid']] and r['start']<=facts['first']<=facts['last']<=r['finish'],'actual observed app PID binds exact UI/audit chronology')
 return facts
def validate(repo,r,m=None):
 m=s.modules(repo) if m is None else m
 s.need(r['schema']=='D06-CURRENT-OS-REVOKE-STATE-1' and r['scope']=='actual-current-source-real-simulator-authorization-revoke-state-only' and r['productEvidence'] is False and r['recordingAttempted'] is False and r.get('visual')=='not-evaluated' and type(r['diagnosticCompleted']) is bool and 'actualOSRevocationTransaction' not in r,'strict state-only scope')
 if r['diagnosticCompleted'] is not True:
  return dict(classification='blocked-or-incomplete-no-current-OS-revocation-proof',actualOSRevocationTransaction=False,productEvidence=False)
 s.need(r['stage']=='complete' and 'blocker' not in r and r['cleanup']==m.h.STRICT,'actual strict owned cleanup')
 manifest=s.facts(repo,m);s.need(r['source']==manifest,'exact current selected source map');preflight(m,r['preCreate'])
 root,derived,out=build(m,r,manifest)
 uid=m.h.uid(r['device']);name=r['name'];s.need(name.startswith(s.PREFIX),'owned simulator name');m.h.uid(name.removeprefix(s.PREFIX))
 pf=r['lease'];before=m.h.inventory(m.h.unblob(pf['before']),m.collector);s.need(uid.lower() not in before and all(x['name']!=name for _,x in before.values()),'fresh simulator identity')
 for k,state in (('created','Shutdown'),('booted','Booted')):
  rt,row=m.h.inventory(m.h.unblob(pf[k]),m.collector)[uid.lower()];s.need(rt==m.h.RT and row['name']==name and row['deviceTypeIdentifier']==m.h.TYPE and row['state']==state and row['isAvailable'] is True,'exact owned simulator')
 s.need(pf['model']=='iPhone18,3' and pf['runtime']=='27.3' and s.BUNDLE not in m.h.unblob(pf['appsBefore']).decode('utf8','strict') and s.RUNNER not in m.h.unblob(pf['appsBefore']).decode('utf8','strict'),'fresh installed apps')
 s.need(uid.lower() not in m.h.inventory(m.h.unblob(r['finalInventory']),m.collector),'actual owned UUID absent after cleanup')
 prior=r['initial'];bins=r['app']['artifacts']['binaries'];s.need(prior['device']==uid and prior['deviceRoot']==row['dataPath'] and prior['appBinarySHA256']==bins['app']['binarySHA256'],'actual installed current executable SHA and owned boot root')
 snap(m,prior,prior,'initial',False,False)
 install=r['install'];s.need(install['argv']==[*m.h.SIM,'install',uid,str(derived/m.scope.APP)] and install['rc']==0 and install['start']<=install['end']<=prior['processBefore']['start'],'actual one installed app')
 g,d=r['grant'],r['deny'];gf=phase(m,g,prior,'grant',root,out,uid,name,bins);df=phase(m,d,prior,'deny',root,out,uid,name,bins)
 rev=r['revoke'];s.need(set(rev)=={'before','immediate','commands','after'},'exact owned revoke transaction fields');pre,now,post=rev['before'],rev['immediate'],rev['after'];snap(m,pre,prior,'pre-revoke');snap(m,now,prior,'immediate-revoke');snap(m,post,prior,'post-revoke')
 s.need(pre['audit']==now['audit']==post['audit']==g['closed']['audit'] and d['closed']['audit']!=g['closed']['audit'],'actual raw grant capture preserved before overwrite')
 by=commands(m,rev['commands'],['privacy-help','privacy-revoke']);help_ok=t.help_ok(m.h.unblob(by['privacy-help']['stdout']));s.need(help_ok and by['privacy-help']['argv']==t.HELP and by['privacy-revoke']['argv']==t.revoke_args(m,uid),'actual owned OS revoke only')
 s.need(prior['observed']<=g['start']<=gf['last']<=g['finish']<=g['closed']['observed']<=pre['processBefore']['start']<=pre['observed']<=by['privacy-help']['start']<=by['privacy-help']['end']<=now['processBefore']['start']<=now['observed']<=by['privacy-revoke']['start']<=by['privacy-revoke']['end']<=post['processBefore']['start']<=post['observed']<=d['start']<=df['first']<=df['last']<=d['finish'],'actual grant-stop/revoke/relaunch order')
 s.need(gf['firstObserver']!=df['firstObserver'],'actual fresh process observer after revoke')
 return dict(classification='actual-current-source-simulator-OS-revocation-state-only',actualOSRevocationTransaction=True,productEvidence=False,physicalDevice=False,visual='not-evaluated',actualProvider=False,actualPredelegateRace=False)
