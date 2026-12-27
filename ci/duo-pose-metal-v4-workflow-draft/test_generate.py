"""Actual local shallow pretoolchain and fail-only transfer controls. No native."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
sys.path.insert(0,str(Path(__file__).resolve().parent));import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/'repo'
  sp.run(['git','clone','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
  cls.git('config','user.name','Offline Duo stage0');cls.git('config','user.email','offline@example.invalid')
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @classmethod
 def git(cls,*a,data=None):return sp.check_output(['git','-C',str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
 def commit(self,parent,files,message):
  self.git('read-tree',parent)
  for path,raw,mode in files:
   oid=self.git('hash-object','-w','--stdin',data=raw);self.git('update-index','--add','--cacheinfo',f'{mode},{oid},{path}')
  return self.git('commit-tree',self.git('write-tree'),'-p',parent,'-m',message)
 def activate(self,raw=None,extra=(),message=g.MESSAGE,mode='100644',parent=PARENT):
  raw=g.render(self.repo,parent)[0].encode() if raw is None else raw
  return self.commit(parent,[(g.NEW,raw,mode),*extra],message)
 def test_scope(self):
  raw,pins,counts=g.render(self.repo,PARENT);head=self.activate();g.verify(self.repo,PARENT,head)
  self.assertEqual(len(pins),64+len(g.PINS));self.assertEqual(len(counts),19);self.assertLess(max(counts.values())+8,512)
  wf=yaml.safe_load(raw);job=wf['jobs']['verify'];steps=job['steps'];run=steps[0]['run']
  self.assertEqual(wf['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]});self.assertEqual(wf['permissions'],{});self.assertEqual(wf['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False})
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],g.JOB_MINUTES);self.assertIn(g.MESSAGE,job['if']);self.assertIn("github.run_attempt == '1'",job['if'])
  self.assertIn('ci/duo-pose-metal-toolchain-draft/run.py run 3>&-',run);self.assertIn('ci/d09/seal.py fail ',run);self.assertNotIn('recordVideo',run);self.assertNotIn('downloadPlatform',run);self.assertIn('duo-native-pose-mapping-metal-toolchain-v4',run);self.assertIn('ci/duo-pose-runtime-install-draft/test_runtime.py',run);self.assertIn('ci/duo-pose-afterboot-retry-draft/test_retry.py',run);self.assertIn('afterBootInventoryAttempts',run);self.assertIn('metalInstallAttempted',run);self.assertIn('ci/duo-pose-metal-toolchain-draft/test_metal.py',run);self.assertIn('export TMPDIR="$temp"',run);self.assertIn('temp=$(cd "$temp" && pwd -P)',run);self.assertNotIn('downloadComponent',run);self.assertIn('ci/duo-pose-mapping-preflight-draft/test_run.py',run)
  self.assertEqual(steps[1]['id'],'transfer_ciphertext');self.assertIn('outputs',steps[2]['env']['TRANSFER_DIGEST']);self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/duo-pose-metal-v4-transfer-${{ github.run_id }}/object.age')
  for step in (steps[0],steps[2],steps[3]):sp.run(['bash','-n'],input=step['run'].encode(),check=True)
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('run.py run 3>&-','decode.py 3>&-').encode()}):
   with self.assertRaises(ValueError):g.verify(self.repo,PARENT,self.activate(**opts))
  for path in list(pins)+[g.DIR+'/extra.py',g.SOURCE+'/extra.py','DuoReader/ReaderScreen.swift']:
   if path in (g.DIR+'/README.md',g.DIR+'/test_generate.py'):continue
   with self.subTest(path=path),self.assertRaises(ValueError):g.render(self.repo,self.commit(PARENT,[(path,b'drift','100644')],'drift'))
  with self.assertRaises(ValueError):g.render(self.repo,head)
 def test_actual_shallow_and_growth(self):
  for growth in (0,20):
   parent=PARENT;t=self.git('show','-s','--format=%T',parent)
   for _ in range(growth):parent=self.git('commit-tree',t,'-p',parent,'-m','offline growth')
   raw,_,counts=g.render(self.repo,parent);self.assertGreater(max(counts.values()),256)
   head=self.activate(parent=parent);g.verify(self.repo,parent,head);self.git('update-ref','refs/heads/offline-stage0-'+str(growth),head)
   run=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];body=run.split('export DEVELOPER_DIR=',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
   for depth in (512,256,64):
    with tempfile.TemporaryDirectory() as d:
     root=Path(d);fake=root/'fake';fake.mkdir();sent=root/'SENTINEL';real=root/'runner-physical';real.mkdir();runner=root/'runner-link';runner.symlink_to(real,target_is_directory=True)
     for n in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
      p=fake/n;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
     env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,GITHUB_RUN_ID='123',PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
     x=sp.run(['bash','-c',body.replace('--depth=512','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=240)
     self.assertEqual(x.returncode==0,depth==512,x.stdout+x.stderr);self.assertEqual('DUO_POSE_MAPPING_SOURCE_ONLY_OK' in x.stdout,depth==512);self.assertFalse(sent.exists(),'native/age before toolchain');self.assertFalse(any(x.name.startswith('duo-pose-metal-v4.') for x in real.iterdir()))
 def test_always_red_and_transfer_cleanup(self):
  steps=yaml.safe_load(g.render(self.repo,PARENT)[0])['jobs']['verify']['steps'];shell=steps[2]['run']
  for outcome,ident,digest in [('success','123','a'*64),('failure','123','a'*64),('success','','a'*64),('success','123','bad')]:
   env=dict(os.environ,TRANSFER_OUTCOME=outcome,TRANSFER_ID=ident,TRANSFER_DIGEST=digest)
   self.assertNotEqual(sp.run(['bash','-c',shell],env=env).returncode,0)
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);owned=root/'duo-pose-metal-v4-transfer-123';owned.mkdir();(owned/'object.age').write_bytes(b'synthetic');other=root/'duo-pose-metal-v4-transfer-456';other.mkdir();(other/'object.age').write_bytes(b'untouched')
   env=dict(os.environ,RUNNER_TEMP=d,GITHUB_RUN_ID='123')
   sp.run(['bash','-c',steps[3]['run']],env=env,check=True);self.assertFalse(owned.exists());self.assertEqual((other/'object.age').read_bytes(),b'untouched')
if __name__=='__main__':unittest.main()
