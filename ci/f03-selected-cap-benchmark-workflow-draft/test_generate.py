"""Actual local shallow source preflight, no native/age execution."""
import os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();INPUT_PARENT=sys.argv.pop(1);PARENT=INPUT_PARENT;HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  global PARENT
  cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/'repo'
  sp.run(['git','clone','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);cls.git('checkout','--detach',PARENT)
  cls.git('config','user.name','Offline F03');cls.git('config','user.email','offline@example.invalid')
  folder=cls.repo/g.DIR;folder.mkdir(exist_ok=True)
  for n in g.FILES:shutil.copyfile(HERE/n,folder/n)
  if cls.git('status','--porcelain','--untracked-files=all','--',g.DIR):cls.git('add',g.DIR);cls.git('commit','-qm','offline selected-cap outer source')
  PARENT=cls.git('rev-parse','HEAD')
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @classmethod
 def git(cls,*a,data=None):return sp.check_output(['git','-C',str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
 def commit(self,parent,files,message):
  self.git('read-tree',parent)
  for path,raw,mode in files:
   oid=self.git('hash-object','-w','--stdin',data=raw);self.git('update-index','--add','--cacheinfo',f'{mode},{oid},{path}')
  return self.git('commit-tree',self.git('write-tree'),'-p',parent,'-m',message)
 def activate(self,raw=None,extra=(),message=g.MESSAGE,mode='100644'):
  raw=g.render(self.repo,PARENT)[0].encode() if raw is None else raw
  return self.commit(PARENT,[(g.NEW,raw,mode),*extra],message)
 def test_scope_and_identity(self):
  raw,pins,counts=g.render(self.repo,PARENT);head=self.activate();g.verify(self.repo,PARENT,head)
  self.assertGreaterEqual(len(pins),140);self.assertLess(max(counts.values())+8,512)
  wf=yaml.safe_load(raw);job=wf['jobs']['verify'];steps=job['steps'];run=steps[0]['run']
  self.assertEqual(wf['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]});self.assertEqual(wf['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False})
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],40);self.assertIn(g.MESSAGE,job['if']);self.assertIn("github.run_attempt == '1'",job['if'])
  self.assertIn(g.DIR+'/invoke.py --repo',run);self.assertIn('F03_SELECTED_CAP_BENCHMARK',run);self.assertNotIn('simctl',run);self.assertNotIn('xcodegen',run);self.assertNotIn('downloadPlatform',run)
  self.assertEqual(steps[1]['id'],'transfer_ciphertext');self.assertIn('outputs',steps[2]['env']['TRANSFER_DIGEST']);self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/f03-selected-bench-transfer-${{ github.run_id }}/diagnostics.age')
  for step in (steps[0],steps[2],steps[3]):sp.run(['bash','-n'],input=step['run'].encode(),check=True)
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('invoke.py --repo','receipt.py --repo').encode()}):
   with self.assertRaises(ValueError):g.verify(self.repo,PARENT,self.activate(**opts))
  with self.assertRaises(ValueError):g.render(self.repo,head)
  with self.assertRaises(ValueError):g.render(self.repo,self.commit(PARENT,[('ci/f03-selected-cap-benchmark-draft/driver.py',b'drift','100644')],'drift'))
 def test_actual_shallow_and_no_native(self):
  head=self.activate();self.git('update-ref','refs/heads/offline-f03',head)
  raw,_,counts=g.render(self.repo,PARENT);run=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];body=run.split('phase=ENCRYPTOR\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  for depth in (512,64):
   with tempfile.TemporaryDirectory() as d:
    root=Path(d);fake=root/'fake';fake.mkdir();sent=root/'SENTINEL';runner=root/'runner';runner.mkdir()
    for n in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
     p=fake/n;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,GITHUB_RUN_ID='123',PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    x=sp.run(['bash','-c',body.replace('--depth=512','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=240)
    self.assertEqual(x.returncode==0,depth==512,x.stdout+x.stderr);self.assertEqual('F03 SELECTED CAP BENCHMARK SOURCE ONLY OK' in x.stdout,depth==512);self.assertFalse(sent.exists(),'native/age before toolchain')
 def test_transfer_outcome_cleanup(self):
  steps=yaml.safe_load(g.render(self.repo,PARENT)[0])['jobs']['verify']['steps'];shell=steps[2]['run']
  with tempfile.TemporaryDirectory() as root:
   for outcome,ident,digest in [('success','123','a'*64),('failure','123','a'*64),('success','','a'*64),('success','123','bad')]:
    env=dict(os.environ,RUNNER_TEMP=root,GITHUB_RUN_ID='123',TRANSFER_OUTCOME=outcome,TRANSFER_ID=ident,TRANSFER_DIGEST=digest)
    self.assertEqual(sp.run(['bash','-c',shell],env=env).returncode==0,outcome=='success' and ident=='123' and digest=='a'*64)
   (Path(root)/'f03-selected-bench-failed-123').touch()
   env=dict(os.environ,RUNNER_TEMP=root,GITHUB_RUN_ID='123',TRANSFER_OUTCOME='success',TRANSFER_ID='123',TRANSFER_DIGEST='a'*64)
   self.assertNotEqual(sp.run(['bash','-c',shell],env=env).returncode,0)
   own=Path(root)/'f03-selected-bench-transfer-123';own.mkdir();(own/'diagnostics.age').write_bytes(b'synthetic')
   other=Path(root)/'f03-selected-bench-transfer-456';other.mkdir();(other/'diagnostics.age').write_bytes(b'untouched')
   sp.run(['bash','-c',steps[3]['run']],env=env,check=True);self.assertFalse(own.exists());self.assertEqual((other/'diagnostics.age').read_bytes(),b'untouched')
if __name__=='__main__':unittest.main()
