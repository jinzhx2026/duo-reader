"""Actual successor call with synthetic command responses; no Apple/Mac actions."""
import copy,json,os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import support as s,preflight as p,diagnostic as d,receipt as q
REPO=Path(sys.argv.pop(1)).resolve();COMMIT=s.git(REPO,'rev-parse','HEAD').decode().strip();RUN='123'
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.b,cls.h,cls.life,cls.old=s.modules(REPO);cls.mods=cls.b.modules(REPO)
 def actual_source_fake_native(self,kind):
  b,h,life,old=self.b,self.h,self.life,self.old
  pre,c,scope,v,metal,fl,audit,collector,host=self.mods
  seen=[]
  def fake(args,**kwargs):
   seen.append(args)
   rc=0;err=b''
   if args==['xcodebuild','-version']:out=(v.XCODE+'\n').encode()
   elif args[1:4]==['-I','-B','-c']:out=(v.DEVELOPER_RC+'\n').encode()
   elif args==['xcrun','--sdk','iphonesimulator','--show-sdk-path']:out=(v.DEVELOPER_RC+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk\n').encode()
   elif args==['xcrun','--sdk','iphonesimulator','--show-sdk-version']:out=b'27.3\n'
   elif args==['xcrun','--sdk','iphonesimulator','swiftc','--version']:out=b'Apple Swift version synthetic\nTarget: arm64-apple-macosx27.3\n'
   elif args==[*h.SIM,'list','runtimes','-j']:
    rows=[] if kind=='absent' else [dict(identifier=h.RT,isAvailable=kind!='unavailable',version='27.3',buildversion='24C64' if kind!='mismatch' else 'other')]
    out=b.canon({'runtimes':rows})
    if kind=='runtime-rc':rc=1;err=b'synthetic command failure'
   elif args==[*h.SIM,'list','devices','-j']:
    out=b.canon({'devices':{}})
    if kind=='inventory-rc':rc=1;err=b'synthetic inventory failure'
   else:raise AssertionError('unexpected actual native command in synthetic test')
   return sp.CompletedProcess(args,rc,out,err)
  with tempfile.TemporaryDirectory() as td:
   root=Path(td).resolve();out=root/'out'
   with patch.object(d.s,'modules',return_value=(b,h,life,old)),patch.object(b,'modules',return_value=self.mods),patch.object(collector,'bounded_run',side_effect=fake),patch.object(d.platform,'system',return_value='Darwin'),patch.object(d.platform,'machine',return_value='arm64'),patch.dict(os.environ,{'GITHUB_RUN_ID':RUN,'GITHUB_SHA':COMMIT,'DEVELOPER_DIR':v.DEVELOPER}):
    self.assertEqual(d.diagnostic(REPO,root/'build',out,RUN,COMMIT),2)
   raw=(out/'checks.json').read_bytes();report=json.loads(raw);result=q.parse(raw,RUN,COMMIT,REPO)
   self.assertFalse(report['diagnosticCompleted']);self.assertFalse(report['cleanup']['creationAttempted']);self.assertEqual(report['buildLog'],[]);self.assertEqual(report['phases'],[])
   self.assertFalse(any('create' in x for x in seen));self.assertEqual(result['classification'],'blocked-or-incomplete-no-migration-state-proof')
   return report,result,seen
 def test_actual_successor_no_create_when_runtime_invalid(self):
  for kind,want in (('absent','exact-runtime-absent'),('unavailable','exact-runtime-unavailable'),('mismatch','exact-runtime-version-build-mismatch'),('runtime-rc','runtime-command-failed')):
   with self.subTest(kind=kind):
    report,result,seen=self.actual_source_fake_native(kind)
    self.assertEqual(result['preCreateEvidence']['blockedStage'],'pre-create-toolchain-runtime');self.assertEqual(result['preCreateEvidence']['runtimeObservation'],want)
    self.assertEqual([r['phase'] for r in report['setupLedger']],['source-prepare','pre-create-toolchain-runtime','cleanup'])
    self.assertNotIn([*self.h.SIM,'list','devices','-j'],seen)
 def test_actual_successor_initial_inventory_diagnostics(self):
  for kind in ('inventory-missing','inventory-rc'):
   report,result,seen=self.actual_source_fake_native(kind)
   self.assertEqual(result['preCreateEvidence']['blockedStage'],'lease-create')
   self.assertEqual(result['preCreateEvidence']['runtimeObservation'],'exact-runtime-available')
   self.assertEqual(result['preCreateEvidence']['blockerDetail'],'complete device inventory' if kind=='inventory-missing' else 'actual pre-create command failed: lease-list')
   row=report['setupLedger'][2]['commands'][0]
   self.assertEqual(row['argv'],[*self.h.SIM,'list','devices','-j'])
   self.assertEqual(self.h.unblob(row['stdout']),b'{"devices":{}}')
   for fault in ('raw','phase','argv','create'):
    x=copy.deepcopy(report)
    if fault=='raw':x['setupLedger'][2]['commands'][0]['stdout']['sha256']='0'*64
    if fault=='phase':x['setupLedger'][2]['phase']='build'
    if fault=='argv':x['setupLedger'][2]['commands'][0]['argv']+=['--bad']
    if fault=='create':x['diagnosticCompleted']=True
    with self.subTest(fault=fault),self.assertRaises((ValueError,KeyError)):q.parse(self.b.canon(x),RUN,COMMIT,REPO)
 def test_complete_phase_evidence_matches_original_inventory(self):
  b,h=self.b,self.h;pre,c,scope,v,metal,fl,audit,collector,host=self.mods
  import uuid
  u=str(uuid.uuid4()).upper();name=h.PREFIX+str(uuid.uuid4());before=b.canon({'devices':{h.RT:[]}})
  created=b.canon({'devices':{h.RT:[dict(udid=u,name=name,deviceTypeIdentifier=h.TYPE,state='Shutdown',isAvailable=True)]}})
  rt=b.canon({'runtimes':[dict(identifier=h.RT,isAvailable=True,version='27.3',buildversion='24C64')]})
  ledger=[]
  for i,phase in enumerate(p.PHASES):
   t=10*i;row=dict(phase=phase,start=t,end=t+9,status='ok',commands=[]);ledger.append(row)
   def cmd(label,args,raw):
    tt=t+len(row['commands'])+1;row['commands'].append(dict(label=label,argv=args,start=tt,end=tt+.5,rc=0,stdout=h.blob(raw),stderr=h.blob(b'')))
   if phase=='pre-create-toolchain-runtime':
    cmd('xcode',['xcodebuild','-version'],v.XCODE.encode())
    cmd('developer',['/usr/bin/python3','-I','-B','-c',v.RESOLVE_DEVELOPER,v.DEVELOPER],v.DEVELOPER_RC.encode())
    cmd('sdk',['xcrun','--sdk','iphonesimulator','--show-sdk-path'],(v.DEVELOPER_RC+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk').encode())
    cmd('sdk-version',['xcrun','--sdk','iphonesimulator','--show-sdk-version'],b'27.3')
    cmd('swift-version',['xcrun','--sdk','iphonesimulator','swiftc','--version'],b'Apple Swift version synthetic\nTarget: arm64-apple-macosx27.3\n')
    cmd('runtimes',[*h.SIM,'list','runtimes','-j'],rt)
   elif phase=='lease-create':
    cmd('lease-list',[*h.SIM,'list','devices','-j'],before)
    cmd('lease-create',[*h.SIM,'create',name,h.TYPE,h.RT],u.encode())
    cmd('lease-list',[*h.SIM,'list','devices','-j'],created)
  report=dict(diagnosticCompleted=True,setupLedger=ledger,device=u,preflight=dict(before=h.blob(before),created=h.blob(created)))
  self.assertEqual(q.validate_ledger(report,self.mods,b,h)['runtimeObservation'],'exact-runtime-available')
  corrupt=copy.deepcopy(report);corrupt['preflight']['before']=h.blob(b'{}')
  with self.assertRaises(ValueError):q.validate_ledger(corrupt,self.mods,b,h)
 def test_source_failure_and_fallback_remain_distinct(self):
  b,h,life,old=self.b,self.h,self.life,self.old;v=self.mods[3]
  with tempfile.TemporaryDirectory() as td:
   root=Path(td).resolve();out=root/'out'
   with patch.object(d.s,'modules',return_value=(b,h,life,old)),patch.object(b,'modules',return_value=self.mods),patch.object(b,'prepare',side_effect=ValueError('synthetic exact source blocker')),patch.object(d.platform,'system',return_value='Darwin'),patch.object(d.platform,'machine',return_value='arm64'),patch.dict(os.environ,{'GITHUB_RUN_ID':RUN,'GITHUB_SHA':COMMIT,'DEVELOPER_DIR':v.DEVELOPER}):
    self.assertEqual(d.diagnostic(REPO,root/'build',out,RUN,COMMIT),2)
   result=q.parse((out/'checks.json').read_bytes(),RUN,COMMIT,REPO)
   self.assertEqual(result['preCreateEvidence']['blockedStage'],'source-prepare');self.assertEqual(result['preCreateEvidence']['runtimeObservation'],'not-observed')
  fallback=dict(schema=life.SCHEMA,scope=life.SCOPE,run=RUN,commit=COMMIT,productEvidence=False,recordingAttempted=False,visual='not-evaluated',diagnosticCompleted=False,blocker='UnexpectedInvocationExit')
  self.assertEqual(q.parse(b.canon(fallback),RUN,COMMIT,REPO)['preCreateEvidence']['blockedStage'],'outer-invocation')
if __name__=='__main__':unittest.main()
