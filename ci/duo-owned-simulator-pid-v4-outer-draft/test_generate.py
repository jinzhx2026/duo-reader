"""Exact synthetic local child and actual shallow pretoolchain checks; no native."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate as g,finalize as f
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/'repo'
  sp.run(['git','clone','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
  cls.git('config','user.name','Offline Duo rebind');cls.git('config','user.email','offline@example.invalid')
  if not g.row(cls.repo,PARENT,g.DIR):
   cls.parent=cls.commit(PARENT,[(g.DIR+'/'+n,(HERE/n).read_bytes(),'100644') for n in g.FILES],'offline exact renderer package')
  else:cls.parent=PARENT
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @classmethod
 def git(cls,*a,data=None):return sp.check_output(['git','-C',str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
 @classmethod
 def commit(cls,parent,files,message):
  cls.git('read-tree',parent)
  for path,raw,mode in files:
   oid=cls.git('hash-object','-w','--stdin',data=raw);cls.git('update-index','--add','--cacheinfo',f'{mode},{oid},{path}')
  return cls.git('commit-tree',cls.git('write-tree'),'-p',parent,'-m',message)
 def child(self,parent=None,raw=None,extra=(),message=g.MESSAGE,mode='100644'):
  parent=self.parent if parent is None else parent
  raw=g.render(self.repo,parent)[0].encode() if raw is None else raw
  return self.commit(parent,[(g.NEW,raw,mode),*extra],message)
 def test_exact_scope_and_no_duplicate(self):
  raw,pins,counts=g.render(self.repo,self.parent);head=self.child();g.verify(self.repo,self.parent,head)
  self.assertEqual(len(pins),96);self.assertEqual(len(counts),34);self.assertLess(max(counts.values())+8,1024)
  wf=yaml.safe_load(raw);job=wf['jobs']['verify'];steps=job['steps'];run=steps[0]['run']
  self.assertEqual(wf['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]})
  self.assertEqual(wf['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False});self.assertEqual(wf['permissions'],{})
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],48)
  self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn(self.parent,job['if'])
  self.assertEqual(run.count('ci/duo-owned-simulator-pid-v4-draft/diagnostic.py run --repo'),1)
  self.assertIn('export TMPDIR="$temp"',run);self.assertIn('runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"',run);self.assertIn('--depth=1024',run);self.assertGreaterEqual(max(counts.values())+8,512)
  self.assertNotIn('downloadComponent',run);self.assertNotIn('downloadPlatform',run);self.assertNotIn('recordVideo',run)
  self.assertEqual(steps[1]['with']['path'],'$'+'{{ runner.temp }}/duo-owned-simulator-pid-v4-transfer-$'+'{{ github.run_id }}/object.age')
  for s in (steps[0],steps[2],steps[3]):sp.run(['bash','-n'],input=s['run'].encode(),check=True)
  self.assertEqual(run.count('c.xcode();c.generator_fetch();c.generator_install()'),1)
  self.assertIn('PATH="$temp/xcodegen-dist/xcodegen/bin:$PATH"',run)
  self.assertIn('if [[ "$host_rc" = 0 ]]; then',run)
  self.assertEqual(run.count('ci/d09/seal.py fail '),1)
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('diagnostic.py run --repo','fake.py run --repo').encode()}):
   with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.child(**opts))
  with self.assertRaises(ValueError):g.render(self.repo,head)
  for path in (g.OLD,g.SOURCE+'/diagnostic.py',g.SOURCE+'/namespace_probe.py',g.OLD_SOURCE+'/diagnostic.py','ci/compile_inner_ticks.py',g.OLD_OUTER+'/generate.py','DuoReader/ReaderScreen.swift',g.DIR+'/extra.py'):
   with self.subTest(path=path),self.assertRaises(ValueError):g.render(self.repo,self.commit(self.parent,[(path,b'drift','100644')],'drift'))
 def test_private_finalizer_and_exact_receipt_scope(self):
  head=self.child();self.git('checkout','--detach',head);self.git('reset','--hard',head);m=f.load(self.repo,head)
  f.verify_identity(self.repo,head,head)
  with self.assertRaises(ValueError):f.verify_identity(self.repo,g.ACT,g.ACT)
  src=m.source(self.repo,head);report=src.base(False);report['blocker']='RuntimeError'
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve()
   def write(n,b):p=root/n;p.write_bytes(b);p.chmod(0o600)
   def manifest():
    data={p.name:p.read_bytes() for p in root.iterdir() if p.name!='manifest.json'}
    write('manifest.json',m.canon(dict(version='D09-1',result='fail',run='123',commit=head,files={k:m.meta(v) for k,v in data.items()},missing=sorted(m.D09-set(data)))))
   raw=m.canon(report);log=m.canon({'postTimeoutAppProbe':report})+b'\n'
   write('checks.json',raw);write('run.log',log)
   self.assertEqual(m.prepare(self.repo,head,root,2),'source-diagnostic-replayed');self.assertEqual((root/'run.log').read_bytes(),log)
   manifest();result=m.classify(self.repo,head,root,'123',head);self.assertFalse(result['postTimeoutProbeAppForegroundObserved']);self.assertFalse(result['capabilityPass']);self.assertFalse(result['bootstatusSucceeded'])
   # Exact frozen positive synthetic fixture; authenticated replay only.
   import types,importlib.util
   p=self.repo/g.SOURCE/'diagnostic.py';spec=importlib.util.spec_from_file_location('diagnostic',p);diag=importlib.util.module_from_spec(spec);spec.loader.exec_module(diag)
   previous=sys.modules.get('diagnostic');argv=sys.argv[:]
   try:
    sys.modules['diagnostic']=diag;sys.argv=['test_namespace.py',str(self.repo)]
    path=self.repo/g.SOURCE/'test_namespace.py';fixture=types.ModuleType('exact_timeout_app_synthetic');fixture.__file__=str(path);exec(compile(path.read_bytes(),str(path),'exec'),fixture.__dict__);fixture.Tests.setUpClass();r,rows,tool=fixture.Tests().fixture('matched',active=True)
   finally:
    sys.argv[:]=argv
    if previous is None:sys.modules.pop('diagnostic',None)
    else:sys.modules['diagnostic']=previous
   (root/'manifest.json').unlink();write('checks.json',m.canon(r));write('run.log',b''.join(m.canon(x)+b'\n' for x in rows+[{'postTimeoutAppProbe':r}]));write('toolchain.txt',tool)
   self.assertEqual(m.prepare(self.repo,head,root,2),'source-diagnostic-replayed');manifest();result=m.classify(self.repo,head,root,'123',head);self.assertTrue(result['postTimeoutProbeAppForegroundObserved']);self.assertFalse(result['bootstatusSucceeded']);self.assertFalse(result['productAppReadiness']);self.assertFalse(result['capabilityPass']);self.assertEqual(result['processObservation']['causeOfMissingForegroundMarker'],'not-established');self.assertFalse(result['foregroundProofFromPID'])

   r,rows,tool=fixture.Tests().fixture('matched',active=False)
   (root/'manifest.json').unlink();write('checks.json',m.canon(r));write('run.log',b''.join(m.canon(x)+b'\n' for x in rows+[{'postTimeoutAppProbe':r}]));write('toolchain.txt',tool)
   self.assertEqual(m.prepare(self.repo,head,root,2),'source-diagnostic-replayed');manifest();result=m.classify(self.repo,head,root,'123',head);self.assertTrue(result['processObservation']['positiveMatchedCPUCounterObserved']);self.assertEqual(result['processObservation']['queryContext'],'explicit-owned-uuid-simulator-spawn');self.assertEqual(result['namespaceCause'],'not-established');self.assertFalse(result['postTimeoutProbeAppForegroundObserved']);self.assertFalse(result['foregroundProofFromPID']);self.assertFalse(result['productAppReadiness'])
   (root/'manifest.json').unlink();write('run.log',b'raw interrupted');write('checks.json',b'{incomplete')
   self.assertEqual(m.prepare(self.repo,head,root,143),'outer-incomplete-no-capability-proof');self.assertTrue((root/'run.log').read_bytes().startswith(b'raw interrupted'));self.assertEqual((root/'checks.json').read_bytes(),b'{incomplete')
   manifest();result=m.classify(self.repo,head,root,'123',head);self.assertFalse(result['capabilityPass']);self.assertFalse(result['strictCleanup']);self.assertEqual(result['classification'],'outer-incomplete-no-capability-proof')
 def test_actual_shallow_pretoolchain(self):
  raw,_,counts=g.render(self.repo,self.parent);self.assertGreater(max(counts.values()),256)
  head=self.child();g.verify(self.repo,self.parent,head);self.git('update-ref','refs/heads/offline-v7-bind',head)
  run=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];body=run.split('export DEVELOPER_DIR=',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  for depth in (1024,512,256,64):
   with self.subTest(depth=depth),tempfile.TemporaryDirectory() as d:
    root=Path(d).resolve();fake=root/'fake';fake.mkdir();sent=root/'SENTINEL';real=root/'runner-physical';real.mkdir();runner=root/'runner-link';runner.symlink_to(real,target_is_directory=True)
    for n in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
     p=fake/n;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,GITHUB_RUN_ID='123',PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    x=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=360)
    self.assertEqual(x.returncode==0,depth==1024,x.stdout+x.stderr);self.assertFalse(sent.exists(),'native/age before toolchain')
    self.assertFalse(any(x.name.startswith('duo-owned-simulator-pid-v4.') for x in real.iterdir()))
 def test_transfer_always_red_and_exact_cleanup(self):
  steps=yaml.safe_load(g.render(self.repo,self.parent)[0])['jobs']['verify']['steps']
  for outcome,ident,digest in [('success','123','a'*64),('failure','123','a'*64),('success','','a'*64),('success','123','bad')]:
   env=dict(os.environ,TRANSFER_OUTCOME=outcome,TRANSFER_ID=ident,TRANSFER_DIGEST=digest)
   self.assertNotEqual(sp.run(['bash','-c',steps[2]['run']],env=env).returncode,0)
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);owned=root/'duo-owned-simulator-pid-v4-transfer-123';owned.mkdir();(owned/'object.age').write_bytes(b'synthetic')
   other=root/'duo-owned-simulator-pid-v4-transfer-456';other.mkdir();(other/'object.age').write_bytes(b'untouched')
   prior=root/'duo-owned-pid-post-hinge-timeout-transfer-123';prior.mkdir();(prior/'object.age').write_bytes(b'prior')
   env=dict(os.environ,RUNNER_TEMP=d,GITHUB_RUN_ID='123')
   sp.run(['bash','-c',steps[3]['run']],env=env,check=True)
   self.assertFalse(owned.exists());self.assertEqual((other/'object.age').read_bytes(),b'untouched');self.assertEqual((prior/'object.age').read_bytes(),b'prior')
if __name__=='__main__':unittest.main()
