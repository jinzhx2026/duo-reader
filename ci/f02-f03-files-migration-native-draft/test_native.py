"""Exact source stage and synthetic structural replay only, never native or age."""
import copy,datetime as dt,json,plistlib,runpy,sys,tempfile,unittest,uuid,zipfile
from pathlib import Path
import bridge as h,build as b,lifecycle as l,replay as r,receipt as q
REPO=Path(sys.argv.pop(1)).resolve();COMMIT=b.git(REPO,'rev-parse','HEAD').decode().strip();RUN='123'
def uid():return str(uuid.uuid4()).upper()
def plist(v):return plistlib.dumps(v,sort_keys=True)
def fixture():
 argv=sys.argv[:]
 try:
  sys.argv=['test_contract.py',str(REPO)]
  prior=sys.path[:];sys.path.insert(0,str(REPO/b.SOURCE))
  try:m=runpy.run_path(str(REPO/b.SOURCE/'test_contract.py'),run_name='synthetic_contract_inputs')
  finally:sys.path[:]=prior
  return m['fixture']()
 finally:sys.argv[:]=argv
def ps(exe,t,ids):return dict(command=h.PS,rc=0,start=t,end=t+.01,ownedRows=[dict(pid=p,executable=exe) for p in ids])
def tool(label,argv=None,raw=b'',rc=0,err=b'',cwd=None):return dict(label=label,argv=argv or [label],cwd=cwd,rc=rc,stdout=l.stream(raw),stderr=l.stream(err))
def make(mods):
 pre,c,scope,v,metal,fl,audit,collector,host=mods
 values,snap,req,events,expected=fixture();manifest=b.facts(REPO,mods);device=expected['device'];name=h.PREFIX+uid()
 dev=Path('/private/synthetic/Devices')/device/'data';container=dev/'Containers/Data/Application'/uid()
 def exe(tail):return str(dev/'Containers/Bundle/Application'/uid()/tail)
 oldexe=exe('DuoReader.app/DuoReader');newexe=exe('DuoReader.app/DuoReader')
 paths={oldexe:b.BUNDLE,exe('OrbitCourier.app/OrbitCourier'):b.DONORS[0],exe('OrbitCourier.app/OrbitCourier'):b.DONORS[1]}
 for x in snap:x['container']=str(container)
 oldhash,newhash=expected['legacyBinarySHA256'],expected['candidateBinarySHA256']
 builds={};donors={};base=Path('/private/synthetic/builds')
 for phase,binary in (('legacy',oldhash),('candidate',newhash)):
  root=base/phase;derived=root/'build'
  generated=dict(plists={n:scope.payload(plist(audit.EXPECTED[n])) for n in scope.GEN},pbx=scope.payload(b'INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = Config/Share.plist;\n'))
  lists={}
  for target,names in scope.targets(manifest[phase]).items():
   path=f'Build/Intermediates.noindex/DuoReader.build/Debug-iphonesimulator/{target}.build/Objects-normal/arm64/source.SwiftFileList'
   raw=('\n'.join(str(root/n) for n in names)+'\n').encode()
   lists[target]=dict(path=path,raw=scope.payload(raw),required=len(names),actualRecords=len(names),matchingSHA256=[b.sha(raw)])
  bins={}
  for k,(bundle,bid,executable) in scope.BUNDLES.items():
   bins[k]=dict(executable=bundle+'/'+executable,info=scope.payload(plist(dict(CFBundleIdentifier=bid,CFBundleExecutable=executable))),binarySHA256=binary if k=='app' else b.sha((phase+k).encode()),binaryBytes=123)
  plan=dict(TestConfigurations=[dict(TestTargets=[dict(TestHostPath='__TESTROOT__/Debug-iphonesimulator/DuoReaderUITests-Runner.app',UITargetAppPath='__TESTROOT__/Debug-iphonesimulator/DuoReader.app',TestBundlePath='__TESTHOST__/PlugIns/DuoReaderUITests.xctest')])])
  art=dict(planPath=scope.PLAN,plan=scope.payload(plist(plan)),binaries=bins)
  builds[phase]=dict(root=str(root),derived=str(derived),generated=generated,filelists=lists,artifacts=art)
 for key,bundle in zip(('txt','epub'),b.DONORS):
  root=base/'donors'/key;donors[bundle]=dict(root=str(root),app=str(root/'build/Build/Products/Debug-iphonesimulator/OrbitCourier.app'),info=scope.payload(plist(dict(CFBundleIdentifier=bundle,CFBundleExecutable='OrbitCourier'))),binarySHA256=b.sha(bundle.encode()))
 logs=[tool('xcode',raw=(v.XCODE+'\n').encode()),tool('developer',raw=(v.DEVELOPER_RC+'\n').encode()),tool('sdk',raw=(v.DEVELOPER_RC+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk\n').encode()),tool('sdk-version',raw=b'27.3\n'),tool('swift-version',raw=b'Apple Swift version synthetic\nTarget: arm64-apple-macosx27.3\n'),tool('runtimes',raw=b.canon({'runtimes':[dict(identifier=h.RT,isAvailable=True,version='27.3',buildversion='24C64')]})),tool('metal-probe',metal.PROBE,raw=b'Apple metal version 1.0\n')]
 out=Path('/private/synthetic/out');gen=out/'xcodegen-dist/xcodegen/bin/xcodegen'
 logs += [tool('metal-compile',['xcrun','--sdk','iphonesimulator','metal','-c','-target','air64-apple-ios27.3-simulator',str(out/'probe.metal'),'-o',str(out/'probe.air')]),tool('metal-link',['xcrun','--sdk','iphonesimulator','metallib',str(out/'probe.air'),'-o',str(out/'probe.metallib')]),tool('generator-fetch',['/usr/bin/curl','--fail','--silent','--location','--proto','=https','--proto-redir','=https','--max-time','90','--max-filesize','60000000','https://github.com/yonaskolb/XcodeGen/releases/download/2.46.0/xcodegen.zip','-o',str(out/'xcodegen.zip')]),tool('generator-unzip',['/usr/bin/ditto','-x','-k',str(out/'xcodegen.zip'),str(out/'xcodegen-dist')]),tool('generator-version',[str(gen),'--version'],raw=b'Version: 2.46.0\n')]
 for phase in b.CASES:
  root=Path(builds[phase]['root']);logs += [tool('generate-'+phase,[str(gen),'generate','--spec','project.yml'],cwd=str(root)),tool('build-'+phase,b.build_args(root,device),cwd=str(root))]+[tool('arch-'+phase+'-'+k,['xcrun','lipo','-archs',str(Path(builds[phase]['derived'])/builds[phase]['artifacts']['binaries'][k]['executable'])],raw=b'arm64\n') for k in ('app','share','runner','xctest')]
 for key,bundle in zip(('txt','epub'),b.DONORS):
  root=Path(donors[bundle]['root']);logs += [tool('generate-donor-'+key,[str(gen),'generate','--spec','project.yml'],cwd=str(root)),tool('build-donor-'+key,b.build_args(root,device,True),cwd=str(root)),tool('arch-donor-'+key,['xcrun','lipo','-archs',str(Path(donors[bundle]['app'])/'OrbitCourier')],raw=b'arm64\n')]
 def callbacks(n):
  rev={v:k for k,v in paths.items()}
  return h.blob(b.canon([dict(eventMessage='F23M|'+x['event']+'|'+x['file']+'|'+x['digest'],processImagePath=rev[x['bundle']],timestamp=dt.datetime.fromtimestamp(x['time'],dt.timezone.utc).isoformat()) for x in events[:n]]))
 def state_snapshot(x):return {k:x[k] for k in ('catalog','prefs','originals','database','sidecars')}
 phases=[]
 for phase,requests,executable,pids,start,finish,launches in [('legacy',req[:5],oldexe,[111],1001,1051.5,[1022.5]),('candidate',req[5:],newexe,[222,333],1054.5,1071.5,[1055,1065])]:
  rows=[];runner=uid()
  for j,request in enumerate(requests):
   stage=request['name'];t=float(request['time']);closed=stage.endswith('-closed');export=stage.endswith('-export-confirmed')
   if export:state=None
   elif closed:state=state_snapshot(snap[0 if phase=='legacy' else j+2])
   else:
    n=1 if stage.startswith('txt') else 2
    catalog=json.loads(snap[0]['catalog']);catalog['volumes']=catalog['volumes'][:n]
    state=dict(catalog=b.canon(catalog),prefs=b'',originals={c.sha(raw)+ext:raw for raw,_,ext,_ in values[:n]})
   ids=[] if closed or export else pids[:1]
   count={'txt-export-confirmed':2,'epub-export-confirmed':4,'txt-import-returned':5,'epub-import-returned':6}.get(stage,6)
   actual_req={k:request[k] for k in ('phase','name','nonce','time')}
   rows.append(dict(phase=phase,stage=stage,device=device,appContainer=str(container),appExecutable=executable,appBinarySHA256=oldhash if phase=='legacy' else newhash,appDataMetadata=h.blob(plist({'MCMMetadataIdentifier':b.BUNDLE})),runnerBinarySHA256=builds[phase]['artifacts']['binaries']['runner']['binarySHA256'],runnerPluginSHA256=builds[phase]['artifacts']['binaries']['xctest']['binarySHA256'],directory=request['directory'],runnerContainer=runner,request=h.blob(b.canon(actual_req)),mtime=t,observedAt=t+.3,ack=h.blob(request['nonce'].encode()),ackAt=t+1,processBefore=ps(executable,t+.1,ids),processAfter=ps(executable,t+.2,ids),processFinal=ps(executable,t+.4,ids),state=None if state is None else h.encode_state(state),callbacks=callbacks(count)))
  transitions=[ps(executable,1002,[]),ps(executable,1022,[111]),ps(executable,1049,[])] if phase=='legacy' else [ps(executable,1054.6,[]),ps(executable,1055.2,[222]),ps(executable,1059.9,[]),ps(executable,1065.2,[333]),ps(executable,1069.9,[])]
  case=b.CASES[phase];klass,method=case.split('/')[1:];cmd=b.test_command(Path(builds[phase]['root']),Path('/private/synthetic')/phase,phase,device,scope)
  import shlex
  log=shlex.join(cmd)+"\nTest Case '-[DuoReaderUITests."+klass+" "+method+"]' started.\n"+''.join(f'F23M {phase} normal-launch-{i+1} {t}\n' for i,t in enumerate(launches))+"Test Case '-[DuoReaderUITests."+klass+" "+method+"]' passed.\n"
  counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
  summary=dict(result='Passed',totalTestCount=1,startTime=start,finishTime=finish,**counts,devicesAndConfigurations=[dict(**counts,device=dict(deviceId=device,deviceName=name,architecture='arm64',osBuildNumber='24C64',osVersion='27.3',platform='iOS Simulator',modelName='iPhone 17'))])
  tree=dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[dict(nodeType='Test Case',nodeIdentifier=case.split('/',1)[1],result='Passed')])])
  phases.append(dict(phase=phase,case=case,complete=True,testGroupCleaned=True,start=start,finish=finish,rows=rows,transitions=transitions,launches=launches,xctest=h.blob(log.encode()),summary=h.blob(b.canon(summary)),tree=h.blob(b.canon(tree))))
 def inventory(state=None):
  rows=[] if state is None else [dict(udid=device,name=name,deviceTypeIdentifier=h.TYPE,state=state,isAvailable=True,dataPath=str(dev))]
  return h.blob(b.canon({'devices':{h.RT:rows}}))
 def install(path,start,end):return dict(argv=[*h.SIM,'install',device,path],rc=0,start=start,end=end)
 def closed(stage,executable,t,data):return dict(stage=stage,device=device,appContainer=str(container),appExecutable=executable,appBinarySHA256=oldhash if executable==oldexe else newhash,appDataMetadata=h.blob(plist({'MCMMetadataIdentifier':b.BUNDLE})),observedAt=t+.2,processBefore=ps(executable,t,[]),processAfter=ps(executable,t+.1,[]),state=h.encode_state(state_snapshot(data)))
 return dict(schema=l.SCHEMA,run=RUN,commit=COMMIT,scope=l.SCOPE,productEvidence=False,recordingAttempted=False,visual='not-evaluated',diagnosticCompleted=True,buildLog=logs,source=manifest,builds=builds,donors=donors,device=device,name=name,preflight=dict(before=inventory(),created=inventory('Shutdown'),booted=inventory('Booted'),appsBefore=h.blob(b'{}'),model='iPhone18,3',runtime='27.3'),donorInstalls={k:install(x['app'],990,991) for k,x in donors.items()},legacyInstall=install(builds['legacy']['derived']+'/'+scope.APP,992,993),start=1000,deviceRoot=str(dev),container=str(container),legacyExecutable=oldexe,candidateExecutable=newexe,callbackProcesses=paths,phases=phases,legacyPostTest=closed('legacy-post-test-closed',oldexe,1051.6,snap[0]),candidateInstall=install(builds['candidate']['derived']+'/'+scope.APP,1052,1053),installed=closed('installed-before-launch',newexe,1053.8,snap[1]),finish=1072,cleanup=h.STRICT,finalInventory=inventory())
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.mods=b.modules(REPO)
 def test_exact_dual_source_prepare(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve()/'build';m=b.prepare(REPO,root,self.mods)
   self.assertEqual({n for n in m['legacy'] if m['legacy'][n]!=m['candidate'][n]},set(self.mods[0].NEW_SOURCE))
   self.assertEqual(len(m['legacy']),123);self.assertEqual(len(m['donors']),5)
   b.donor_guard(root,m,self.mods[2])
 def test_synthetic_complete_and_negatives(self):
  report=make(self.mods);result=q.parse(b.canon(report),RUN,COMMIT,REPO)
  self.assertEqual(result['classification'],'actual-native-files-migration-structural-state-only')
  self.assertEqual([x['witnesses'] for x in result['sourceMigration']],[0,0,2,2])
  for what in ('container','cleanup','process','reuse-pid','runner','ack','callback','install','source','native','list','sidecar','record'):
   x=copy.deepcopy(report)
   if what=='container':x['container']=str(Path(x['container']).parent/uid())
   if what=='cleanup':x['cleanup']['cleanupConfirmed']=False
   if what=='process':x['phases'][1]['rows'][0]['processFinal']['ownedRows']=[dict(pid=222,executable=x['candidateExecutable'])]
   if what=='reuse-pid':x['phases'][1]['transitions'][3]['ownedRows'][0]['pid']=222
   if what=='runner':x['phases'][1]['rows'][0]['runnerPluginSHA256']='0'*64
   if what=='ack':x['phases'][0]['rows'][1]['ack']=h.blob(uid().encode())
   if what=='callback':x['phases'][0]['rows'][0]['callbacks']=h.blob(b'[]')
   if what=='install':x['candidateInstall']['argv'][2]='uninstall'
   if what=='source':x['source']['candidate']['DuoReader/PassageIndex.swift']='0'*64
   if what=='native':x['productEvidence']=True
   if what=='list':
    row=x['builds']['candidate']['filelists']['DuoReader'];raw=self.mods[2].unpayload(row['raw']).replace(b'PassageIndex.swift',b'PassageIndex.swift.disabled');row['raw']=self.mods[2].payload(raw);row['matchingSHA256']=[b.sha(raw)]
   if what=='sidecar':x['phases'][1]['rows'][0]['state']['sidecars']=['index.sqlite-wal']
   if what=='record':
    row=x['phases'][1]['rows'][1]['state'];prefs=plistlib.loads(h.unblob(row['prefs']));prefs['library.personalShelf.v1']=b'changed';row['prefs']=h.blob(plist(prefs))
   with self.subTest(what=what),self.assertRaises((ValueError,KeyError)):q.parse(b.canon(x),RUN,COMMIT,REPO)
 def test_actual_fresh_pref_branch(self):
  # Evaluate the actual diagnostic guard with an existing Preferences file;
  # this hits its previously untested plistlib branch, without a simulator.
  import ast,types
  tree=ast.parse(Path(l.__file__).read_text());fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='diagnostic')
  hits=[x for x in ast.walk(fn) if isinstance(x,ast.Expr) and isinstance(x.value,ast.Call) and any(isinstance(a,ast.Constant) and a.value=='fresh no product source/cache/owned keys' for a in x.value.args)]
  self.assertEqual(len(hits),1);guard=compile(ast.Module(body=hits,type_ignores=[]),l.__file__,'exec')
  with tempfile.TemporaryDirectory() as folder:
   container=Path(folder);col=container/'Collection';pref=container/'Preferences.plist'
   host=types.SimpleNamespace(safe=lambda path,limit,root:path.read_bytes())
   env=dict(col=col,pref=pref,container=container,host=host)
   pref.write_bytes(plist({'ordinary':True}));exec(guard,l.__dict__,env)
   pref.write_bytes(plist({'owned.synthetic':True}))
   with self.assertRaises(ValueError):exec(guard,l.__dict__,env)
   pref.unlink();exec(guard,l.__dict__,env)
 def test_process_and_blocked(self):
  d=Path('/private/synthetic/Devices')/uid()/'data';exe=d/'Containers/Bundle/Application'/uid()/'DuoReader.app/DuoReader'
  self.assertEqual(h.filtered_processes(('  8 '+str(exe)+'\n  9 /unrelated\n').encode(),d,exe),[dict(pid=8,executable=str(exe))])
  other=d/'Containers/Bundle/Application'/uid()/'DuoReader.app/DuoReader'
  with self.assertRaises(ValueError):h.filtered_processes(('  8 '+str(other)+'\n').encode(),d,exe)
  r0=dict(schema=l.SCHEMA,run=RUN,commit=COMMIT,scope=l.SCOPE,productEvidence=False,recordingAttempted=False,visual='not-evaluated',diagnosticCompleted=False,blocker='ValueError')
  self.assertEqual(q.parse(b.canon(r0),RUN,COMMIT,REPO)['classification'],'blocked-or-incomplete-no-migration-state-proof')
 def test_sole_cipher_member_no_actual_age(self):
  import types
  raw=b.exact(REPO,q.OLD,q.SHA);m=types.ModuleType('synthetic_zip_receiver');m.__file__=str(REPO/q.OLD)
  prior=sys.modules.get(m.__name__);sys.modules[m.__name__]=m
  try:exec(compile(raw,m.__file__,'exec'),m.__dict__)
  finally:
   if prior is None:sys.modules.pop(m.__name__,None)
   else:sys.modules[m.__name__]=prior
  cipher=m.AGE_HEADER+b'synthetic-only'
  with tempfile.TemporaryDirectory() as t:
   path=Path(t)/'receipt.zip'
   with zipfile.ZipFile(path,'w') as z:z.writestr('diagnostics.age',cipher)
   with tempfile.TemporaryFile() as f:m.zip_cipher(path,b.sha(path.read_bytes()),b.sha(cipher),f)
   with tempfile.TemporaryFile() as f,self.assertRaises(ValueError):m.zip_cipher(path,'0'*64,b.sha(cipher),f)
   with zipfile.ZipFile(path,'a') as z:z.writestr('extra',b'forbidden')
   with tempfile.TemporaryFile() as f,self.assertRaises(ValueError):m.zip_cipher(path,b.sha(path.read_bytes()),b.sha(cipher),f)
if __name__=='__main__':unittest.main()
