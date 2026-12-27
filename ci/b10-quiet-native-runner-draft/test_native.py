"""Synthetic source and exact diagnostic replay only."""
import copy,json,plistlib,shlex,sys,tempfile,unittest,uuid
from pathlib import Path
import prepare as p,lifecycle as l,state_replay as sr,receipt
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.ref=p.git(REPO,'rev-parse','HEAD').decode().strip();cls.b,cls.life,cls.qb,cls.qa,cls.v,cls.g,cls.h,cls.e,cls.gen,cls.fl,cls.bh=l.modules(REPO,cls.ref);cls.rows,cls.manifest=p.render(REPO,cls.ref)
  audit=cls.gen.load_audit(REPO);cls.generated=dict(plists={n:cls.b.blob(audit.canonical(v)) for n,v in audit.EXPECTED.items()},pbx=cls.b.blob(b'INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = Config/Share.plist;'))
  cls.root='/private/b10-build';summary={};targets={}
  for target,prefix in cls.fl.TARGETS:
   wanted=[cls.root+'/'+n for n in cls.manifest['changed'] if n.startswith(prefix)];raw=('\n'.join(sorted(wanted))+'\n').encode();d=p.sha(raw);summary[target]=dict(required=len(wanted),matchingFileSHA256=[d]);targets[target]={d:cls.b.blob(raw)}
  cls.files=dict(buildRoot=cls.root,summary=summary,targets=targets)
 def report(self):
  b=self.b;u=str(uuid.UUID(int=1)).upper();name=l.PREFIX+str(uuid.UUID(int=2));app=str(uuid.UUID(int=3));runner=str(uuid.UUID(int=4));session='b10-cover-'+str(uuid.UUID(int=5));device='/private/Devices/'+u+'/data';start=1;finish=70
  pins=dict(apps={l.BUNDLE:'a'*64,l.RUNNER:'b'*64},pluginSHA256='c'*64,planSHA256='d'*64,shareSHA256='e'*64);installed={k:pins[k] for k in ('apps','pluginSHA256','shareSHA256')}
  opening=[(2,'reading')];normal=list(zip(range(12,21),self.qb.tags(False)));quiet=list(zip(range(42,51),self.qb.tags(True)));pre=[opening,opening+normal,opening+normal,opening+normal,opening+normal+quiet,opening+normal+quiet];snapshots=[]
  for i,((arm,stage),t) in enumerate(zip(self.qb.ORDER,[10,22,30,40,52,60])):
   data=plistlib.dumps({'desk.quiet':i>=2,'reader.sample.mist':json.dumps({'page':1,'visited':[0,1]}).encode()});ledger='\n'.join(f'7\t{e}\t{e}\t{tag}' for e,tag in pre[i]).encode()
   snapshots.append(sr.pack(dict(arm=arm,stage=stage,udid=u,appContainer=app,runnerContainer=runner,session=session,requestEpoch=t,readStart=t+.1,readEnd=t+.2,ackStart=t+.3,ackEnd=t+.4,requestMtime=t,request=str(t).encode(),ack=str(t).encode(),ledger=ledger,plist=data,installed=installed)))
  plan=self.root+'/build/Build/Products/DuoReader_iphonesimulator27.3-arm64.xctestrun';cmd=['xcodebuild','test-without-building','-xctestrun',plan,'-destination','platform=iOS Simulator,id='+u,'-parallel-testing-enabled','NO','-resultBundlePath','/private/b10-out/Phone.xcresult','-only-testing:'+p.CASE]
  klass,method=p.CASE.split('/')[1:];case_name=f'-[DuoReaderUITests.{klass} {method}]'
  log=(shlex.join(cmd)+f"\nTest Case '{case_name}' started.\nB10_QUIET 关闭 8\nB10_ARM normal start 10\nB10_TAP_CLOSE normal 11\nB10_ARM normal returned 22\nB10_QUIET 开启 25\nB10_ARM normal reopened 30\nB10_ARM quiet start 40\nB10_TAP_CLOSE quiet 41\nB10_ARM quiet returned 52\nB10_ARM quiet reopened 60\nTest Case '{case_name}' passed (60 seconds).\n")
  counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0);summary=dict(result='Passed',totalTestCount=1,startTime=start+1,finishTime=finish-1,devicesAndConfigurations=[dict(counts,device=dict(deviceId=u,deviceName=name,architecture='arm64',osBuildNumber='24C64',osVersion='27.3',platform='iOS Simulator',modelName='iPhone'))],**counts)
  tree=dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[dict(nodeType='Test Case',nodeIdentifier=p.CASE.split('/',1)[1]+'()',result='Passed')])])
  def inv(state):return b.blob(b.canon({'devices':{b.RT:[dict(udid=u,name=name,deviceTypeIdentifier=b.TYPE,state=state,isAvailable=True,dataPath=device)] if state else []}}))
  mapping='(1) LCD:\n Screen Type: Integrated\n Screen ID: 1\n Pixel Size: {1206, 2622}\n';pf=dict(before=inv(None),created=inv('Shutdown'),booted=inv('Booted'),createReturn=u,appsBefore=b.blob(b'{}'),model='iPhone18,3',runtime='27.3',mapping=b.blob(mapping.encode()),display='1',deviceRoot=device)
  build=['xcodebuild','build-for-testing','-quiet','-project','DuoReader.xcodeproj','-scheme','DuoReader','-derivedDataPath','build','-destination','platform=iOS Simulator,id='+u,'-configuration','Debug','IPHONEOS_DEPLOYMENT_TARGET=27.3','CODE_SIGNING_ALLOWED=YES','CODE_SIGN_IDENTITY=-','ARCHS=arm64','ONLY_ACTIVE_ARCH=YES']
  return dict(kind=l.KIND,scope=l.SCOPE,productEvidence=False,recordingAttempted=False,opticalEvidence=False,physicalDeviceEvidence=False,systemSettingChanged=False,diagnosticCompleted=True,sourceCommit=self.ref,snapshots=snapshots,runtimeList=b.blob(b.canon({'runtimes':[dict(identifier=b.RT,isAvailable=True,version='27.3',buildversion='24C64')]})),typeList=b.blob(b.canon({'devicetypes':[dict(identifier=b.TYPE,name='iPhone 17')]})),source=copy.deepcopy(self.manifest),udid=u,name=name,generatedBefore=copy.deepcopy(self.generated),generatedAfter=copy.deepcopy(self.generated),binaryPins=pins,filelists=copy.deepcopy(self.files),buildCommand=build,buildExit=0,preflight=pf,prelaunch=None,appContainer=app,start=start,finish=finish,invocation=cmd,xctest=b.blob(log.encode()),summary=b.blob(b.canon(summary)),tree=b.blob(b.canon(tree)),observation=sr.replay(snapshots,u,start,finish,log,self.qb,pins),cleanup=copy.deepcopy(b.STRICT))
 def content(self,r):return {'checks.json':p.canon(r),'run.log':b'synthetic only\n','toolchain.txt':('\n'.join(l.SDK)+'\n').encode()}
 def test_source(self):
  self.assertEqual(len(self.rows),123);self.assertEqual(self.manifest['mapSHA256'],p.MAP)
  n,sha,_=p.PATCHES[0];raw=p.pinned(REPO,self.ref,n,sha)
  with self.assertRaises(ValueError):p.apply(b'wrong\n',raw)
 def test_complete(self):
  r=self.report();content=self.content(r);result=receipt.replay(REPO,content);self.assertEqual(result['classification'],'phone-cover-00-01-policy-observed-cleanup-confirmed');self.assertFalse(result['opticalEvidence'])
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();proof=root/'proof';proof.mkdir(mode=0o700)
   old=self.b.module(REPO,receipt.OLD,receipt.OLD_SHA);m=dict(version='D09-1',result='fail',run='123',commit=self.ref,files={n:dict(bytes=len(v),sha256=p.sha(v)) for n,v in content.items()},missing=sorted(old.D09-set(content)))
   for n,v in content.items():(proof/n).write_bytes(v)
   (proof/'manifest.json').write_bytes(p.canon(m));self.assertEqual(receipt.classify(proof,'123',self.ref,REPO),result)
   (proof/'checks.json').write_bytes(b'changed')
   with self.assertRaises(ValueError):receipt.classify(proof,'123',self.ref,REPO)
 def test_negative(self):
  for change in ('cleanup','nonce','container','ACK','os','filelist','source','wrong-case','old-kind','prelaunch','installed','ack-time','failure','termination'):
   r=self.report()
   if change=='cleanup':r['cleanup']['cleanupConfirmed']=False
   elif change=='nonce':r['snapshots'][3]['session']='b10-cover-'+str(uuid.uuid4())
   elif change=='container':r['snapshots'][4]['appContainer']=str(uuid.uuid4())
   elif change=='ACK':r['snapshots'][5]['ack']=sr.blob(b'wrong',64)
   elif change=='os':
    x=r['snapshots'][4];raw=sr.unblob(x['ledger'],64<<10).replace(b'os=false',b'os=true');x['ledger']=sr.blob(raw,64<<10)
   elif change=='filelist':r['filelists']['summary']['DuoReader']['required']=2
   elif change=='source':r['source']['mapSHA256']='f'*64
   elif change=='wrong-case':r['invocation'][-1]='-only-testing:Wrong'
   elif change=='old-kind':r['kind']='D09'
   elif change=='prelaunch':r['prelaunch']=sr.blob(plistlib.dumps({'desk.quiet':True}),256<<10)
   elif change=='installed':r['snapshots'][2]['installed']={}
   elif change=='ack-time':r['snapshots'][3]['ackStart']=42
   elif change=='failure':r['failureLogs']={}
   elif change=='termination':r['terminationError']='RuntimeError'
   with self.subTest(change=change),self.assertRaises((ValueError,RuntimeError)):receipt.replay(REPO,self.content(r))
  r=self.report();r.update(diagnosticCompleted=False,blocker='unallocated');self.assertEqual(receipt.replay(REPO,self.content(r))['classification'],'blocked-or-incomplete-no-b10-phone-proof')
 def test_transfer(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();src=root/'source';src.mkdir(mode=0o700)
   for n,raw in self.content(self.report()).items():(src/n).write_bytes(raw)
   (src/'unrelated.mp4').write_bytes(b'synthetic never transferred');out=root/'transfer';receipt.stage_transfer(REPO,src,out);self.assertEqual({x.name for x in out.iterdir()},receipt.ALLOWED)
if __name__=='__main__':unittest.main()
