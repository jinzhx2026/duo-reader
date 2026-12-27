"""Exact local shallow source preflight and scope/transfer negatives, no native."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/'repo'
  sp.run(['git','clone','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);cls.git('checkout','--detach',PARENT)
  cls.git('config','user.name','Offline D04 synthetic purge durability');cls.git('config','user.email','offline@example.invalid')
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
  self.assertGreater(len(pins),150);self.assertLess(max(counts.values())+8,1024)
  wf=yaml.safe_load(raw);job=wf['jobs']['verify'];steps=job['steps'];run=steps[0]['run']
  self.assertEqual(wf['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]});self.assertEqual(wf['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False})
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],120);self.assertIn(g.MESSAGE,job['if']);self.assertIn("github.run_attempt == '1'",job['if'])
  self.assertEqual(run.count(g.DIR+'/invoke.py --repo'),1);self.assertNotIn('python3 -B ci/d10-startup-catalog',run);self.assertIn('/ci/d09/seal.py" fail',run);self.assertIn('D04_FALLBACK',run);self.assertIn('D04_ALLOWLIST',run);self.assertNotIn('recordVideo',run);self.assertNotIn('downloadPlatform',run)
  for step in (steps[0],steps[2],steps[3]):sp.run(['bash','-n'],input=step['run'].encode(),check=True)
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('invoke.py --repo','diagnostic.py --repo').encode()}):
   with self.assertRaises(ValueError):g.verify(self.repo,PARENT,self.activate(**opts))
  with self.assertRaises(ValueError):g.render(self.repo,head)
  with self.assertRaises(ValueError):g.render(self.repo,self.commit(PARENT,[('ci/d04-purge-durability-native-draft/lifecycle.py',b'drift','100644')],'drift'))
 def test_actual_shallow_and_no_native(self):
  head=self.activate();self.git('update-ref','refs/heads/offline-d04-purge-durable',head)
  raw,_,counts=g.render(self.repo,PARENT);run=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];body=run.split('phase=ENCRYPTOR\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  for depth in (1024,512,256,64):
   with tempfile.TemporaryDirectory() as d:
    root=Path(d);fake=root/'fake';fake.mkdir();sent=root/'SENTINEL';physical=root/'physical';physical.mkdir();runner=root/'runner';runner.symlink_to(physical,target_is_directory=True)
    for n in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
     p=fake/n;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,GITHUB_RUN_ID='123',PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    x=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=600)
    self.assertEqual(x.returncode==0,depth==1024,x.stdout+x.stderr);self.assertEqual('D04 PURGE DURABILITY SOURCE REGRESSIONS OK' in x.stdout,depth==1024);self.assertFalse(sent.exists(),'native/age before toolchain');self.assertFalse(any(x.name.startswith('d04-purge-durable.') for x in physical.iterdir()))
 def test_always_red_and_transfer_cleanup(self):
  steps=yaml.safe_load(g.render(self.repo,PARENT)[0])['jobs']['verify']['steps'];shell=steps[2]['run']
  for outcome,ident,digest in [('success','123','a'*64),('failure','123','a'*64),('success','','a'*64),('success','123','bad')]:
   self.assertNotEqual(sp.run(['bash','-c',shell],env=dict(os.environ,TRANSFER_OUTCOME=outcome,TRANSFER_ID=ident,TRANSFER_DIGEST=digest)).returncode,0)
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);owned=root/'d04-purge-durable-transfer-123';owned.mkdir();(owned/'object.age').write_bytes(b'synthetic');other=root/'d04-purge-durable-transfer-456';other.mkdir();(other/'object.age').write_bytes(b'untouched')
   sp.run(['bash','-c',steps[3]['run']],env=dict(os.environ,RUNNER_TEMP=d,GITHUB_RUN_ID='123'),check=True);self.assertFalse(owned.exists());self.assertEqual((other/'object.age').read_bytes(),b'untouched')
if __name__=='__main__':unittest.main()
