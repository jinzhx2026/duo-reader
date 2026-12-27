"""Exact synthetic local child and actual shallow pretoolchain checks; no native."""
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
  self.assertEqual(len(pins),99);self.assertEqual(len(counts),32);self.assertLess(max(counts.values())+8,512)
  wf=yaml.safe_load(raw);job=wf['jobs']['verify'];steps=job['steps'];run=steps[0]['run']
  self.assertEqual(wf['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]})
  self.assertEqual(wf['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False});self.assertEqual(wf['permissions'],{})
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],66)
  self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn(self.parent,job['if'])
  self.assertEqual(run.count('ci/duo-pose-open-stage-v7-draft/run.py run 3>&-'),1)
  self.assertIn('export TMPDIR="$temp"',run);self.assertIn('temp=$(cd "$temp" && pwd -P)',run);self.assertIn('--depth=512',run)
  self.assertNotIn('downloadComponent',run);self.assertNotIn('downloadPlatform',run);self.assertNotIn('recordVideo',run)
  self.assertEqual(steps[1]['with']['path'],'$'+'{{ runner.temp }}/duo-pose-open-stage-v7-transfer-$'+'{{ github.run_id }}/object.age')
  for s in (steps[0],steps[2],steps[3]):sp.run(['bash','-n'],input=s['run'].encode(),check=True)
  original=g.blob(self.repo,g.ACT,g.OLD).decode().split('          phase=POSE_SOURCE\n',1)[1]
  check='          python3 -B '+g.OLD_SOURCE+'/test_window.py "$PWD" -q 3>&-\n'
  added=check+'          python3 -I -B '+g.SOURCE+'/run.py check 3>&-\n'+'          python3 -B '+g.SOURCE+'/test_stage.py "$PWD" -q 3>&-\n'+'          python3 -B '+g.RECEIVER+'/test_receiver.py "$PWD" -q 3>&-\n'
  expected=original.replace('duo-pose-io-v6-transfer-','duo-pose-open-stage-v7-transfer-').replace('name: d09-duo-native-pose-mapping-io-v6-','name: d09-duo-native-pose-mapping-open-stage-v7-').replace(check,added).replace(g.OLD_SOURCE+'/run.py run 3>&-',g.SOURCE+'/run.py run 3>&-').replace('"kind":"duo-native-pose-mapping-query-window-v6"','"kind":"duo-native-pose-mapping-open-stage-v7"')
  self.assertEqual(raw.split('          phase=POSE_SOURCE\n',1)[1],expected)
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('run.py run 3>&-','fake.py 3>&-').encode()}):
   with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.child(**opts))
  with self.assertRaises(ValueError):g.render(self.repo,head)
  for path in (g.OLD,g.SOURCE+'/run.py',g.SOURCE+'/DuoPoseMappingUITests.swift',g.RECEIVER+'/diagnostic.py',g.OUTER+'/generate.py','DuoReader/ReaderScreen.swift',g.DIR+'/extra.py'):
   with self.subTest(path=path),self.assertRaises(ValueError):g.render(self.repo,self.commit(self.parent,[(path,b'drift','100644')],'drift'))
 def test_actual_shallow_pretoolchain(self):
  raw,_,counts=g.render(self.repo,self.parent);self.assertGreater(max(counts.values()),256)
  head=self.child();g.verify(self.repo,self.parent,head);self.git('update-ref','refs/heads/offline-v7-bind',head)
  run=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];body=run.split('export DEVELOPER_DIR=',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  for depth in (512,256,64):
   with self.subTest(depth=depth),tempfile.TemporaryDirectory() as d:
    root=Path(d).resolve();fake=root/'fake';fake.mkdir();sent=root/'SENTINEL';real=root/'runner-physical';real.mkdir();runner=root/'runner-link';runner.symlink_to(real,target_is_directory=True)
    for n in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
     p=fake/n;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,GITHUB_RUN_ID='123',PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    x=sp.run(['bash','-c',body.replace('--depth=512','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=360)
    self.assertEqual(x.returncode==0,depth==512,x.stdout+x.stderr);self.assertEqual('DUO_POSE_MAPPING_SOURCE_ONLY_OK' in x.stdout,depth==512);self.assertFalse(sent.exists(),'native/age before toolchain')
    self.assertFalse(any(x.name.startswith('duo-pose-open-stage-v7.') for x in real.iterdir()))
 def test_transfer_always_red_and_exact_cleanup(self):
  steps=yaml.safe_load(g.render(self.repo,self.parent)[0])['jobs']['verify']['steps']
  for outcome,ident,digest in [('success','123','a'*64),('failure','123','a'*64),('success','','a'*64),('success','123','bad')]:
   env=dict(os.environ,TRANSFER_OUTCOME=outcome,TRANSFER_ID=ident,TRANSFER_DIGEST=digest)
   self.assertNotEqual(sp.run(['bash','-c',steps[2]['run']],env=env).returncode,0)
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);owned=root/'duo-pose-open-stage-v7-transfer-123';owned.mkdir();(owned/'object.age').write_bytes(b'synthetic')
   other=root/'duo-pose-open-stage-v7-transfer-456';other.mkdir();(other/'object.age').write_bytes(b'untouched')
   prior=root/'duo-pose-io-v6-transfer-123';prior.mkdir();(prior/'object.age').write_bytes(b'prior')
   env=dict(os.environ,RUNNER_TEMP=d,GITHUB_RUN_ID='123')
   sp.run(['bash','-c',steps[3]['run']],env=env,check=True)
   self.assertFalse(owned.exists());self.assertEqual((other/'object.age').read_bytes(),b'untouched');self.assertEqual((prior/'object.age').read_bytes(),b'prior')
if __name__=='__main__':unittest.main()
