"""Synthetic metadata-only tests of exact source, nonce replay and fail-only receipt."""
import copy,hashlib,sys,tempfile,unittest,uuid
from pathlib import Path
import bridge as b,lifecycle as life,receipt
REPO=Path(sys.argv.pop(1)).resolve()
def require_report(pre,f,kind,slot):
 u=str(uuid.UUID(int=slot+1)).upper();name=b.PREFIX+str(uuid.UUID(int=slot+10));container=str(uuid.UUID(int=slot+20)).upper()
 case=pre.CASES[kind];start=100+100*slot;finish=start+50;rows={};seed=f.files(kind);session='d10-boundary-'+kind+'-'+str(uuid.UUID(int=slot+30))
 for i,stage in enumerate(f.STAGES[kind]):
  t=start+3+i*5;nonce=str(uuid.UUID(int=slot*100+i+40));raw=dict(seed)
  if kind=='healthy' and i>=2:raw['index.json']=f.canonical(f.normal_manifest(kind))
  state=dict(stage=stage,session=session,request=b.blob(b.canon(dict(name=stage,nonce=nonce,time=str(t)))),requestEpoch=t,requestMtime=t,observedAt=t+1,raw=b.rawset(raw))
  rows[stage]=dict(state=state,ack=dict(stage=stage,stateSHA256=b.sha(b.canon(state)),ack=b.blob(nonce.encode()),observedAt=t+2))
 counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
 summary=dict(result='Passed',totalTestCount=1,startTime=start+1,finishTime=finish-1,devicesAndConfigurations=[dict(counts,device=dict(deviceId=u,deviceName=name,architecture='arm64',osBuildNumber='24C64',osVersion='27.3',platform='iOS Simulator',modelName='iPhone'))],**counts)
 tree=dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[dict(nodeType='Test Case',nodeIdentifier=case.split('/',1)[1]+'()',result='Passed')])])
 klass,method=case.split('/')[1:];log=(f"/Applications/Xcode.app/Contents/Developer/usr/bin/xcodebuild test-without-building -xctestrun /private/DuoReader_iphonesimulator27.3-arm64.xctestrun -destination 'platform=iOS Simulator,id={u}' -parallel-testing-enabled NO -resultBundlePath /private/Phone.xcresult -only-testing:{case}\nTest Case '-[DuoReaderUITests.{klass} {method}]' started.\nTest Case '-[DuoReaderUITests.{klass} {method}]' passed (40 seconds).\n").encode()
 device='/private/Devices/'+u+'/data'
 def inv(state):return b.blob(b.canon({'devices':{b.RT:[dict(udid=u,name=name,deviceTypeIdentifier=b.TYPE,state=state,isAvailable=True,dataPath=device)] if state else []}}))
 pf=dict(before=inv(None),created=inv('Shutdown'),booted=inv('Booted'),createReturn=u,appsBefore=b.blob(b'{}'),model='iPhone18,3',runtime='27.3')
 return dict(kind=kind,case=case,syntheticSeed=True,complete=True,udid=u,name=name,seed=b.rawset(seed),appContainer=container,deviceRoot=device,preflight=pf,start=start,finish=finish,rows=rows,summary=b.blob(b.canon(summary)),tree=b.blob(b.canon(tree)),xctest=b.blob(log),cleanup=copy.deepcopy(b.STRICT))
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.pre,cls.f,cls.seed,cls.v,cls.h,cls.g=b.modules(REPO);cls.ref=b.git(REPO,'rev-parse','HEAD').decode().strip()
  rows,m=cls.pre.render(REPO,cls.ref);cls.m=m;cls.manifest=dict(cases=cls.pre.CASES,changed=m,mapSHA256=cls.pre.mapsha(m),allSourceSHA256=cls.pre.mapsha({n:b.sha(v) for n,v in rows.items()}))
  s=life.support(REPO);cls.gen=s['ci/archive-live-generated-v5-draft/generated.py'];audit=cls.gen.load_audit(REPO)
  cls.generated=dict(plists={n:b.blob(audit.canonical(v)) for n,v in audit.EXPECTED.items()},pbx=b.blob(b'INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = Config/Share.plist;'))
  root='/private/d10-build';summary={};targets={}
  for target,prefix in [('DuoReader','DuoReader/'),('DuoReaderUITests','DuoReaderUITests/')]:
   wanted=[root+'/'+n for n in m if n.startswith(prefix)];raw=('\n'.join(sorted(wanted))+'\n').encode();d=b.sha(raw)
   summary[target]=dict(required=len(wanted),matchingFileSHA256=[d]);targets[target]={d:b.blob(raw)}
  cls.files=dict(buildRoot=root,summary=summary,targets=targets)
 def report(self):
  return dict(kind='d10-synthetic-startup-diagnostic-v1',scope=life.SCOPE,productEvidence=False,recordingAttempted=False,visual='not-evaluated',syntheticSeed=True,diagnosticCompleted=True,cases=[require_report(self.pre,self.f,k,i) for i,k in enumerate(self.f.KINDS)],sourceCommit=self.ref,source=copy.deepcopy(self.manifest),generatedBefore=copy.deepcopy(self.generated),generatedAfter=copy.deepcopy(self.generated),binaryPins=dict(apps={b.BUNDLE:'a'*64,b.RUNNER:'b'*64},pluginSHA256='c'*64,planSHA256='d'*64,shareSHA256='e'*64),filelists=copy.deepcopy(self.files))
 def content(self,r):return {'checks.json':b.canon(r),'run.log':b'synthetic fixture only\n','toolchain.txt':('\n'.join(life.SDK)+'\n').encode()}
 def test_source_and_nonce_replay(self):
  self.assertEqual(len(self.m),37);self.assertEqual(self.manifest['mapSHA256'],'e7da35eda8d82470918172d57b7c34291decaf472f6efebe334b71e5a4998615')
  for i,k in enumerate(self.f.KINDS):
   x=require_report(self.pre,self.f,k,i);self.assertEqual(len(b.replay(self.f,k,x['rows'],x['start'],x['finish'])),len(self.f.STAGES[k]))
   stage=self.f.STAGES[k][0];x['rows'][stage]['ack']['ack']=b.blob(str(uuid.uuid4()).encode())
   with self.assertRaises(ValueError):b.replay(self.f,k,x['rows'],x['start'],x['finish'])
 def test_exact_fail_only_complete_synthetic_receipt(self):
  r=self.report();content=self.content(r);x=receipt.replay(REPO,content);self.assertEqual(x['classification'],'synthetic-native-startup-state-observed-cleanup-confirmed');self.assertFalse(x['productEvidence'])
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);proof=root/'proof';proof.mkdir(mode=0o700)
   old=b.module(REPO,receipt.OLD,receipt.SHA);m=dict(version='D09-1',result='fail',run='123',commit=self.ref,files={n:dict(bytes=len(v),sha256=b.sha(v)) for n,v in content.items()},missing=sorted(old.D09-set(content)))
   for n,v in content.items():(proof/n).write_bytes(v)
   (proof/'manifest.json').write_bytes(b.canon(m));self.assertEqual(receipt.classify(proof,'123',self.ref,REPO),x)
   (proof/'checks.json').write_bytes(b'changed')
   with self.assertRaises(ValueError):receipt.classify(proof,'123',self.ref,REPO)
 def test_negative_scope_and_data(self):
  for change in ('same-device','same-container','cleanup','seed','nonce','manifest','wrong-case','filelist','old-kind'):
   r=self.report();a,c=r['cases']
   if change=='same-device':c['udid']=a['udid']
   elif change=='same-container':c['appContainer']=a['appContainer']
   elif change=='cleanup':c['cleanup']['cleanupConfirmed']=False
   elif change=='seed':c['seed']['index.json']=b.blob(b'changed')
   elif change=='nonce':c['rows']['healthy-launched']['ack']['ack']=b.blob(b'wrong')
   elif change=='manifest':r['source']['mapSHA256']='f'*64
   elif change=='wrong-case':c['case']=a['case']
   elif change=='filelist':r['filelists']['summary']['DuoReader']['required']=34
   elif change=='old-kind':r['kind']='D09'
   with self.subTest(change=change),self.assertRaises((ValueError,RuntimeError)):receipt.replay(REPO,self.content(r))
  r=self.report();r.update(diagnosticCompleted=False,blocker='unallocated');self.assertEqual(receipt.replay(REPO,self.content(r))['classification'],'blocked-or-incomplete-no-synthetic-native-proof')
 def test_transfer_allowlist(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);source=root/'source';source.mkdir(mode=0o700);out=root/'transfer'
   for n,raw in self.content(self.report()).items():(source/n).write_bytes(raw)
   (source/'unrelated.mp4').write_bytes(b'synthetic, never transferred')
   receipt.stage_transfer(REPO,source,out)
   self.assertEqual({x.name for x in out.iterdir()},receipt.ALLOWED)
if __name__=='__main__':unittest.main()
