"""Source-only exact V3 fixture and owned simulator spawn/ABI/identity replay."""
import base64,copy,struct,sys,types,unittest
from pathlib import Path
import diagnostic as d
REPO=Path(sys.argv.pop(1)).resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()
UID='12345678-9ABC-4DEF-8012-3456789ABCDE'
TEST='ci/duo-owned-pid-observation-v3-draft/test_process.py';SHA='1d1c235dd2089f8adefc5bf4f8b58b632aa06003cd50b98847fefa055ebb0285'
HELP='Usage: simctl spawn <device> [--standalone] [--wait-for-debugger] [--arch <arch>] <path to executable> [<args>...]\n'
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  old,t,pt,ns=d.previous(REPO,REF);cls.old=old;cls.ns=ns;cls.n=d.load(REPO,REF);cls.m=cls.n.modules(REPO,REF);cls.a=cls.n.app;cls.process=cls.a.process
  path=REPO/TEST;raw=path.read_bytes();d.need(d.sha(raw)==SHA and raw==d.git(REPO,'show',d.FREEZE+':'+TEST),'exact V3 synthetic fixture')
  text=d.once(raw.decode(),'import diagnostic as d\n','');text=d.once(text,"REPO=Path(sys.argv.pop(1)).resolve();REF=d.git(REPO,'rev-parse','HEAD').decode().strip()\n",'')
  m=types.ModuleType('exact_v3_pid_fixture');m.__file__=str(path);m.__dict__.update(d=old,REPO=REPO,REF=REF);exec(compile(text,str(path),'exec'),m.__dict__);m.Tests.setUpClass();cls.fixtureV3=m.Tests()
 def header(self,platform=7,cpu=0x0100000c,minimum=None,sdk=None):
  v=self.ns.MINSDK
  return struct.pack('<IiiIIIII',0xfeedfacf,cpu,0,2,1,24,0,0)+struct.pack('<IIIIII',0x32,24,platform,v if minimum is None else minimum,v if sdk is None else sdk,0)
 def artifact(self,work,platform=7):
  h=self.header(platform)
  return dict(path=str(self.process.artifact_path(work,self.a)),sha256='a'*64,bytes=4096,header=dict(base64=base64.b64encode(h).decode(),bytes=len(h),sha256=d.sha(h)),abi=dict(platform='iOS-simulator',cpu='arm64',minimumOS='27.3',sdk='27.3'))
 def command(self,label,argv,t,stdout='',stderr=''):
  return dict(label=label,argv=argv,timeoutSeconds=t,status='returned',code=0,stdout=stdout,stderr=stderr,jsonState='not-requested',json=None)
 def fixture(self,variant='matched',active=False,cleanup=True,boot='timeout',help_ok=True,abi_ok=True):
  a,p=self.a,self.process
  old,rows,tool=self.fixtureV3.fiesta(variant,active=active,cleanup=cleanup,boot=boot);rows=copy.deepcopy(rows);out=[];work=app=None
  for row in rows:
   if 'argv' in row:
    row['argv']=[x.replace(self.old.NAME,d.NAME) for x in row['argv']];row['stdout']=row['stdout'].replace(self.old.NAME,d.NAME)
   if row.get('json') is not None:row['json']=a.blob(row['json']['raw'].replace(self.old.NAME,d.NAME).encode())
   if row.get('label')=='fresh-apps':
    out.append(self.command('probe-spawn-help',['xcrun','simctl','help','spawn'],20,HELP if help_ok else 'Usage: simctl spawn <device> unknown\n'))
    if not help_ok:break
   if 'appWork' in row:work=row['appWork']['path']
   if row.get('label')=='probe-host-process-compile':row['label']='probe-simulator-process-compile';row['argv']=p.compile_args(work,a)
   if 'hostProcessArtifact' in row:
    row={'simulatorProcessArtifact':self.artifact(work,7 if abi_ok else 1)}
    out.append(row)
    if not abi_ok:break
    continue
   if row.get('label')=='probe-installed-container':app=Path(row['stdout'].strip())
   if 'processSample' in row:row['processSample']['argv']=p.sample_argv(work,app,42,UID,a)
   out.append(row)
  driver=self.n.Replay(out,dict(udid=UID,deviceCreated=True,cleanupReport=old['cleanupReport']))
  r=self.n.plan(self.m,driver,True);self.assertEqual(driver.i,len(out));return r,out,tool
 def test_exact_spawn_help_and_simulator_abi_gate(self):
  q=self.command('probe-spawn-help',['xcrun','simctl','help','spawn'],20,HELP)
  self.assertTrue(self.ns.help_review(q,self.n)['explicitDeviceExecutablePathAndArguments'])
  for text in ('Usage: simctl spawn <device>','Usage: simctl spawn <device> <some name> [<args>...]','Usage: simctl spawn <device> <path to executable>','Usage: simctl spawn <device> <path to executable> [<args>...]\nUsage: other'):
   with self.assertRaises((ValueError,RuntimeError)):self.ns.help_review(self.command('probe-spawn-help',['xcrun','simctl','help','spawn'],20,text),self.n)
  self.assertEqual(self.ns.mach_header(self.header())['platform'],'iOS-simulator')
  for h in (self.header(1),self.header(cpu=0x01000007),self.header(minimum=1),self.header(sdk=1),self.header()[:-1],self.header()+b'extra'):
   with self.assertRaises(ValueError):self.ns.mach_header(h)
  for mode in ('help','abi'):
   r,rows,tool=self.fixture(help_ok=mode!='help',abi_ok=mode!='abi');x=self.n.replay(self.m,r,rows,tool)
   self.assertFalse(x['appInstallReturnedZero']);self.assertFalse(x['appLaunchReturnedPID']);self.assertIsNone(x['processObservation']);self.assertFalse(x['postTimeoutProbeAppForegroundObserved'])
   self.assertFalse(any('processSample' in q for q in rows))
 def test_explicit_owned_spawn_context_no_new_readiness(self):
  for variant in ('matched','exited','unknown','mismatch','reused','unobserved'):
   r,rows,tool=self.fixture(variant);x=self.n.replay(self.m,r,rows,tool);p=x['processObservation']
   self.assertEqual(p['queryContext'],'explicit-owned-uuid-simulator-spawn');self.assertEqual(x['namespaceCause'],'not-established');self.assertFalse(x['foregroundProofFromPID']);self.assertFalse(x['productAppReadiness']);self.assertFalse(x['postTimeoutProbeAppForegroundObserved'])
   for q in rows:
    if 'processSample' in q:
     cmd=q['processSample']['argv'];self.assertEqual(cmd[:4],['xcrun','simctl','spawn',UID]);self.assertEqual(cmd[5],'42');self.assertTrue(cmd[4].startswith('/'));self.assertTrue(cmd[6].endswith('/DuoBootCapabilityProbe.app/DuoBootCapabilityProbe'));self.assertEqual(len(cmd),7)
 def test_original_window_and_source_scope(self):
  old,t,pt,ns=d.previous(REPO,REF);q=d.derive(t)
  for token in ("SIM+['launch',uid,BUNDLE,'--duo-boot-probe-nonce',nonce(uid)]","SIM+['install',uid,str(p)],60","marker_value(marker,data,uid,pid)","window['deadlineMonotonic']"):
   self.assertEqual(q.count(token),t.count(token),token)
  self.assertEqual(self.process.WAIT,10);self.assertEqual(self.process.SECONDS,2)
  self.assertEqual((self.a.HERE/'AppDelegate.swift').read_bytes(),(REPO/'ci/duo-post-timeout-app-stages-v2-draft/AppDelegate.swift').read_bytes())
  self.assertEqual(self.a.PROBE_C.read_bytes(),(REPO/d.C_SOURCE).read_bytes())
  for variant in ('late','skip'):
   r,rows,tool=self.fixture(variant,active=True);x=self.n.replay(self.m,r,rows,tool)
   self.assertLess(x['markerWindowObservation']['availableMarkerWaitSeconds'],1)
   if variant=='late':self.assertFalse(x['postTimeoutProbeAppForegroundObserved'])
  r,rows,tool=self.fixture(boot='success');x=self.n.replay(self.m,r,rows,tool)
  self.assertTrue(x['bootstatusSucceeded']);self.assertIsNone(x['spawnHelpObservation']);self.assertIsNone(x['processObservation'])
 def test_replay_rejects_target_path_pid_and_abi_tamper(self):
  r,rows,tool=self.fixture('matched')
  for mode in ('uid','path','pid','abi','hash','help','missing','budget'):
   rr=copy.deepcopy(r);rs=copy.deepcopy(rows);q=next(x['processSample'] for x in rs if 'processSample' in x)
   if mode=='uid':q['argv'][3]='12345678-9ABC-4DEF-8012-3456789ABCD0'
   elif mode=='path':q['argv'][6]='/tmp/unowned'
   elif mode=='pid':q['argv'][5]='43'
   elif mode=='budget':q['timeoutSeconds']=3
   elif mode=='abi':next(x['simulatorProcessArtifact'] for x in rs if 'simulatorProcessArtifact' in x)['abi']['platform']='macOS'
   elif mode=='hash':next(x['simulatorProcessArtifact'] for x in rs if 'simulatorProcessArtifact' in x)['header']['sha256']='0'*64
   elif mode=='help':next(x for x in rs if x.get('label')=='probe-spawn-help')['stdout']='Usage: simctl spawn unknown'
   else:rs=[x for x in rs if x.get('label')!='probe-spawn-help']
   with self.subTest(mode=mode),self.assertRaises((ValueError,RuntimeError,KeyError)):self.n.replay(self.m,rr,rs,tool)
if __name__=='__main__':unittest.main()
