"""Actual inherited boot driver, exact read retry and full runtime evidence, no native."""
import copy,os,subprocess as sp,sys,time,types,unittest,uuid
from pathlib import Path
from unittest.mock import patch
import support as s,boot_policy as bp,receipt as q
REPO=Path(sys.argv.pop(1)).resolve();PURE='--pure' in sys.argv
if PURE:sys.argv.remove('--pure')
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.b,cls.h,cls.life,cls.old=s.modules(REPO);cls.mods=cls.b.modules(REPO)
 def boot_case(self,kind):
  b,h,mods=self.b,self.h,self.mods;uid=str(uuid.uuid4()).upper();name=h.PREFIX+str(uuid.uuid4());calls=[];reads=0
  def raw_inventory(state,wrong=False):
   return b.canon({'devices':{h.RT:[dict(udid=uid,name=name,deviceTypeIdentifier=h.TYPE,isAvailable=True,state='Booted' if wrong else state)]}})
  def read(args,**kw):
   nonlocal reads
   reads+=1;calls.append(('inventory',kw['timeout']))
   if (kind in ('pre-timeout','both-timeout') and reads==1 or kind=='post-timeout' and reads==2 or kind=='both-timeout' and reads==3 or kind=='double-timeout' and reads<=2):raise sp.TimeoutExpired(args,kw['timeout'])
   if kind=='unknown-child' and reads==1:raise RuntimeError('owned inventory child exit unconfirmed')
   if kind=='foreign-timeout' and reads==1:raise sp.TimeoutExpired(['other'],45)
   if kind=='bad-json' and reads==1:return sp.CompletedProcess(args,0,b'{',b'')
   if kind=='bad-rc' and reads==1:return sp.CompletedProcess(args,1,b'',b'')
   state='Booted' if ('bootstatus',240) in calls else 'Shutdown'
   return sp.CompletedProcess(args,0,raw_inventory(state,kind=='wrong-state' and reads==1),b'')
  def call(args,**kw):
   label=args[2] if args[2]!='getenv' else args[-1];calls.append((label,kw['timeout']))
   if kind=='bootstatus-timeout' and label=='bootstatus':raise sp.TimeoutExpired(args,kw['timeout'])
   out={'SIMULATOR_MODEL_IDENTIFIER':b'iPhone18,3\n','SIMULATOR_RUNTIME_VERSION':b'27.3\n','listapps':b'{}'}.get(label,b'')
   if kind=='wrong-model' and label=='SIMULATOR_MODEL_IDENTIFIER':out=b'wrong'
   if kind=='foreign-app' and label=='listapps':out=b.BUNDLE.encode()
   return sp.CompletedProcess(args,0,out,b'')
  lease=types.SimpleNamespace(udid=uid,name=name,v=mods[7]);rows=[];start=time.monotonic()
  with patch.object(bp,'strict',return_value=read),patch.object(mods[7],'bounded_run',side_effect=call):
   try:apps=bp.boot(REPO,lease,h,rows);ok=all(n not in apps for n in (b.BUNDLE,b.RUNNER,*b.DONORS))
   except (ValueError,RuntimeError,KeyError,sp.TimeoutExpired):ok=False
  end=time.monotonic()
  report=dict(bootEvidence=rows,setupLedger=[dict(phase='lease-create',commands=[{},dict(argv=[*h.SIM,'create',name,h.TYPE,h.RT],stdout=h.blob(uid.encode()))]),dict(phase='boot',start=start,end=end,status='ok' if ok else 'error')])
  if ok:report.update(device=uid,name=name,preflight=dict(booted=h.blob(lease.booted),appsBefore=h.blob(apps.encode())))
  return report,bp.evidence(report,h,mods,b),calls,ok
 def test_exact_retry_and_original_boot(self):
  self.assertTrue(callable(bp.strict(REPO)))
  for kind,ready,retry in [('ready',True,False),('pre-timeout',True,True),('post-timeout',True,True),('both-timeout',False,True),('double-timeout',False,True),('unknown-child',False,False),('foreign-timeout',False,False),('bad-json',False,False),('bad-rc',False,False),('wrong-state',False,False),('bootstatus-timeout',False,False),('wrong-model',False,False),('foreign-app',False,False)]:
   with self.subTest(kind=kind):
    r,e,c,ok=self.boot_case(kind);self.assertEqual(ok,ready);self.assertEqual(e['retryAttempted'],retry);self.assertEqual(sum(z==('inventory',120) for z in c),int(retry))
    self.assertLessEqual(sum(z[0]=='bootstatus' for z in c),1)
    if ready:self.assertTrue(e['bootstatusSucceeded'] and e['bootedInventoryVerified'])
 def test_receiver_boot_negatives(self):
  report,_,_,_=self.boot_case('pre-timeout')
  for kind in ('missing-proof','wrong-timeout','wrong-argv','wrong-stage','bad-rc','bad-digest','duplicate','wrong-model','changed-booted','bad-chronology'):
   x=copy.deepcopy(report);rows=x['bootEvidence'];h=self.h
   if kind=='missing-proof':rows[0].pop('ownedChildExitConfirmed')
   elif kind=='wrong-timeout':rows[1]['timeout']=121
   elif kind=='wrong-argv':rows[1]['argv']+=['extra']
   elif kind=='wrong-stage':rows[1]['label']='post-boot-inventory'
   elif kind=='bad-rc':rows[1]['rc']=1
   elif kind=='bad-digest':rows[1]['stdout']['sha256']='0'*64
   elif kind=='duplicate':rows.insert(2,copy.deepcopy(rows[1]))
   elif kind=='wrong-model':rows[-3]['stdout']=h.blob(b'wrong')
   elif kind=='changed-booted':x['preflight']['booted']=h.blob(b'wrong')
   elif kind=='bad-chronology':rows[1]['start']=rows[0]['start']
   with self.subTest(kind=kind),self.assertRaises((ValueError,RuntimeError,KeyError)):bp.evidence(x,self.h,self.mods,self.b)
 def test_full_runtime_actual_inherited_builder(self):
  b,h,life,mods=self.b,self.h,self.life,self.mods;v=mods[3];out=Path('/private/synthetic');report={};logs=[]
  runtime=b.canon({'runtimes':[dict(identifier=h.RT,isAvailable=True,version='27.3',buildversion='24C64',padding='z'*20000)]})
  def call(argv,**kw):
   if argv==['xcodebuild','-version']:raw=(v.XCODE+'\n').encode()
   elif argv[1:4]==['-I','-B','-c']:raw=(v.DEVELOPER_RC+'\n').encode()
   elif argv==['xcrun','--sdk','iphonesimulator','--show-sdk-path']:raw=(v.DEVELOPER_RC+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk\n').encode()
   elif argv==['xcrun','--sdk','iphonesimulator','--show-sdk-version']:raw=b'27.3\n'
   elif argv==['xcrun','--sdk','iphonesimulator','swiftc','--version']:raw=b'Apple Swift version synthetic\nTarget: arm64-apple-macosx27.3\n'
   elif argv==[*h.SIM,'list','runtimes','-j']:raw=runtime
   elif argv==mods[4].PROBE:return sp.CompletedProcess(argv,1,b'',b'unknown')
   else:raise AssertionError('no other possible command')
   return sp.CompletedProcess(argv,0,raw,b'')
  with patch.object(mods[7],'bounded_run',side_effect=call),patch.dict(os.environ,{'DEVELOPER_DIR':v.DEVELOPER}):
   with self.assertRaises((ValueError,RuntimeError)):life.execute_build(REPO,out,out,mods,None,{},logs,report)
  self.assertEqual(h.unblob(report['buildRuntimeFull']),runtime);self.assertIsNone(self.old.stream(logs[5]['stdout']))
  report.update(schema=life.SCHEMA,scope=life.SCOPE,diagnosticCompleted=False,productEvidence=False,visual='not-evaluated',recordingAttempted=False,buildLog=logs,setupLedger=[dict(phase='build',status='error')])
  result,metal,compiled=bp.replay_with_full(report,mods,self.old,h,b,REPO,q.metal_evidence);self.assertEqual(metal['initialObservation'],'unknown');self.assertFalse(compiled);self.assertEqual(result['classification'],'blocked-or-incomplete-no-migration-state-proof')
  for kind in ('missing','digest','full-bytes','tail','extra-runtime'):
   x=copy.deepcopy(report)
   if kind=='missing':x.pop('buildRuntimeFull')
   elif kind=='digest':x['buildLog'][5]['stdout']['sha256']='0'*64
   elif kind=='full-bytes':x['buildRuntimeFull']=h.blob(runtime+b' ')
   elif kind=='tail':x['buildLog'][5]['stdout']['tail']=h.blob(b'x'*(16<<10))
   elif kind=='extra-runtime':x['buildLog'].append(copy.deepcopy(x['buildLog'][5]))
   with self.subTest(kind=kind),self.assertRaises((ValueError,RuntimeError,KeyError)):bp.replay_with_full(x,mods,self.old,h,b,REPO,q.metal_evidence)
 @unittest.skipIf(PURE,'original SQLite fixture requires writable temp')
 def test_original_complete_replay_full_runtime(self):
  b,h,life,old=self.b,self.h,self.life,self.old
  prior={'build':b,'bridge':h,'lifecycle':life,'replay':old,'receipt':q};saved={k:sys.modules.get(k) for k in prior};argv=sys.argv[:]
  try:
   sys.modules.update(prior);sys.argv=['test_native.py',str(REPO)]
   m=types.ModuleType('migration_v5_complete_fixture');p=REPO/s.PRIOR/'test_native.py';exec(compile(p.read_bytes(),str(p),'exec'),m.__dict__);report=m.make(self.mods)
  finally:
   sys.argv[:]=argv
   for k,v in saved.items():
    if v is None:sys.modules.pop(k,None)
    else:sys.modules[k]=v
  runtime=b.canon({'runtimes':[dict(identifier=h.RT,isAvailable=True,version='27.3',buildversion='24C64',padding='z'*20000)]})
  report['buildRuntimeFull']=h.blob(runtime);report['buildLog'][5]['stdout']=life.stream(runtime)
  # Original complete synthetic fixture has no setup ledger and no full
  # exact pre-build argv. Replay only the original complete structural gate
  # through the new byte-recovery adapter; separate tests exercise V4 prefix.
  result,_,_=bp.replay_with_full(report,self.mods,old,h,b,REPO,lambda *_:{})
  self.assertEqual(result['classification'],'actual-native-files-migration-structural-state-only')
  self.assertFalse(result['productEvidence'])
  report['buildRuntimeFull']=h.blob(runtime+b' ')
  with self.assertRaises(ValueError):bp.replay_with_full(report,self.mods,old,h,b,REPO,lambda *_:{})
 def test_distinct_fallback(self):
  b,h,life=self.b,self.h,self.life;commit=s.git(REPO,'rev-parse','HEAD').decode().strip()
  r=dict(schema=life.SCHEMA,scope=life.SCOPE,run='123',commit=commit,productEvidence=False,recordingAttempted=False,visual='not-evaluated',diagnosticCompleted=False,blocker='UnexpectedInvocationExit',runtimeAdmissionVersion='F02-F03-RUNTIME-ABSENT-V3',metalAdmissionVersion=s.METAL_VERSION,bootInventoryVersion=s.BOOT_VERSION)
  self.assertFalse(q.parse(b.canon(r),'123',commit,REPO)['actualExactBuildReplay'])
  r.pop('bootInventoryVersion')
  with self.assertRaises(ValueError):q.parse(b.canon(r),'123',commit,REPO)
if __name__=='__main__':unittest.main()
