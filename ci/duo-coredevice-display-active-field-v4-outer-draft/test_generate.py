"""Offline exact V4 scope, actual shallow history, and private fail-only replay."""
import importlib.util,os,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
import generate as g,finalize as f
ROOT=Path.cwd().resolve()
def run(*a,**kw):return sp.run(a,check=True,stdout=sp.PIPE,stderr=sp.PIPE,**kw)
def git(p,*a):return run('git','-C',str(p),*a).stdout.decode().strip()
def private(root,name,raw):
 p=root/name;p.write_bytes(raw);p.chmod(0o600)
def manifest(m,root,ref,run_id):
 data={p.name:p.read_bytes() for p in root.iterdir() if p.name!='manifest.json'}
 private(root,'manifest.json',m.canon(dict(version='D09-1',result='fail',run=run_id,commit=ref,files={k:m.meta(v) for k,v in data.items()},missing=sorted(m.D09-set(data)))))
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.base=Path(cls.tmp.name).resolve();cls.repo=cls.base/'repo'
  run('git','clone','--shared','--no-checkout',str(ROOT),str(cls.repo));git(cls.repo,'checkout','--detach',g.FREEZE)
  (cls.repo/g.DIR).mkdir()
  for n in g.FILES:(cls.repo/g.DIR/n).write_bytes((Path(__file__).resolve().parent/n).read_bytes())
  git(cls.repo,'add',g.DIR);git(cls.repo,'-c','user.name=test','-c','user.email=test@example.invalid','commit','-m','synthetic V4 outer');cls.parent=git(cls.repo,'rev-parse','HEAD')
  cls.text,cls.pins,cls.counts=g.render(cls.repo,cls.parent);p=cls.repo/g.NEW;p.write_text(cls.text);p.chmod(0o644);git(cls.repo,'add',g.NEW);git(cls.repo,'-c','user.name=test','-c','user.email=test@example.invalid','commit','-m',g.MESSAGE);cls.head=git(cls.repo,'rev-parse','HEAD')
  cls.finalizer=f.load(cls.repo,cls.head)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def test_exact_single_child_and_no_extra_native_commands(self):
  g.verify(self.repo,self.parent,self.head);self.assertEqual(len(self.pins),47);self.assertEqual(len(self.counts),15);self.assertEqual(self.text.count(g.SOURCE+'/diagnostic.py run --repo'),1)
  for x in ('group: duo-d09-root-273','cancel-in-progress: false','timeout-minutes: 36','runs-on: xcode-27','retention-days: 1','ci/d09/seal.py fail','GITHUB_SHA="$GITHUB_SHA" GITHUB_RUN_ID="$GITHUB_RUN_ID"','COREDEVICE DISPLAY ACTIVE FIELD V4 CIPHERTEXT SHA256',g.DIR+'/finalize.py prepare'):
   self.assertIn(x,self.text)
  for x in ('simctl','downloadPlatform','downloadComponent','host_hardened.py 3>&-','devicectl device ','workflow_dispatch','recordVideo','age/age-keygen',g.OLD_SOURCE+'/diagnostic.py run'):
   self.assertNotIn(x,self.text)
  self.assertEqual(self.text.count('actions/upload-artifact@'),1)
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.parent)
  git(self.repo,'reset','--soft',self.parent);(self.repo/'extra').write_text('x');git(self.repo,'add','extra');git(self.repo,'-c','user.name=test','-c','user.email=test@example.invalid','commit','-m',g.MESSAGE)
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,git(self.repo,'rev-parse','HEAD'))
  git(self.repo,'reset','--hard',self.head)
 def test_actual_shallow512_physical_temp_and_smaller_reject(self):
  s=self.text.split('        run: |\n',1)[1].split('      - name:',1)[0];shell='\n'.join(l[10:] for l in s.splitlines())+'\n';run('bash','-n',input=shell.encode())
  prefix=shell.split('phase=ENCRYPTOR\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  physical=self.base/'runner';physical.mkdir();alias=self.base/'alias';alias.symlink_to(physical,target_is_directory=True)
  env=dict(os.environ,RUNNER_TEMP=str(alias),GITHUB_RUN_ID='123',GITHUB_SHA=self.head);run('bash','-c',prefix,env=env)
  self.assertTrue((physical/'coredevice-display-active-field-v4-transfer-123').is_dir());self.assertEqual(list(physical.glob('coredevice-display-active-field-v4.*')),[])
  for depth,n in ((256,'124'),(64,'125')):
   env['GITHUB_RUN_ID']=n;result=sp.run(['bash','-c',prefix.replace('--depth=512','--depth='+str(depth))],env=env,capture_output=True);self.assertNotEqual(result.returncode,0)
 def test_transfer_intentionally_red_and_exact_cleanup(self):
  s=self.text.split('      - name: Validate actual transfer',1)[1].split('      - name: Remove only this diagnostic transfer',1)[0].split('        run: |\n',1)[1]
  body='\n'.join(l[10:] for l in s.splitlines())+'\n';env=dict(os.environ,TRANSFER_OUTCOME='success',TRANSFER_ID='1',TRANSFER_DIGEST='a'*64)
  self.assertEqual(sp.run(['bash','-c',body],env=env,capture_output=True).returncode,1)
  self.assertNotEqual(sp.run(['bash','-c',body],env=dict(env,TRANSFER_OUTCOME='failure'),capture_output=True).returncode,0)
  root=self.base/'cleanup';root.mkdir();a=root/'coredevice-display-active-field-v4-transfer-1';a.mkdir();(a/'object.age').write_bytes(b'cipher');b=root/'unrelated';b.write_bytes(b'x')
  body=self.text.rsplit('        run: |\n',1)[1];body='\n'.join(l[10:] for l in body.splitlines())+'\n';run('bash','-c',body,env=dict(os.environ,RUNNER_TEMP=str(root),GITHUB_RUN_ID='1'));self.assertFalse(a.exists());self.assertEqual(b.read_bytes(),b'x')
 def test_exact_finalizer_and_source_blocked_proof_unchanged(self):
  m=self.finalizer;old=f.previous(self.repo,self.head);new=f.derive(old)
  reverted=new.replace(f.SOURCE,f.OLD_SOURCE).replace(f.SOURCE_SHA,f.OLD_SOURCE_SHA).replace(f.KIND,f.OLD_KIND).replace('coredevice_active_field_v4_frozen','coredevice_boot_observation_v3_frozen')
  self.assertEqual(reverted,old)
  source=m.source(self.repo,self.head);self.assertEqual(source.KIND,'duo-coredevice-display-active-field-v4')
  root=self.base/'normal';root.mkdir(mode=0o700);report=source.base(False);report['blocker']='RuntimeError'
  report_raw=m.canon(report);log=m.canon({'coredeviceDisplay':report})+b'\n';private(root,'checks.json',report_raw);private(root,'run.log',log)
  self.assertEqual(m.prepare(self.repo,self.head,root,2),'source-diagnostic-replayed')
  self.assertEqual((root/'checks.json').read_bytes(),report_raw);self.assertEqual((root/'run.log').read_bytes(),log)
  manifest(m,root,self.head,'123');result=m.classify(self.repo,self.head,root,'123',self.head);self.assertFalse(result['capabilityPass']);self.assertFalse(result['strictCleanup']);self.assertNotEqual(result['displayAttribution'],'bracketed-same-simulated-uuid-not-self-identifying');self.assertFalse(result['bootstatusSucceeded'])
 def test_both_uniform_variants_authenticated_replay_and_no_historical_promotion(self):
  # Reuse exact frozen V4 synthetic driver; no actual command or private
  # historical raw files in this fixture.
  path=self.repo/g.SOURCE/'diagnostic.py';spec=importlib.util.spec_from_file_location('diagnostic',path);d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
  previous=sys.modules.get('diagnostic');argv=sys.argv[:]
  try:
   sys.modules['diagnostic']=d;sys.argv=['test_active.py',str(self.repo)]
   p=self.repo/g.SOURCE/'test_active.py';t=types.ModuleType('exact_v4_synthetic_active_schema');t.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),t.__dict__)
   t.Tests.setUpClass();legacy=t.Tests().synthetic('legacy',boot='success');active=t.Tests().synthetic('active',boot='timeout',retry=True);blocked=t.Tests().synthetic('active',after='wrong-hardware-id')
  finally:
   sys.argv[:]=argv
   if previous is None:sys.modules.pop('diagnostic',None)
   else:sys.modules['diagnostic']=previous
  m=self.finalizer
  for variant,bundle in (('legacy',legacy),('active',active),('blocked',blocked)):
   report,rows,_,_,_,tool=bundle;root=self.base/variant;root.mkdir(mode=0o700)
   contents={'checks.json':m.canon(report),'run.log':b''.join(m.canon(x)+b'\n' for x in rows+[{'coredeviceDisplay':report}]),'toolchain.txt':tool}
   for k,v in contents.items():private(root,k,v)
   self.assertEqual(m.prepare(self.repo,self.head,root,2),'source-diagnostic-replayed')
   self.assertTrue(all((root/k).read_bytes()==v for k,v in contents.items()))
   manifest(m,root,self.head,'128');result=m.classify(self.repo,self.head,root,'128',self.head)
   self.assertTrue(result['strictCleanup']);self.assertFalse(result['capabilityPass']);self.assertFalse(result['mappingObserved']);self.assertFalse(result['displayObservation']['deviceSelfIdentifying'])
   self.assertEqual(result['displaySchema'],'observed-v6-699.4-integrated-displays'+('' if variant=='legacy' else '-active-field'))
   if variant=='legacy':self.assertTrue(all('active' not in x for x in result['displayObservation']['panels']))
   else:self.assertEqual([x['active'] for x in result['displayObservation']['panels']],[True,False])
   if variant=='blocked':self.assertEqual(result['displayAttribution'],'not-established');self.assertEqual(result['detailsAfterIdentity'],'different-returned-identity')
   else:self.assertEqual(result['displayAttribution'],'bracketed-same-simulated-uuid-not-self-identifying')
   if variant=='active':self.assertFalse(result['bootstatusSucceeded']);self.assertEqual(result['bootstatusOutcome'],'timeout-owned-child-exited')
  # A seemingly valid display schema is never enough without the actual
  # after-details row. Rehashed report/manifest must not promote history.
  report,rows,_,_,_,tool=active;root=self.base/'active';short=[x for x in rows if x['label']!='coredevice-details-after']
  private(root,'run.log',b''.join(m.canon(x)+b'\n' for x in short+[{'coredeviceDisplay':report}]))
  manifest(m,root,self.head,'128')
  with self.assertRaises(RuntimeError):m.classify(self.repo,self.head,root,'128',self.head)
  forged=dict(report,kind='duo-coredevice-display-boot-observation-v3')
  private(root,'checks.json',m.canon(forged));private(root,'run.log',b''.join(m.canon(x)+b'\n' for x in rows+[{'coredeviceDisplay':forged}]))
  manifest(m,root,self.head,'128')
  with self.assertRaises(RuntimeError):m.classify(self.repo,self.head,root,'128',self.head)
 def test_partial_fallback_preserves_bytes_and_rejects_tamper(self):
  m=self.finalizer
  for n,host_exit,partial in (('missing',2,{}),('partial',143,{'run.log':b'raw incomplete\nno final line','checks.json':b'{broken report','toolchain.txt':b''}),('replay',2,{'run.log':b'not a source log','checks.json':b'{}'})):
   root=self.base/n;root.mkdir(mode=0o700)
   for k,v in partial.items():private(root,k,v)
   self.assertEqual(m.prepare(self.repo,self.head,root,host_exit),'outer-incomplete-no-capability-proof')
   raw=(root/'run.log').read_bytes();self.assertTrue(raw.startswith(partial.get('run.log',b'')));self.assertIn(f.KIND.encode(),raw);self.assertNotIn(f.OLD_KIND.encode(),raw)
   if partial.get('checks.json'):self.assertEqual((root/'checks.json').read_bytes(),partial['checks.json'])
   manifest(m,root,self.head,'129');result=m.classify(self.repo,self.head,root,'129',self.head);self.assertEqual(result['classification'],'outer-incomplete-no-capability-proof');self.assertFalse(result['strictCleanup']);self.assertFalse(result['capabilityPass'])
   if partial.get('run.log'):
    private(root,'run.log',b'X'+raw[1:]);manifest(m,root,self.head,'129')
    with self.assertRaises(ValueError):m.classify(self.repo,self.head,root,'129',self.head)
if __name__=='__main__':unittest.main()
