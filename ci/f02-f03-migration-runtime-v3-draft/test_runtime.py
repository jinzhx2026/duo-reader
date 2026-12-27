"""Exact runtime V3 sender/receiver synthetic command ledger; no native."""
import copy,json,os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import support as s,runtime_policy as rp,preflight as p,diagnostic as d,receipt as q
REPO=Path(sys.argv.pop(1)).resolve();COMMIT=s.git(REPO,'rev-parse','HEAD').decode().strip();RUN='123'
PURE='--pure' in sys.argv
if PURE:sys.argv.remove('--pure')
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.b,cls.h,cls.life,cls.old=s.modules(REPO);cls.mods=cls.b.modules(REPO)
 def ready(self):
  return dict(identifier=self.h.RT,isAvailable=True,version='27.3',buildversion='24C64',supportedDeviceTypes=[dict(identifier=self.h.TYPE,name='iPhone 17')])
 def absent(self):
  return {'runtimes':[dict(identifier='com.apple.CoreSimulator.SimRuntime.iOS-27-2',version='27.2',buildversion='24B00',isAvailable=True)]}
 def fake(self,kind,seen):
  h,b=self.h,self.b;v=self.mods[3];initial=self.absent() if kind.startswith('missing') else {'runtimes':[self.ready()]};post={'runtimes':[self.ready()]};queries=0
  if kind=='unavailable':initial['runtimes'][0]['isAvailable']=False
  if kind=='wrong-build':initial['runtimes'][0]['buildversion']='other'
  if kind=='duplicate':initial['runtimes']*=2
  if kind=='conflict':initial=self.absent();initial['runtimes'][0]['version']='27.3'
  if kind=='malformed':initial=self.absent();initial['runtimes'][0].pop('buildversion')
  if kind=='unsupported':initial['runtimes'][0]['supportedDeviceTypes']=[]
  if kind=='missing-post-absent':post=self.absent()
  if kind=='missing-post-wrong':post['runtimes'][0]['buildversion']='wrong'
  if kind=='missing-post-unsupported':post['runtimes'][0]['supportedDeviceTypes']=[]
  def call(args,**kw):
   nonlocal queries
   seen.append((args,kw['timeout']));rc=0;err=b''
   if args==['xcodebuild','-version']:out=(v.XCODE+'\n').encode()
   elif args[1:4]==['-I','-B','-c']:out=(v.DEVELOPER_RC+'\n').encode()
   elif args==['xcrun','--sdk','iphonesimulator','--show-sdk-path']:out=(v.DEVELOPER_RC+'/Platforms/iPhoneSimulator.platform/Developer/SDKs/iPhoneSimulator27.3.sdk\n').encode()
   elif args==['xcrun','--sdk','iphonesimulator','--show-sdk-version']:out=b'27.3\n'
   elif args==['xcrun','--sdk','iphonesimulator','swiftc','--version']:out=b'Apple Swift version synthetic\nTarget: arm64-apple-macosx27.3\n'
   elif args==rp.LIST:
    queries+=1;out=b.canon(initial if queries==1 else post)
    if kind=='runtime-rc' and queries==1 or kind=='missing-post-rc' and queries==2:rc=1
    if kind=='duplicate-json':out=b'{"runtimes":[],"runtimes":[]}'
   elif args==rp.INSTALL:
    self.assertEqual(kw['timeout'],540);out=b'synthetic official install'
    if kind=='missing-install-rc':rc=1
   elif args==[*h.SIM,'list','devices','-j']:out=b.canon({'devices':{}})
   else:raise AssertionError('unexpected possible native command')
   return sp.CompletedProcess(args,rc,out,err)
  return call
 def envelope(self,ledger):
  return dict(schema=self.life.SCHEMA,runtimeAdmissionVersion=rp.VERSION,scope=self.life.SCOPE,run=RUN,commit=COMMIT,productEvidence=False,recordingAttempted=False,visual='not-evaluated',diagnosticCompleted=False,blocker='ValueError',setupLedger=ledger.rows)
 def check(self,kind):
  ledger=p.Ledger();seen=[];ledger.begin('source-prepare');ledger.finish();ledger.begin('pre-create-toolchain-runtime')
  with patch.object(self.mods[7],'bounded_run',side_effect=self.fake(kind,seen)):
   try:p.check(ledger,self.mods,self.h);ok=True;ledger.finish()
   except (ValueError,RuntimeError,KeyError):ok=False;ledger.finish(ValueError('synthetic actual pre-create failure'))
  if ok:ledger.begin('lease-create');ledger.finish(ValueError('intentional offline boundary'))
  ledger.begin('cleanup');ledger.finish();report=self.envelope(ledger)
  result=q.parse(self.b.canon(report),RUN,COMMIT,REPO)
  self.assertEqual(result['classification'],'blocked-or-incomplete-no-migration-state-proof')
  return report,result['preCreateEvidence'],seen,ok
 def test_exact_admission_and_factual_evidence(self):
  for kind,ready,installed,post in [('ready',True,False,'not-observed'),('missing-ready',True,True,'exact-runtime-available'),('unavailable',False,False,'not-observed'),('wrong-build',False,False,'not-observed'),('duplicate',False,False,'not-observed'),('conflict',False,False,'not-observed'),('malformed',False,False,'not-observed'),('duplicate-json',False,False,'not-observed'),('unsupported',False,False,'not-observed'),('runtime-rc',False,False,'not-observed'),('missing-install-rc',False,True,'not-observed'),('missing-post-absent',False,True,'exact-runtime-absent'),('missing-post-wrong',False,True,'runtime-inventory-invalid-or-conflicting'),('missing-post-unsupported',False,True,'exact-runtime-model-unsupported'),('missing-post-rc',False,True,'runtime-command-failed')]:
   with self.subTest(kind=kind):
    r,e,seen,ok=self.check(kind);self.assertEqual(ok,ready);self.assertEqual(e['runtimeProvision']['installAttempted'],installed);self.assertEqual(e['runtimeProvision']['postObservation'],post)
    labels=[x['label'] for x in r['setupLedger'][1]['commands']]
    self.assertEqual(labels[:6],['xcode','developer','sdk','sdk-version','swift-version','runtimes'])
    self.assertEqual(sum(a==rp.INSTALL for a,_ in seen),int(installed))
    self.assertEqual(sum(a==rp.LIST for a,_ in seen),1+int(installed and kind!='missing-install-rc'))
    if installed:self.assertEqual(e['runtimeProvision']['initialObservation'],'exact-runtime-absent')
    if ready:self.assertEqual(e['runtimeObservation'],'exact-runtime-available')
    self.assertEqual([n for a,n in seen if a==rp.LIST],[60]+([45] if installed and kind!='missing-install-rc' else []))
 def test_independent_receipt_rejects_invalid_install_chain(self):
  report,e,_,_=self.check('missing-ready')
  for kind in ('wrong-toolchain','fake-absence','duplicate-runtime','unsupported','install-argv','failed-install','wrong-post','duplicate-install','missing-post','lease-after-failure','legacy-marker'):
   r=copy.deepcopy(report);rows=r['setupLedger'][1]['commands'];h=self.h;b=self.b
   if kind=='wrong-toolchain':rows[0]['stdout']=h.blob(b'Xcode other')
   elif kind=='fake-absence':rows[5]['stdout']=h.blob(b.canon({'runtimes':[self.ready()]}))
   elif kind=='duplicate-runtime':rows[5]['stdout']=h.blob(b.canon({'runtimes':[self.ready(),self.ready()]}))
   elif kind=='unsupported':
    row=self.ready();row['supportedDeviceTypes']=[];rows[7]['stdout']=h.blob(b.canon({'runtimes':[row]}))
   elif kind=='install-argv':rows[6]['argv']+=['--bad']
   elif kind=='failed-install':rows[6]['rc']=1
   elif kind=='wrong-post':rows[7]['stdout']=h.blob(b.canon(self.absent()))
   elif kind=='duplicate-install':rows[7]=copy.deepcopy(rows[6])
   elif kind=='missing-post':rows.pop()
   elif kind=='lease-after-failure':r['setupLedger'][1].update(status='error',error=dict(type='ValueError',detail='synthetic runtime error'))
   elif kind=='legacy-marker':r.pop('runtimeAdmissionVersion')
   with self.subTest(kind=kind),self.assertRaises((ValueError,KeyError,RuntimeError)):q.parse(b.canon(r),RUN,COMMIT,REPO)
 def test_source_fallback_distinct_v3(self):
  r=dict(schema=self.life.SCHEMA,runtimeAdmissionVersion=rp.VERSION,scope=self.life.SCOPE,run=RUN,commit=COMMIT,productEvidence=False,recordingAttempted=False,visual='not-evaluated',diagnosticCompleted=False,blocker='UnexpectedInvocationExit')
  result=q.parse(self.b.canon(r),RUN,COMMIT,REPO)
  self.assertEqual(result['preCreateEvidence']['blockedStage'],'outer-invocation');self.assertFalse(result['preCreateEvidence']['runtimeProvision']['installAttempted'])
  r.pop('runtimeAdmissionVersion')
  with self.assertRaises(ValueError):q.parse(self.b.canon(r),RUN,COMMIT,REPO)
 @unittest.skipIf(PURE,'pure mode skips temporary real source preparation')
 def test_actual_v3_lifecycle_before_create(self):
  b,h,life,old=self.b,self.h,self.life,self.old;v=self.mods[3]
  for kind in ('ready','missing-ready','missing-install-rc','malformed'):
   seen=[]
   with tempfile.TemporaryDirectory() as td:
    root=Path(td).resolve();out=root/'out'
    with patch.object(d.s,'modules',return_value=(b,h,life,old)),patch.object(b,'modules',return_value=self.mods),patch.object(self.mods[7],'bounded_run',side_effect=self.fake(kind,seen)),patch.object(d.platform,'system',return_value='Darwin'),patch.object(d.platform,'machine',return_value='arm64'),patch.dict(os.environ,{'GITHUB_RUN_ID':RUN,'GITHUB_SHA':COMMIT,'DEVELOPER_DIR':v.DEVELOPER}):
     self.assertEqual(d.diagnostic(REPO,root/'build',out,RUN,COMMIT),2)
    raw=(out/'checks.json').read_bytes();report=json.loads(raw);result=q.parse(raw,RUN,COMMIT,REPO)
    self.assertFalse(report['diagnosticCompleted']);self.assertFalse(report['cleanup']['creationAttempted']);self.assertEqual(report['buildLog'],[]);self.assertEqual(report['phases'],[])
    self.assertFalse(any('create' in args for args,_ in seen))
    self.assertEqual(result['preCreateEvidence']['blockedStage'],'lease-create' if kind in ('ready','missing-ready') else 'pre-create-toolchain-runtime')
    self.assertEqual(any(args==[*h.SIM,'list','devices','-j'] for args,_ in seen),kind in ('ready','missing-ready'))
if __name__=='__main__':unittest.main()
