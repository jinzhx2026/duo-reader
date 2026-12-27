"""Exact D06 depth1024 padded-history real shallow and reserve boundary tests."""
import os,subprocess as sp,sys,tempfile,unittest,shutil
from pathlib import Path
import yaml
sys.path.insert(0,str(Path(__file__).resolve().parent));import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.old=Path.cwd();cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name).resolve()/'repo'
  sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True)
  os.chdir(cls.repo);cls.git('checkout','-q','--detach',PARENT)
  cls.git('config','user.name','Offline D06 depth1024');cls.git('config','user.email','offline@example.invalid')
  folder=cls.repo/g.DIR;folder.mkdir(exist_ok=True)
  for n in g.FILES:shutil.copyfile(HERE/n,folder/n)
  if cls.git('status','--porcelain','--untracked-files=all','--',g.DIR):cls.git('add','--',g.DIR);cls.git('commit','-qm','offline depth1024 renderer source')
  cls.parent=cls.git('rev-parse','HEAD')
 @classmethod
 def tearDownClass(cls):os.chdir(cls.old);cls.tmp.cleanup()
 @classmethod
 def git(cls,*a,data=None):return sp.check_output(['git','-C',str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
 def commit(self,parent,files,message):
  self.git('read-tree',parent)
  for path,raw,mode in files:
   oid=self.git('hash-object','-w','--stdin',data=raw);self.git('update-index','--add','--cacheinfo',f'{mode},{oid},{path}')
  return self.git('commit-tree',self.git('write-tree'),'-p',parent,'-m',message)
 def child(self,parent=None,raw=None,extra=(),message=g.MESSAGE,mode='100644'):
  parent=parent or self.parent;raw=g.render(parent)[0].encode() if raw is None else raw
  return self.commit(parent,[(g.NEW,raw,mode),*extra],message)
 def pad(self,parent,target):
  _,_,anc=g.render(parent);distance=max(anc.values());self.assertLessEqual(distance,target)
  tree=self.git('rev-parse',parent+'^{tree}')
  for k in range(target-distance):parent=self.git('commit-tree',tree,'-p',parent,'-m','offline same-tree history '+str(k))
  return parent
 def test_exact_scope_and_old_native_unchanged(self):
  raw,pins,anc=g.render(self.parent);g.verify(self.parent,self.child(raw=raw.encode()))
  self.assertEqual(len(pins),120);self.assertLess(max(anc.values())+1+8,1024);self.assertIn(g.PRIOR_FREEZE,anc)
  obj=yaml.safe_load(raw);job=obj['jobs']['verify'];steps=job['steps'];run=steps[0]['run']
  self.assertEqual(obj['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]});self.assertEqual(obj['permissions'],{});self.assertEqual(obj['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False})
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],60);self.assertIn(self.parent,job['if']);self.assertIn(g.MESSAGE,job['if'])
  self.assertIn('ci/d06-permission-runner-v2-draft/native.py run-disposable "$GITHUB_SHA"',run);self.assertIn('ci/d06-permission-runner-v2-draft/seal.sh phone "$result"',run)
  self.assertIn('D06 ORIGINAL SAMPLE GATE OK',run);self.assertIn('D06 ORIGINAL SPAN PLAUSIBILITY OK',run);self.assertIn('--depth=1024',run)
  self.assertNotIn('run.py compile',run);self.assertNotIn('ci/d06-current-authorization',run);self.assertNotIn('workflow_dispatch',raw)
  self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/d06-permission-depth1024-transfer-${{ github.run_id }}/object.age')
  self.assertEqual(steps[1]['with']['retention-days'],1)
  for step in (steps[0],steps[2],steps[3]):sp.run(['bash','-n'],input=step['run'].encode(),check=True)
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('run-disposable','decode').encode()}):
   with self.assertRaises(RuntimeError):g.verify(self.parent,self.child(**opts))
  for p in (g.PRIOR+'/generate.py',g.PRIOR+'/test_generate.py',g.DIR+'/README.md',g.DIR+'/test_generate.py','ci/d06-permission-runner-v2-draft/native.py','ci/d06-permission-native-draft/D06PermissionTests.swift','DuoReader/ReaderScreen.swift'):
   with self.subTest(path=p),self.assertRaises(RuntimeError):g.render(self.commit(self.parent,[(p,b'drift','100644')],'drift'))
  with self.assertRaises(RuntimeError):g.render(self.child())
 def test_actual_padded_shallow1024_and_old_depth_negatives(self):
  parent=self.pad(self.parent,530);raw,pins,anc=g.render(parent);self.assertEqual(max(anc.values()),530)
  head=self.child(parent=parent,raw=raw.encode());g.verify(parent,head);self.git('update-ref','refs/heads/offline-d06-depth1024',head)
  run=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];script=run.split('export DEVELOPER_DIR=',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  for depth in (1024,512,256):
   with self.subTest(depth=depth),tempfile.TemporaryDirectory() as d:
    root=Path(d);real=root/'real';real.mkdir();link=root/'alias';link.symlink_to(real,target_is_directory=True);fake=root/'fake';fake.mkdir();sent=root/'sentinel'
    for tool in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
     x=fake/tool;x.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");x.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(link),GITHUB_SHA=head,GITHUB_RUN_ID='123',PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    r=sp.run(['bash','-c',script.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=420)
    self.assertEqual(r.returncode==0,depth==1024,r.stdout+r.stderr);self.assertFalse(sent.exists(),'no native tool before all source gates')
    self.assertEqual('D06_SOURCE_AND_RECEIPT_REGRESSIONS OK' in r.stdout,depth==1024);self.assertEqual('CANDIDATE OK' in r.stdout,depth==1024)
    self.assertFalse(any(p.name.startswith('d06-permission-depth1024.') for p in real.iterdir()))
 def test_strict_activation_reserve_boundary(self):
  # Activation distance=parent+1; parent1014 => 1015+8=1023 allowed.
  parent=self.pad(self.parent,1014);raw,_,anc=g.render(parent)
  self.assertEqual(max(anc.values())+1+8,1023);self.assertIn(' = "1015"',raw)
  tree=self.git('rev-parse',parent+'^{tree}');bad=self.git('commit-tree',tree,'-p',parent,'-m','exact exhausted reserve')
  with self.assertRaisesRegex(RuntimeError,'activation reserve insufficient'):g.render(bad)
 def test_transfer_scope(self):
  steps=yaml.safe_load(g.render(self.parent)[0])['jobs']['verify']['steps']
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);owned=root/'d06-permission-depth1024-transfer-123';owned.mkdir();(owned/'object.age').write_bytes(b'current')
   prior=root/'d06-permission-depth512-transfer-123';prior.mkdir();(prior/'object.age').write_bytes(b'prior')
   other=root/'d06-permission-depth1024-transfer-456';other.mkdir();(other/'object.age').write_bytes(b'untouched')
   marker=root/'d06-permission-depth1024-failed-123';othermark=root/'d06-permission-depth1024-failed-456';othermark.touch()
   for outcome,ident,digest,failed,want in [('success','123','a'*64,False,0),('success','123','a'*64,True,1),('failure','123','a'*64,False,1),('success','','a'*64,False,1),('success','123','bad',False,1)]:
    marker.unlink(missing_ok=True)
    if failed:marker.touch()
    env=dict(os.environ,RUNNER_TEMP=d,GITHUB_RUN_ID='123',TRANSFER_OUTCOME=outcome,TRANSFER_ID=ident,TRANSFER_DIGEST=digest)
    self.assertEqual(sp.run(['bash','-c',steps[2]['run']],env=env).returncode==0,want==0)
   marker.touch();sp.run(['bash','-c',steps[3]['run']],env=dict(os.environ,RUNNER_TEMP=d,GITHUB_RUN_ID='123'),check=True)
   self.assertFalse(owned.exists());self.assertFalse(marker.exists());self.assertTrue(othermark.exists());self.assertEqual((prior/'object.age').read_bytes(),b'prior');self.assertEqual((other/'object.age').read_bytes(),b'untouched')
if __name__=='__main__':unittest.main()
