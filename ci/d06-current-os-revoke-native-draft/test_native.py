"""Exact offline source helpers, synthetic OS transaction control and replay; no Apple API."""
import copy,os,plistlib,shlex,subprocess,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
import support as s,transaction as t,replay,receipt,invoke
REPO=Path(sys.argv.pop(1)).resolve();M=s.modules(REPO);H=M.h;UID='AAAAAAAA-AAAA-AAAA-AAAA-AAAAAAAAAAAA';APPID='BBBBBBBB-BBBB-BBBB-BBBB-BBBBBBBBBBBB';DATAID='CCCCCCCC-CCCC-CCCC-CCCC-CCCCCCCCCCCC';RUNAPP='DDDDDDDD-DDDD-DDDD-DDDD-DDDDDDDDDDDD';RUNDATA='EEEEEEEE-EEEE-EEEE-EEEE-EEEEEEEEEEEE';NAME=s.PREFIX+'FFFFFFFF-FFFF-FFFF-FFFF-FFFFFFFFFFFF'
HELP=b'Usage: simctl privacy <device> <action> <service> [<bundle identifier>]\n  revoke   Deny access\n  location   Location services\n'
ROOT=Path('/synthetic/app');OUT=Path('/synthetic-output');DEV=Path('/synthetic-devices')/UID/'data';EXE=DEV/'Containers/Bundle/Application'/APPID/'DuoReader.app/DuoReader';DATA=DEV/'Containers/Data/Application'/DATAID
BINS={k:dict(binarySHA256=ch*64) for k,ch in [('app','a'),('runner','b'),('xctest','c')]}
def actual_fixture():
 raw=s.exact(REPO,s.SRC+'/test_source.py',s.PINS['test_source.py'],s.REF).decode();a=raw.index("I='");b=raw.index('class Tests(',a);ns={};exec(compile(raw[a:b],'synthetic-fixture','exec'),ns);return ns['observed']()
def ps(at,pid=None):return dict(command=H.PS,rc=0,start=at,end=at+.001,ownedRows=[] if pid is None else [dict(pid=pid,executable=str(EXE))])
def cmd(label,args,at,stdout=b''):return dict(label=label,argv=args,rc=0,start=at,end=at+.01,monoStart=at,monoEnd=at+.01,stdout=H.blob(stdout),stderr=H.blob(b''))
def snap(stage,at,audit=None):
 return dict(stage=stage,device=UID,deviceRoot=str(DEV),appExecutable=str(EXE),appContainer=str(DATA),appBinarySHA256='a'*64,metadata=H.blob(plistlib.dumps({'MCMMetadataIdentifier':s.BUNDLE})),info=H.blob(plistlib.dumps({'CFBundleIdentifier':s.BUNDLE,'CFBundleExecutable':'DuoReader'})),processBefore=ps(at),processAfter=ps(at+.02),observed=at+.03,audit=None if audit is None else H.blob(audit.encode()),runner=None if audit is None else dict(container=str(DEV/'Containers/Data/Application'/RUNDATA),executable=str(DEV/'Containers/Bundle/Application'/RUNAPP/'DuoReaderUITests-Runner.app/DuoReaderUITests-Runner'),binary='b'*64,plugin='c'*64))
def phase(kind,raw,audit,start,finish,at,pid):
 case=M.prep.CASES[0 if kind=='grant' else 1];argv=t.case_command(M,ROOT,OUT/kind,UID,case)
 klass,method=case.split('/')[1:];xct=f"Test Case '-[DuoReaderUITests.{klass} {method}]'"
 log=shlex.join(argv)+'\n'+xct+' started.\n'+raw+'\n'+xct+' passed.\n'
 tree=dict(testNodes=[dict(nodeType='UI test bundle',name='DuoReaderUITests',children=[dict(nodeType='Test Case',nodeIdentifier=case.split('/',1)[1],result='Passed')])])
 counts=dict(passedTests=1,failedTests=0,skippedTests=0,expectedFailures=0)
 summary=dict(result='Passed',totalTestCount=1,**counts,devicesAndConfigurations=[dict(**counts,device=dict(deviceId=UID,deviceName=NAME,architecture='arm64',osBuildNumber='24C64',osVersion='27.3',platform='iOS Simulator',modelName='iPhone 17'))],startTime=start,finishTime=finish)
 x,y=H.canon(tree),H.canon(summary)
 result=[cmd(k,['xcrun','xcresulttool','get','test-results',k,'--path',str(OUT/kind/'Phone.xcresult')],at+.1+n*.05,v) for n,(k,v) in enumerate((('tests',x),('summary',y)))]
 return dict(kind=kind,case=case,complete=True,groupCleaned=True,rc=0,argv=argv,start=start,finish=finish,log=H.blob(log.encode()),closed=snap(kind+'-closed',at,audit),transitions=[ps(start+.01),ps(start+.1,pid),ps(finish-.01)],resultCommands=result,tests=H.blob(x),summary=H.blob(y))
def inventory(state=None):
 rows=[] if state is None else [dict(udid=UID,name=NAME,state=state,deviceTypeIdentifier=H.TYPE,isAvailable=True,dataPath=str(DEV))]
 return H.blob(H.canon(dict(devices={H.RT:rows})))
def observed():
 g,ga,d,da=actual_fixture()
 grant=phase('grant',g,ga,.5,7.1,7.2,123);deny=phase('deny',d,da,9.5,17.1,17.2,124)
 return dict(schema=invoke.SCHEMA,scope=invoke.SCOPE,run='123',commit=s.git(REPO,'rev-parse','HEAD').decode().strip(),productEvidence=False,recordingAttempted=False,diagnosticCompleted=True,visual='not-evaluated',stage='complete',cleanup=H.STRICT,source={'synthetic':'not-real-build'},preCreate=[],buildLog=[],app={'artifacts':{'binaries':BINS}},device=UID,name=NAME,lease=dict(before=inventory(),created=inventory('Shutdown'),booted=inventory('Booted'),appsBefore=H.blob(b'{}'),model='iPhone18,3',runtime='27.3'),finalInventory=inventory(),initial=snap('initial',.2),install=dict(argv=[*H.SIM,'install',UID,str(ROOT/'build'/M.scope.APP)],rc=0,start=.05,end=.1),grant=grant,revoke=dict(before=snap('pre-revoke',8,ga),immediate=snap('immediate-revoke',8.12,ga),commands=[cmd('privacy-help',t.HELP,8.1,HELP),cmd('privacy-revoke',t.revoke_args(M,UID),8.2)],after=snap('post-revoke',8.4,ga)),deny=deny)
class Tests(unittest.TestCase):
 def test_exact_current_source_and_narrow_build_helper(self):
  for entry in ('invoke.py','receipt.py'):
   x=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).resolve().parent/entry),'--help'],capture_output=True,timeout=15)
   self.assertEqual(x.returncode,0,x.stderr)
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)/'source';m=s.stage(REPO,root,M);self.assertEqual(len(m),132);self.assertEqual(M.prep.sha(M.prep.canon(m)),M.prep.FINAL);M.scope.source_guard(root/'app',m)
   self.assertNotIn('donor_guard',M.build.execute_build.__code__.co_names)
   self.assertEqual(M.metal.PROBE,['xcrun','--sdk','iphonesimulator','metal','--version'])
 def test_strict_actual_privacy_help_and_owned_command(self):
  self.assertTrue(t.help_ok(HELP));self.assertEqual(t.revoke_args(M,UID),['xcrun','simctl','privacy',UID,'revoke','location',s.BUNDLE])
  for bad in (HELP.replace(b'location ',b'location-always '),HELP.replace(b'revoke ',b'reset '),b'revoke location',HELP.replace(b'<service>',b'argument')):
   with self.assertRaises(ValueError):t.help_ok(bad)
  with self.assertRaises((ValueError,AttributeError)):t.revoke_args(M,'booted')
 def test_actual_revoke_control_flow_intercepted(self):
  r=observed();calls=[]
  class FakeNative:
   root=DEV;lease=types.SimpleNamespace(udid=UID)
   def refresh(self):pass
   def app(self,bundle,kind):return EXE if kind=='app' else DATA
  def command(m,label,args,timeout,rows):
   calls.append(args);return HELP if label=='privacy-help' else b''
  with patch.object(t,'snapshot',side_effect=[r['revoke']['before'],r['revoke']['immediate'],r['revoke']['after']]),patch.object(t,'command',side_effect=command),patch.object(H,'process',return_value=ps(8.15)):
   rec={};t.revoke(M,FakeNative(),r['grant'],r['initial'],rec);self.assertEqual(calls,[t.HELP,t.revoke_args(M,UID)])
  for mode in ('no-grant','wrong-status','drift','bad-help','failed-revoke'):
   x=copy.deepcopy(r);calls=[]
   if mode=='no-grant':x['grant']['complete']=False
   if mode=='wrong-status':x['grant']['log']=H.blob(H.unblob(x['grant']['log']).replace(b'authorizedWhenInUse',b'denied'))
   if mode=='drift':x['revoke']['before']['appBinarySHA256']='d'*64
   def fault(m,label,args,timeout,rows):
    calls.append(args)
    if mode=='failed-revoke' and label=='privacy-revoke':raise ValueError('synthetic nonzero revoke')
    return b'unsupported' if mode=='bad-help' and label=='privacy-help' else HELP if label=='privacy-help' else b''
   with patch.object(t,'snapshot',side_effect=[x['revoke']['before'],x['revoke']['immediate'],x['revoke']['after']]),patch.object(t,'command',side_effect=fault),patch.object(H,'process',return_value=ps(8.15)),self.assertRaises(ValueError):t.revoke(M,FakeNative(),x['grant'],x['initial'],{})
   self.assertEqual(calls.count(t.revoke_args(M,UID)),int(mode=='failed-revoke'))
 def test_independent_transaction_replay_with_synthetic_build_boundary(self):
  r=observed()
  with patch.object(replay,'build',return_value=(ROOT,ROOT/'build',OUT)),patch.object(replay,'preflight'),patch.object(s,'facts',return_value=r['source']):
   self.assertTrue(replay.validate(REPO,r,M)['actualOSRevocationTransaction'])
   for mode in ('other-uuid','wrong-service','wrong-help','before-grant','identity','audit-overwrite','not-denied','wrong-pid','not-stopped','cleanup','wrong-xctest'):
    x=copy.deepcopy(r)
    if mode=='other-uuid':x['revoke']['commands'][1]['argv'][3]=APPID
    if mode=='wrong-service':x['revoke']['commands'][1]['argv'][-2]='location-always'
    if mode=='wrong-help':x['revoke']['commands'][0]['stdout']=H.blob(b'unsupported')
    if mode=='before-grant':x['revoke']['commands'][1]['start']=6
    if mode=='identity':x['deny']['closed']['appContainer']=str(DATA.parent/APPID)
    if mode=='audit-overwrite':x['revoke']['after']['audit']=x['deny']['closed']['audit']
    if mode=='not-denied':x['deny']['log']=H.blob(H.unblob(x['deny']['log']).replace(b'auth=denied',b'auth=notDetermined'))
    if mode=='wrong-pid':x['deny']['transitions'][1]=ps(9.6,999)
    if mode=='not-stopped':x['revoke']['before']['processAfter']=ps(8.02,123)
    if mode=='cleanup':x['cleanup']={'cleanupConfirmed':False}
    if mode=='wrong-xctest':x['deny']['case']=x['grant']['case']
    with self.subTest(mode=mode),self.assertRaises((ValueError,KeyError)):replay.validate(REPO,x,M)
 def test_blocked_receipt_never_claims_OS(self):
  r=observed();r['diagnosticCompleted']=False;r['blocker']='ValueError'
  v=receipt.parse(receipt.canon(r),'123',r['commit'],REPO)
  self.assertFalse(v['actualOSRevocationTransaction']);self.assertFalse(v['productEvidence'])
if __name__=='__main__':unittest.main()
