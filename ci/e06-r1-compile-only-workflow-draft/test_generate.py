"""Actual shallow pretoolchain and exact compile-only outer scope tests; no native."""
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
  cls.git('config','user.name','Offline E06 R1 compile outer');cls.git('config','user.email','offline@example.invalid')
  if not g.row(cls.repo,PARENT,g.DIR):cls.parent=cls.commit(PARENT,[(g.DIR+'/'+n,(HERE/n).read_bytes(),'100644') for n in g.FILES],'offline exact renderer package')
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
  self.assertGreaterEqual(len(pins),150);self.assertGreaterEqual(len(counts),12);self.assertLess(max(counts.values())+8,1024)
  wf=yaml.safe_load(raw);job=wf['jobs']['verify'];steps=job['steps'];run=steps[0]['run']
  self.assertEqual(wf['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]})
  self.assertEqual(wf['concurrency'],{'group':'duo-f04-independent-host-273','cancel-in-progress':False});self.assertEqual(wf['permissions'],{})
  self.assertIn('github.event.repository.private == false',job['if'])
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],60)
  self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn(self.parent,job['if'])
  self.assertEqual(run.count(g.SOURCE+'/invoke.py --repo'),1);self.assertIn(g.SOURCE+'/test_execution.py "$PWD" -q',run)
  self.assertIn('runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"',run);self.assertIn('--depth=1024',run)
  self.assertIn('0<s.st_size<=4<<20',run);self.assertIn('5242880',run);self.assertIn(g.SCHEMA,run)
  self.assertIn(g.R1_FREEZE,run);self.assertIn(g.STATIC,run);self.assertIn(g.MARKER,run);self.assertNotIn('F02-F03-MINIMAL-APP-COMPILE-2',run.split('phase=SOURCE_STATIC')[1])
  for term in ('simctl','test-without-building','downloadPlatform','Benchmark.swift','host-execution-v2-draft/test_execution.py','host-execution-v2-draft/invoke.py --repo'):
   self.assertNotIn(term,run.split("phase=SOURCE_STATIC")[1])
  self.assertEqual(steps[1]['with']['path'],'$'+'{{ runner.temp }}/'+g.NAMESPACE+'-transfer-$'+'{{ github.run_id }}/diagnostics.age')
  for step in (steps[0],steps[2],steps[3]):sp.run(['bash','-n'],input=step['run'].encode(),check=True)
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('invoke.py --repo','fake.py --repo').encode()}):
   with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.child(**opts))
  with self.assertRaises(ValueError):g.render(self.repo,head)
  for n in (g.OLD,g.R1+'/prepare.py',g.E06_GEN,g.SOURCE+'/scope.py',g.SOURCE+'/invoke.py',g.SOURCE+'/receipt.py','DuoReader/CollectionPassages.swift',g.DIR+'/extra.py'):
   with self.subTest(path=n),self.assertRaises(ValueError):g.render(self.repo,self.commit(self.parent,[(n,b'drift','100644')],'drift'))
 def test_actual_shallow_pretoolchain(self):
  raw,_,counts=g.render(self.repo,self.parent);self.assertGreater(max(counts.values()),512)
  head=self.child();g.verify(self.repo,self.parent,head);self.git('update-ref','refs/heads/offline-minimal-compile',head)
  run=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];body=run.split('phase=ENCRYPTOR',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  for depth in (1024,512,256,64):
   with self.subTest(depth=depth),tempfile.TemporaryDirectory() as d:
    root=Path(d).resolve();fake=root/'fake';fake.mkdir();sent=root/'SENTINEL';real=root/'runner-physical';real.mkdir();runner=root/'runner-link';runner.symlink_to(real,target_is_directory=True)
    for n in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
     p=fake/n;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,GITHUB_RUN_ID='123',PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None);env.pop('E06_TEST_AGE',None);env.pop('E06_TEST_AGE_KEYGEN',None)
    x=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=360)
    self.assertEqual(x.returncode==0,depth==1024,x.stdout+x.stderr);self.assertEqual(g.STATIC in x.stdout,depth==1024);self.assertFalse(sent.exists(),'actual compiler/age before toolchain')
    self.assertFalse(any(p.name.startswith(g.NAMESPACE+'.') for p in real.iterdir()))
 def test_transfer_outcome_cleanup(self):
  steps=yaml.safe_load(g.render(self.repo,self.parent)[0])['jobs']['verify']['steps']
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);owned=root/(g.NAMESPACE+'-transfer-123');owned.mkdir();(owned/'diagnostics.age').write_bytes(b'synthetic')
   other=root/(g.NAMESPACE+'-transfer-456');other.mkdir();(other/'diagnostics.age').write_bytes(b'untouched')
   prior=root/'f02-f03-minimal-app-compile-v1-transfer-123';prior.mkdir();(prior/'diagnostics.age').write_bytes(b'prior')
   mark=root/(g.NAMESPACE+'-failed-123');othermark=root/(g.NAMESPACE+'-failed-456');othermark.touch()
   for outcome,ident,digest,failed,want in [('success','123','a'*64,False,0),('success','123','a'*64,True,1),('failure','123','a'*64,False,1),('success','','a'*64,False,1),('success','123','bad',False,1)]:
    mark.unlink(missing_ok=True)
    if failed:mark.touch()
    env=dict(os.environ,RUNNER_TEMP=d,GITHUB_RUN_ID='123',TRANSFER_OUTCOME=outcome,TRANSFER_ID=ident,TRANSFER_DIGEST=digest)
    self.assertEqual(sp.run(['bash','-c',steps[2]['run']],env=env).returncode==0,want==0)
   mark.touch();env=dict(os.environ,RUNNER_TEMP=d,GITHUB_RUN_ID='123');sp.run(['bash','-c',steps[3]['run']],env=env,check=True)
   self.assertFalse(owned.exists());self.assertFalse(mark.exists());self.assertTrue(othermark.exists())
   self.assertEqual((other/'diagnostics.age').read_bytes(),b'untouched');self.assertEqual((prior/'diagnostics.age').read_bytes(),b'prior')
if __name__=='__main__':unittest.main()
