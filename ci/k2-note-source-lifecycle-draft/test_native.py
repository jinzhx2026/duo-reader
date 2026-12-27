"""Synthetic exact source, actual disposable POSIX leaf mutation, full replay negatives."""
import copy,datetime as dt,json,os,plistlib,shlex,sys,tempfile,unittest,uuid
from pathlib import Path
import support as s,mutation,lifecycle as life,receipt as q
REPO=Path(sys.argv.pop(1)).resolve();COMMIT=s.git(REPO,'rev-parse','HEAD').decode().strip();RUN='123'
def uid():return str(uuid.uuid4()).upper()
def plist(v):return plistlib.dumps(v,sort_keys=True)
def synthetic(mods):
 pre,c,b,h,old,r,scope,v,metal,fl,audit,collector,hs=mods;m=s.facts(REPO,mods)
 device=uid();name=life.PREFIX+uid();dev=Path('/private/synthetic/Devices')/device/'data';container=dev/'Containers/Data/Application'/uid();exe=dev/'Containers/Bundle/Application'/uid()/'DuoReader.app/DuoReader';donorexe=dev/'Containers/Bundle/Application'/uid()/'OrbitCourier.app/OrbitCourier';runner=uid();directory='k2-note-source-'+uid()
 base=Path('/private/synthetic/builds');root=base/'app';derived=root/'build';droot=base/'donor'
 generated=dict(plists={n:scope.payload(plist(audit.EXPECTED[n])) for n in scope.GEN},pbx=scope.payload(b'INFOPLIST_FILE = Config/Reader.plist;\nINFOPLIST_FILE = Config/Share.plist;\n'))
 lists={}
 for target,names in scope.targets(m['app']).items():
  path=f'Build/Intermediates.noindex/DuoReader.build/Debug-iphonesimulator/{target}.build/Objects-normal/arm64/source.SwiftFileList';raw=('\n'.join(str(root/n) for n in names)+'\n').encode()
  lists[target]=dict(path=path,raw=scope.payload(raw),required=len(names),actualRecords=len(names),matchingSHA256=[s.sha(raw)])
 bins={k:dict(executable=bundle+'/'+x,info=scope.payload(plist(dict(CFBundleIdentifier=bid,CFBundleExecutable=x))),binarySHA256=s.sha(k.encode()),binaryBytes=123) for k,(bundle,bid,x) in scope.BUNDLES.items()}
 plan=dict(TestConfigurations=[dict(TestTargets=[dict(TestHostPath='__TESTROOT__/Debug-iphonesimulator/DuoReaderUITests-Runner.app',UITargetAppPath='__TESTROOT__/Debug-iphonesimulator/DuoReader.app',TestBundlePath='__TESTHOST__/PlugIns/DuoReaderUITests.xctest')])])
 app=dict(root=str(root),derived=str(derived),generated=generated,filelists=lists,artifacts=dict(planPath=scope.PLAN,plan=scope.payload(plist(plan)),binaries=bins))
 donor=dict(root=str(droot),app=str(droot/'build/Build/Products/Debug-iphonesimulator/OrbitCourier.app'),info=scope.payload(plist(dict(CFBundleIdentifier=s.DONOR,CFBundleExecutable='OrbitCourier'))),binarySHA256=s.sha(s.DONOR.encode()))
 def tool(label,argv,raw=b'',cwd=None):return dict(label=label,argv=argv,cwd=cwd,rc=0,stdout=old.stream(raw),stderr=old.stream(b''))
 logs=[tool('xcode',['xcodebuild','-version'],(v.XCODE+'\n').encode()),tool('developer',['/usr/bin/python3','-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER],(v.DEVELOPER_RC+'\n').encode()),tool('sdk',['xcrun','--sdk','iphonesimulator','--show-sdk-path'],(v.DEVELOPER_RC+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk\n').encode()),tool('sdk-version',['xcrun','--sdk','iphonesimulator','--show-sdk-version'],b'27.3\n'),tool('swift-version',['xcrun','--sdk','iphonesimulator','swiftc','--version'],b'Apple Swift version synthetic\nTarget: arm64-apple-macosx27.3\n'),tool('runtimes',[*h.SIM,'list','runtimes','-j'],b.canon({'runtimes':[dict(identifier=h.RT,isAvailable=True,version='27.3',buildversion='24C64')]})),tool('metal-probe',metal.PROBE,b'Apple metal version 1.0\n')]
 out=Path('/private/synthetic/out');gen=out/'xcodegen-dist/xcodegen/bin/xcodegen'
 logs += [tool('metal-compile',['xcrun','--sdk','iphonesimulator','metal','-c','-target','air64-apple-ios27.3-simulator',str(out/'probe.metal'),'-o',str(out/'probe.air')]),tool('metal-link',['xcrun','--sdk','iphonesimulator','metallib',str(out/'probe.air'),'-o',str(out/'probe.metallib')]),tool('generator-fetch',['/usr/bin/curl','--fail','--silent','--location','--proto','=https','--proto-redir','=https','--max-time','90','--max-filesize','60000000','https://github.com/yonaskolb/XcodeGen/releases/download/2.46.0/xcodegen.zip','-o',str(out/'xcodegen.zip')]),tool('generator-unzip',['/usr/bin/ditto','-x','-k',str(out/'xcodegen.zip'),str(out/'xcodegen-dist')]),tool('generator-version',[str(gen),'--version'],b'Version: 2.46.0\n'),tool('generate-app',[str(gen),'generate','--spec','project.yml'],cwd=str(root)),tool('build-app',b.build_args(root,device),cwd=str(root))]
 logs += [tool('arch-app-'+k,['xcrun','lipo','-archs',str(derived/bins[k]['executable'])],b'arm64\n') for k in ('app','share','runner','xctest')]
 logs += [tool('generate-donor',[str(gen),'generate','--spec','project.yml'],cwd=str(droot)),tool('build-donor',b.build_args(droot,device,True),cwd=str(droot)),tool('arch-donor',['xcrun','lipo','-archs',str(Path(donor['app'])/'OrbitCourier')],b'arm64\n')]
 cat=b.canon(dict(volumes=[dict(id=c.DIGEST,title='OrbitHarbor',file=c.FILE,source=None)],removed=[]));record=b.canon(dict(paragraphCount=2,page=1,visited=[1],annotations={'1':dict(text=c.NOTE,quote=c.QUOTE,capturedRevision=c.REV,important=False)}))
 def state(raw,read=True):return h.encode_state(dict(catalog=cat,prefs=plist({c.KEY:record,c.KEY+'.paragraph':1} if read else {}),originals={c.FILE:raw} if raw is not None else {}))
 paths={str(exe):s.BUNDLE,str(donorexe):s.DONOR};rev={v:k for k,v in paths.items()}
 def ps(t,ids):return dict(command=h.PS,rc=0,start=t,end=t+.01,ownedRows=[dict(pid=i,executable=str(exe)) for i in ids])
 rows=[];markers=[]
 for i,stage in enumerate(c.STAGES):
  t=1010+i*10;n=uid();ids=[] if i==0 else [321];before=after=None
  if i==1:before=after=state(c.TXT,False)
  elif stage in c.MUTATIONS:before,after=[state(x) for x in c.MUTATIONS[stage]]
  elif stage in c.EXPECTED:before=after=state(c.EXPECTED[stage])
  observed=[dict(zip(('bundle','event','file','digest','time'),(*e,1002+j))) for j,e in enumerate(c.CALLBACKS[:2 if i==0 else 3])]
  cb=b.canon([dict(eventMessage='K2NOTE|'+x['event']+'|'+x['file']+'|'+x['digest'],processImagePath=rev[x['bundle']],timestamp=dt.datetime.fromtimestamp(x['time'],dt.timezone.utc).isoformat()) for x in observed])
  rows.append(dict(stage=stage,device=device,appContainer=str(container),appExecutable=str(exe),appBinarySHA256=bins['app']['binarySHA256'],appDataMetadata=h.blob(plist({'MCMMetadataIdentifier':s.BUNDLE})),runnerBinarySHA256=bins['runner']['binarySHA256'],runnerPluginSHA256=bins['xctest']['binarySHA256'],directory=directory,runnerContainer=runner,request=h.blob(b.canon(dict(name=stage,nonce=n,time=str(t)))),mtime=t,ack=h.blob(n.encode()),ackAt=t+1,processBefore=ps(t+.1,ids),processAfter=ps(t+.2,ids),processFinal=ps(t+.3,ids),before=before,after=after,callbacks=h.blob(cb),normalizedCallbacks=observed))
  markers.append(f'K2NOTE {stage} {t+1.1}\n')
 def inv(st=None):return h.blob(b.canon({'devices':{h.RT:[] if st is None else [dict(udid=device,name=name,deviceTypeIdentifier=h.TYPE,state=st,isAvailable=True,dataPath=str(dev))]}}))
 def install(path,t):return dict(argv=[*h.SIM,'install',device,path],rc=0,start=t,end=t+1)
 klass,method=s.CASE.split('/')[1:];cmd=life.command(root,out/'case',device,scope,h)
 log=shlex.join(cmd)+"\nTest Case '-[DuoReaderUITests."+klass+" "+method+"]' started.\n"+''.join(markers)+"Test Case '-[DuoReaderUITests."+klass+" "+method+"]' passed.\n"
 start=1001;finish=1100;counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
 summary=dict(result='Passed',totalTestCount=1,startTime=start,finishTime=finish,**counts,devicesAndConfigurations=[dict(**counts,device=dict(deviceId=device,deviceName=name,architecture='arm64',osBuildNumber='24C64',osVersion='27.3',platform='iOS Simulator',modelName='iPhone 17'))])
 tree=dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[dict(nodeType='Test Case',nodeIdentifier=s.CASE.split('/',1)[1],result='Passed')])])
 return dict(schema=life.SCHEMA,scope=life.SCOPE,run=RUN,commit=COMMIT,productEvidence=False,recordingAttempted=False,visual='not-evaluated',diagnosticCompleted=True,source=m,app=app,donor=donor,buildLog=logs,device=device,name=name,preflight=dict(before=inv(),created=inv('Shutdown'),booted=inv('Booted'),appsBefore=h.blob(b'{}'),model='iPhone18,3',runtime='27.3'),donorInstall=install(donor['app'],990),appInstall=install(str(derived/scope.APP),992),since=1000,start=start,finish=finish,deviceRoot=str(dev),container=str(container),executable=str(exe),callbackProcesses=paths,rows=rows,xctest=h.blob(log.encode()),tree=h.blob(b.canon(tree)),summary=h.blob(b.canon(summary)),cleanup=h.STRICT,testGroupCleaned=True,finalInventory=inv())
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.mods=s.modules(REPO)
 def test_exact_single_source(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td).resolve()/'build';m=s.stage(REPO,root,self.mods)
   self.assertEqual(len(m['app']),123);self.assertEqual(len(m['donor']),2)
   self.assertEqual({k:len(v) for k,v in self.mods[6].targets(m['app']).items()},{'DuoReader':73,'BookShare':2,'DuoReaderUITests':17})
 def test_actual_disposable_leaf_and_unsafe_negatives(self):
  c=self.mods[1]
  with tempfile.TemporaryDirectory() as td:
   root=Path(td).resolve();folder=root/'Library/Application Support/Collection';folder.mkdir(parents=True);leaf=folder/c.FILE;sentinel=folder/'unrelated';sentinel.write_bytes(b'keep')
   leaf.write_bytes(c.TXT);calls=[]
   for stage,(old,new) in c.MUTATIONS.items():
    self.assertEqual(mutation.perform(root,c,stage,old,lambda:calls.append(stage)),new)
    self.assertEqual(leaf.read_bytes() if leaf.exists() else None,new);self.assertEqual(sentinel.read_bytes(),b'keep')
   self.assertEqual(len(calls),3)
   leaf.unlink();leaf.symlink_to(sentinel)
   with self.assertRaises(ValueError):mutation.perform(root,c,'replace-background',c.TXT,lambda:None)
   self.assertTrue(leaf.is_symlink());self.assertEqual(sentinel.read_bytes(),b'keep')
   leaf.unlink();leaf.mkdir();(leaf/'child').write_bytes(b'keep')
   with self.assertRaises(ValueError):mutation.perform(root,c,'replace-background',c.TXT,lambda:None)
   self.assertEqual((leaf/'child').read_bytes(),b'keep');(leaf/'child').unlink();leaf.rmdir()
   leaf.write_bytes(c.ALT);alias=folder/'hardlink';os.link(leaf,alias)
   with self.assertRaises(ValueError):mutation.perform(root,c,'remove-background',c.ALT,lambda:None)
   self.assertEqual(alias.read_bytes(),c.ALT);alias.unlink()
   with self.assertRaises(ValueError):mutation.perform(root,c,'replace-background',c.TXT,lambda:None)
   with self.assertRaises(ValueError):mutation.perform(root,c,'restore-background',None,lambda:None)
   self.assertEqual(leaf.read_bytes(),c.ALT)
 def test_full_synthetic_replay_and_negative_boundaries(self):
  b,h=self.mods[2:4];report=synthetic(self.mods);r=q.parse(b.canon(report),RUN,COMMIT,REPO)
  self.assertEqual(r['classification'],'actual-native-mounted-note-source-structural-state-only')
  for fault in ('container','pid','source','plugin','callback','nonce','cleanup','extra-stage','restore','record','scope','marker'):
   x=copy.deepcopy(report)
   if fault=='container':x['container']=str(Path(x['container']).parent/uid())
   if fault=='pid':x['rows'][3]['processAfter']['ownedRows'][0]['pid']=999
   if fault=='source':x['source']['app']['DuoReader/StarAtlas.swift']='0'*64
   if fault=='plugin':x['rows'][4]['runnerPluginSHA256']='0'*64
   if fault=='callback':x['rows'][5]['callbacks']=h.blob(b'[]')
   if fault=='nonce':x['rows'][3]['ack']=x['rows'][2]['ack']
   if fault=='cleanup':x['cleanup']['cleanupConfirmed']=False
   if fault=='extra-stage':x['rows'].append(x['rows'][-1])
   if fault=='restore':x['rows'][7]['after']['originals']={}
   if fault=='record':x['rows'][6]['before']['prefs']=h.blob(plist({}))
   if fault=='scope':x['productEvidence']=True
   if fault=='marker':x['xctest']=h.blob(h.unblob(x['xctest']).replace(b'changed-mounted',b'changed-fake'))
   with self.subTest(fault=fault),self.assertRaises((ValueError,KeyError)):q.parse(b.canon(x),RUN,COMMIT,REPO)
if __name__=='__main__':unittest.main()
