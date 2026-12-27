"""Synthetic D04 exact source, nonce/process/raw replay and fail-only receipt tests."""
import copy,hashlib,sys,tempfile,unittest,uuid
from pathlib import Path
import bridge as b,lifecycle as life,receipt
REPO=Path(sys.argv.pop(1)).resolve()
def require_report(pre,f,kind,slot):
 u=str(uuid.UUID(int=slot+1)).upper();name=b.PREFIX+str(uuid.UUID(int=slot+10));container=str(uuid.UUID(int=slot+20)).upper()
 case=pre.CASES[kind];start=100+100*slot;finish=start+50;rows={};seed=f.expected(kind,'launched');session='d04-purge-durable-'+kind+'-'+str(uuid.UUID(int=slot+30))
 device='/private/Devices/'+u+'/data';executable=device+'/Containers/Bundle/Application/'+str(uuid.UUID(int=slot+90))+'/DuoReader.app/DuoReader'
 def process(t,ids):return dict(command=b.PS,rc=0,start=t,end=t+.1,ownedRows=[dict(pid=x,executable=executable) for x in ids])
 seedProcess=dict(before=process(start-2,[]),after=process(start-1,[]))
 for i,stage in enumerate(b.stages(f,kind)):
  t=start+3+i*5;nonce=str(uuid.UUID(int=slot*100+i+40));raw=f.expected(kind,b.phase(kind,stage));ids=[slot*100+10] if i<2 else ([] if i==2 else [slot*100+11])
  state=dict(stage=stage,session=session,appContainer=container,runnerContainer=str(uuid.UUID(int=slot+70)),request=b.blob(b.canon(dict(name=stage,nonce=nonce,time=str(t)))),requestEpoch=t,requestMtime=t,observedAt=t+1,raw=b.rawset(raw),processBefore=process(t+.1,ids),processAfter=process(t+.3,ids))
  rows[stage]=dict(state=state,ack=dict(stage=stage,stateSHA256=b.sha(b.canon(state)),ack=b.blob(nonce.encode()),observedAt=t+2,processFinal=process(t+1.2,ids)))
 counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
 summary=dict(result='Passed',totalTestCount=1,startTime=start+1,finishTime=finish-1,devicesAndConfigurations=[dict(counts,device=dict(deviceId=u,deviceName=name,architecture='arm64',osBuildNumber='24C64',osVersion='27.3',platform='iOS Simulator',modelName='iPhone'))],**counts)
 tree=dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[dict(nodeType='Test Case',nodeIdentifier=case.split('/',1)[1]+'()',result='Passed')])])
 klass,method=case.split('/')[1:];log=(f"/Applications/Xcode.app/Contents/Developer/usr/bin/xcodebuild test-without-building -xctestrun /private/DuoReader_iphonesimulator27.3-arm64.xctestrun -destination 'platform=iOS Simulator,id={u}' -parallel-testing-enabled NO -resultBundlePath /private/Phone.xcresult -only-testing:{case}\nTest Case '-[DuoReaderUITests.{klass} {method}]' started.\nTest Case '-[DuoReaderUITests.{klass} {method}]' passed (40 seconds).\n").encode()
 device='/private/Devices/'+u+'/data'
 def inv(state):return b.blob(b.canon({'devices':{b.RT:[dict(udid=u,name=name,deviceTypeIdentifier=b.TYPE,state=state,isAvailable=True,dataPath=device)] if state else []}}))
 pf=dict(before=inv(None),created=inv('Shutdown'),booted=inv('Booted'),createReturn=u,appsBefore=b.blob(b'{}'),model='iPhone18,3',runtime='27.3')
 return dict(kind=kind,case=case,syntheticSeed=True,complete=True,udid=u,name=name,seed=b.rawset(seed),appContainer=container,appExecutable=executable,seedProcess=seedProcess,deviceRoot=device,testGroupCleaned=True,preflight=pf,start=start,finish=finish,rows=rows,summary=b.blob(b.canon(summary)),tree=b.blob(b.canon(tree)),xctest=b.blob(log),cleanup=copy.deepcopy(b.STRICT))
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.pre,cls.f,cls.seed,cls.v,cls.h,cls.g=b.modules(REPO);cls.ref=b.git(REPO,'rev-parse','HEAD').decode().strip()
  rows,m=cls.pre.render(REPO,cls.ref);cls.m=m;cls.manifest=dict(cases=cls.pre.CASES,changed=m,mapSHA256=cls.pre.mapsha(m),allSourceSHA256=cls.pre.mapsha({n:b.sha(v) for n,v in rows.items()}))
  s=life.support(REPO);cls.gen=s['ci/archive-live-generated-v5-draft/generated.py'];audit=cls.gen.load_audit(REPO)
  cls.generated=dict(plists={n:b.blob(audit.canonical(v)) for n,v in audit.EXPECTED.items()},pbx=b.blob(b'INFOPLIST_FILE = Config/Reader.plist; INFOPLIST_FILE = Config/Share.plist;'))
  root='/private/d04-durable-build';summary={};targets={};full=life.targets(rows)
  for target,names in full.items():
   wanted=[root+'/'+n for n in names];raw=('\n'.join(sorted(wanted))+'\n').encode();d=b.sha(raw)
   if target!='BookShare':summary[target]=dict(required=len([n for n in m if n.startswith(target+'/')]),matchingFileSHA256=[d])
   targets[target]={d:b.blob(raw)}
  cls.files=dict(buildRoot=root,summary=summary,targets=targets,fullCounts={n:len(v) for n,v in full.items()})
 def report(self):
  return dict(kind='d04-synthetic-purge-durability-diagnostic-v1',scope=life.SCOPE,productEvidence=False,recordingAttempted=False,visual='not-evaluated',crashConsistency='not-evaluated',syntheticSeed=True,diagnosticCompleted=True,cases=[require_report(self.pre,self.f,k,i) for i,k in enumerate(self.f.KINDS)],sourceCommit=self.ref,source=copy.deepcopy(self.manifest),generatedBefore=copy.deepcopy(self.generated),generatedAfter=copy.deepcopy(self.generated),binaryPins=dict(apps={b.BUNDLE:'a'*64,b.RUNNER:'b'*64},pluginSHA256='c'*64,planSHA256='d'*64,shareSHA256='e'*64),filelists=copy.deepcopy(self.files))
 def content(self,r):return {'checks.json':b.canon(r),'run.log':b'synthetic fixture only\n','toolchain.txt':('\n'.join(life.SDK)+'\n').encode()}
 def test_source_and_nonce_replay(self):
  self.assertEqual(len(self.m),37);self.assertEqual(self.pre.mapsha({n:h for n,h in self.m.items() if n!=self.pre.TEST}),self.pre.MAP)
  for i,k in enumerate(self.f.KINDS):
   x=require_report(self.pre,self.f,k,i);self.assertEqual(len(b.replay(self.f,k,x['rows'],x['start'],x['finish'],x['deviceRoot'],x['appExecutable'],x['seedProcess'],x['appContainer'])),len(self.f.PHASES))
   stage=b.stages(self.f,k)[0];x['rows'][stage]['ack']['ack']=b.blob(str(uuid.uuid4()).encode())
   with self.assertRaises(ValueError):b.replay(self.f,k,x['rows'],x['start'],x['finish'],x['deviceRoot'],x['appExecutable'],x['seedProcess'],x['appContainer'])
 def test_exact_fail_only_complete_synthetic_receipt(self):
  r=self.report();content=self.content(r);x=receipt.replay(REPO,content);self.assertEqual(x['classification'],'synthetic-native-purge-normal-stop-relaunch-observed-cleanup-confirmed');self.assertFalse(x['productEvidence'])
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);proof=root/'proof';proof.mkdir(mode=0o700)
   old=b.module(REPO,receipt.OLD,receipt.SHA);m=dict(version='D09-1',result='fail',run='123',commit=self.ref,files={n:dict(bytes=len(v),sha256=b.sha(v)) for n,v in content.items()},missing=sorted(old.D09-set(content)))
   for n,v in content.items():(proof/n).write_bytes(v)
   (proof/'manifest.json').write_bytes(b.canon(m));self.assertEqual(receipt.classify(proof,'123',self.ref,REPO),x)
   (proof/'checks.json').write_bytes(b'changed')
   with self.assertRaises(ValueError):receipt.classify(proof,'123',self.ref,REPO)
 def test_negative_scope_and_data(self):
  for change in ('same-device','same-container','cleanup','test-group','seed','nonce','manifest','wrong-case','filelist','old-kind','same-PID','not-stopped','prelaunched','stale-PID','full-list'):
   r=self.report();a,c=r['cases']
   if change=='same-device':c['udid']=a['udid']
   elif change=='same-container':c['appContainer']=a['appContainer']
   elif change=='cleanup':c['cleanup']['cleanupConfirmed']=False
   elif change=='seed':c['seed']['manifest']=b.blob(b'changed')
   elif change=='nonce':c['rows']['rollback-launched']['ack']['ack']=b.blob(b'wrong')
   elif change=='manifest':r['source']['mapSHA256']='f'*64
   elif change=='wrong-case':c['case']=a['case']
   elif change=='filelist':r['filelists']['summary']['DuoReader']['required']=34
   elif change=='old-kind':r['kind']='D09'
   elif change=='test-group':c['testGroupCleaned']=False
   elif change=='prelaunched':c['seedProcess']['before']['ownedRows']=[dict(pid=110,executable=c['appExecutable'])]
   elif change=='full-list':r['filelists']['fullCounts']['BookShare']=1
   elif change in ('same-PID','not-stopped','stale-PID'):
    stage={'same-PID':'rollback-relaunched','not-stopped':'rollback-stopped','stale-PID':'rollback-action'}[change];row=c['rows'][stage]
    pid=117 if change=='stale-PID' else 110
    for proc in (row['state']['processBefore'],row['state']['processAfter'],row['ack']['processFinal']):proc['ownedRows']=[dict(pid=pid,executable=c['appExecutable'])]
    row['ack']['stateSHA256']=b.sha(b.canon(row['state']))
   with self.subTest(change=change),self.assertRaises((ValueError,RuntimeError)):receipt.replay(REPO,self.content(r))
  r=self.report();r.update(diagnosticCompleted=False,blocker='unallocated');self.assertEqual(receipt.replay(REPO,self.content(r))['classification'],'blocked-or-incomplete-no-synthetic-native-proof')
 def test_owned_process_parser(self):
  x=require_report(self.pre,self.f,'success',0);root=x['deviceRoot'];exe=x['appExecutable']
  self.assertEqual(b.filtered_processes(('11 '+exe+'\n29 /usr/bin/other\n').encode(),root,exe),[dict(pid=11,executable=exe)])
  self.assertEqual(b.filtered_processes(b'7 /usr/bin/other\n',root,exe),[])
  other=root+'/Containers/Bundle/Application/'+str(uuid.uuid4())+'/DuoReader.app/DuoReader'
  for raw in [('11 '+other+'\n').encode(),('11 '+exe+'\n11 /usr/bin/other\n').encode(),b'not a process row\n']:
   with self.assertRaises(ValueError):b.filtered_processes(raw,root,exe)
 def test_transfer_allowlist(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);source=root/'source';source.mkdir(mode=0o700);out=root/'transfer'
   for n,raw in self.content(self.report()).items():(source/n).write_bytes(raw)
   (source/'unrelated.mp4').write_bytes(b'synthetic, never transferred')
   receipt.stage_transfer(REPO,source,out)
   self.assertEqual({x.name for x in out.iterdir()},receipt.ALLOWED)
if __name__=='__main__':unittest.main()
