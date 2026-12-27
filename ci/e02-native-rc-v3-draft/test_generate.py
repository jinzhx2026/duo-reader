"""Exact local direct-child and real shallow pretoolchain V3 successor; no Mac."""
import os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
sys.path.insert(0,str(Path(__file__).resolve().parent));import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.top=Path(cls.tmp.name).resolve();cls.repo=cls.top/'repo'
  sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True)
  cls.git('checkout','-q','--detach',PARENT);cls.git('config','user.name','Offline E02 V3 setup');cls.git('config','user.email','offline@example.invalid')
  folder=cls.repo/g.DIR;folder.mkdir(exist_ok=True)
  for n in g.FILES:shutil.copyfile(HERE/n,folder/n)
  if cls.git('status','--porcelain','--untracked-files=all','--',g.DIR):cls.git('add','--',g.DIR);cls.git('commit','-qm','offline exact V3 package')
  cls.parent=cls.git('rev-parse','HEAD')
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @classmethod
 def git(cls,*a,data=None):return sp.check_output(['git','-C',str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
 def commit(self,parent,files,message):
  self.git('read-tree',parent)
  for path,raw,mode in files:
   oid=self.git('hash-object','-w','--stdin',data=raw);self.git('update-index','--add','--cacheinfo',f'{mode},{oid},{path}')
  return self.git('commit-tree',self.git('write-tree'),'-p',parent,'-m',message)
 def child(self,raw=None,extra=(),message=g.MESSAGE,mode='100644'):
  raw=g.render(self.repo,self.parent).encode() if raw is None else raw
  return self.commit(self.parent,[(g.NEW,raw,mode),*extra],message)
 def test_exact_unchanged_native_and_receipt(self):
  text=g.render(self.repo,self.parent);h=self.child();g.verify(self.repo,self.parent,h)
  old=g.old(self.repo,self.parent).render(self.repo,self.parent)
  def native(v):return v.split('          phase=NATIVE\n',1)[1].split('          phase=SEALED\n',1)[0]
  self.assertEqual(native(text),native(old).replace('E02 V2 NATIVE OUTCOME','E02 V3 NATIVE OUTCOME'))
  wf=yaml.safe_load(text);job=wf['jobs']['verify'];run=job['steps'][0]['run']
  self.assertEqual(wf['concurrency'],{'group':'duo-f04-independent-host-273','cancel-in-progress':False});self.assertEqual(wf['permissions'],{})
  self.assertIn('github.event.repository.private == false',job['if'])
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],120)
  for phase in ('toolchain','metal','generator','runtime'):self.assertIn(g.DIR+'/setup.py '+phase,run)
  self.assertIn('E02-RC-SETUP',run);self.assertIn('--depth=1024',run)
  self.assertNotIn('-downloadPlatform',run);self.assertNotIn('-downloadComponent',run)
  self.assertIn('e02-generated-span-draft/span.py shell run.sh',run);self.assertIn('e02-generated-span-draft/span.py shell seal.sh',run)
  self.assertEqual(job['steps'][1]['with']['path'],'${{ runner.temp }}/e02v3-transfer-${{ github.run_id }}/object.age')
  for s in (job['steps'][0],job['steps'][2],job['steps'][3]):sp.run(['bash','-n'],input=s['run'].encode(),check=True)
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':text.replace('setup.py toolchain','setup.py badphase').encode()}):
   with self.assertRaises((ValueError,RuntimeError)):g.verify(self.repo,self.parent,self.child(**opts))
  with self.assertRaises((ValueError,RuntimeError)):g.render(self.repo,self.child())
 def test_exact_source_drift(self):
  for path in (g.DIR+'/setup.py',g.DIR+'/test_setup.py',g.OLD,'ci/duo-pose-metal-prefix-v5-draft/run.py','ci/coredevice-phone-capability-runtime-v2-draft/diagnostic.py','ci/e02-continuous-native-draft/E02ContinuousNoteTests.swift','ci/e02-generated-span-draft/span.py'):
   with self.subTest(path=path),self.assertRaises((ValueError,RuntimeError)):g.render(self.repo,self.commit(self.parent,[(path,b'drift','100644')],'drift'))
 def test_actual_shallow_pretoolchain(self):
  text=g.render(self.repo,self.parent);head=self.child();g.verify(self.repo,self.parent,head);self.git('update-ref','refs/heads/offline-e02-rc-v3',head)
  run=yaml.safe_load(text)['jobs']['verify']['steps'][0]['run'];script=run.split('phase=TOOLCHAIN\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  real=self.top/'real';real.mkdir();alias=self.top/'alias';alias.symlink_to(real,target_is_directory=True)
  fake=self.top/'fake';fake.mkdir();sent=self.top/'SENTINEL'
  for name in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
   x=fake/name;x.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");x.chmod(0o700)
  for depth in (1024,512,256):
   with self.subTest(depth=depth),tempfile.TemporaryDirectory(dir=real) as d:
    env=dict(os.environ,RUNNER_TEMP=d,GITHUB_SHA=head,GITHUB_RUN_ID='123',TMPDIR=str(alias),PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    out=sp.run(['bash','-c',script.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=480)
    self.assertEqual(out.returncode==0,depth==1024,out.stdout+out.stderr);self.assertEqual('E02 SOURCE REGRESSIONS OK' in out.stdout,depth==1024);self.assertFalse(sent.exists())
if __name__=='__main__':unittest.main()
