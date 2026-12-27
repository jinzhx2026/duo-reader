"""Actual disposable shallow pretoolchain, exact workflow and transfer scope."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/'repo'
  sp.run(['git','clone','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
  cls.git('config','user.name','Offline migration V2 outer');cls.git('config','user.email','offline@example.invalid')
  cls.parent=cls.commit(PARENT,[(g.DIR+'/'+n,(HERE/n).read_bytes(),'100644') for n in g.FILES],'offline exact renderer package') if not g.row(cls.repo,PARENT,g.DIR) else PARENT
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
 def child(self,raw=None,extra=(),message=g.MESSAGE,mode='100644'):
  raw=g.render(self.repo,self.parent)[0].encode() if raw is None else raw
  return self.commit(self.parent,[(g.NEW,raw,mode),*extra],message)
 def test_exact_scope_and_mutations(self):
  raw,pins,counts=g.render(self.repo,self.parent);head=self.child();g.verify(self.repo,self.parent,head)
  self.assertEqual(len(counts),20);self.assertEqual(len(pins),71);self.assertLess(max(counts.values())+8,512)
  wf=yaml.safe_load(raw);job=wf['jobs']['verify'];steps=job['steps'];run=steps[0]['run']
  self.assertEqual(wf['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]})
  self.assertEqual(wf['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False});self.assertEqual(wf['permissions'],{})
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],120)
  self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn(self.parent,job['if']);self.assertIn(g.FREEZE,run);self.assertIn('setupLedger',run);self.assertIn(g.SOURCE+'/test_preflight.py',run)
  self.assertEqual(run.count('diagnostic.diagnostic('),1)
  for term in (g.SCHEMA,g.SCOPE,g.FREEZE,g.MARKER,g.STATIC,'0<s.st_size<=8<<20','9437184','--depth=512','genuine'):
   if term=='genuine':self.assertIn(term.lower(),raw.lower())
   else:self.assertIn(term,run)
  for term in ('invoke.py --repo','downloadPlatform','Benchmark.swift','test_execution.py "$PWD" -q','recordingAttempted=True'):
   self.assertNotIn(term,run)
  self.assertEqual(steps[1]['with']['path'],'$'+'{{ runner.temp }}/'+g.NAMESPACE+'-transfer-$'+'{{ github.run_id }}/diagnostics.age')
  for step in (steps[0],steps[2],steps[3]):sp.run(['bash','-n'],input=step['run'].encode(),check=True)
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('diagnostic.diagnostic','diagnostic.fake').encode()}):
   with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.child(**opts))
  with self.assertRaises(ValueError):g.render(self.repo,head)
  for p in (g.OLD,g.SOURCE+'/diagnostic.py',g.SOURCE+'/test_preflight.py',g.SOURCE+'/receipt.py','ci/f02-f03-files-migration-native-draft/lifecycle.py','ci/f02-f03-files-migration-draft/MigrationRoute.swift.in','DuoReader/CollectionPassages.swift',g.DIR+'/extra.py'):
   with self.subTest(path=p),self.assertRaises(ValueError):g.render(self.repo,self.commit(self.parent,[(p,b'drift','100644')],'drift'))
 def test_actual_shallow_pretoolchain(self):
  raw,_,counts=g.render(self.repo,self.parent);self.assertGreater(max(counts.values()),256)
  head=self.child();g.verify(self.repo,self.parent,head);self.git('update-ref','refs/heads/offline-migration-v2',head)
  run=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];body=run.split('phase=ENCRYPTOR',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  for depth in (512,256,64):
   with self.subTest(depth=depth),tempfile.TemporaryDirectory() as d:
    root=Path(d).resolve();fake=root/'fake';fake.mkdir();sent=root/'SENTINEL';real=root/'runner-physical';real.mkdir();runner=root/'runner-link';runner.symlink_to(real,target_is_directory=True)
    for n in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
     p=fake/n;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,GITHUB_RUN_ID='123',PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    x=sp.run(['bash','-c',body.replace('--depth=512','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=360)
    self.assertEqual(x.returncode==0,depth==512,x.stdout+x.stderr);self.assertEqual(g.STATIC in x.stdout,depth==512);self.assertFalse(sent.exists(),'no native/compiler/age before toolchain')
    self.assertFalse(any(p.name.startswith(g.NAMESPACE+'.') for p in real.iterdir()))
 def test_transfer_intentionally_red_and_cleanup(self):
  steps=yaml.safe_load(g.render(self.repo,self.parent)[0])['jobs']['verify']['steps']
  self.assertIn('exit 1',steps[2]['run']);self.assertIn('test "$TRANSFER_OUTCOME" = success',steps[2]['run'])
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);owned=root/(g.NAMESPACE+'-transfer-123');owned.mkdir();(owned/'diagnostics.age').write_bytes(b'synthetic')
   other=root/(g.NAMESPACE+'-transfer-456');other.mkdir();(other/'diagnostics.age').write_bytes(b'untouched')
   prior=root/'f02-f03-real-files-migration-state-v1-transfer-123';prior.mkdir();(prior/'diagnostics.age').write_bytes(b'prior')
   for outcome,ident,digest in [('success','123','a'*64),('failure','123','a'*64),('success','','a'*64),('success','123','bad')]:
    env=dict(os.environ,RUNNER_TEMP=d,GITHUB_RUN_ID='123',TRANSFER_OUTCOME=outcome,TRANSFER_ID=ident,TRANSFER_DIGEST=digest)
    self.assertNotEqual(sp.run(['bash','-c',steps[2]['run']],env=env).returncode,0)
   env=dict(os.environ,RUNNER_TEMP=d,GITHUB_RUN_ID='123');sp.run(['bash','-c',steps[3]['run']],env=env,check=True)
   self.assertFalse(owned.exists());self.assertEqual((other/'diagnostics.age').read_bytes(),b'untouched');self.assertEqual((prior/'diagnostics.age').read_bytes(),b'prior')
if __name__=='__main__':unittest.main()
