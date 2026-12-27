"""Exact F04 selected37 bounded1024 source/transport scope and shallow preflight, no native."""
import os,re,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import generate as g
import yaml
REPO=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/'repo'
  sp.run(['git','clone','--shared','--no-checkout',str(REPO),str(cls.repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);cls.git('checkout','--detach',PARENT);cls.git('config','user.name','Offline F04 selected37');cls.git('config','user.email','offline@example.invalid')
  cls.text=g.render(cls.repo,PARENT);cls.workflow=yaml.safe_load(cls.text);cls.steps=cls.workflow['jobs']['verify']['steps']
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @classmethod
 def git(cls,*a,data=None):return sp.check_output(['git','-C',str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
 def commit(self,parent,files,message):
  self.git('read-tree',parent)
  for path,raw,mode in files:
   oid=self.git('hash-object','-w','--stdin',data=raw);self.git('update-index','--add','--cacheinfo',f'{mode},{oid},{path}')
  return self.git('commit-tree',self.git('write-tree'),'-p',parent,'-m',message)
 def activation(self,raw=None,extra=(),message=g.MESSAGE,mode='100644'):
  return self.commit(PARENT,[(g.NEW,self.text.encode() if raw is None else raw,mode),*extra],message)
 def test_exact_scope_and_tail(self):
  t,pins,refs,counts,ci,oldci,parent=g.source(self.repo,PARENT);self.assertEqual(len(pins),209);self.assertEqual(len(refs),54);self.assertLess(max(counts.values())+8,1024)
  self.assertEqual(self.text,g.transform(t,pins,refs,counts,ci,oldci,parent));head=self.activation();g.verify(self.repo,PARENT,head)
  job=self.workflow['jobs']['verify'];run=self.steps[0]['run']
  self.assertEqual(self.workflow['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]});self.assertEqual(self.workflow['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False})
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],60);self.assertIn(g.MESSAGE,job['if']);self.assertIn("github.run_attempt == '1'",job['if'])
  self.assertIn(g.SOURCE+'/test_compile.py "$PWD" -q',run);self.assertIn(g.SOURCE+'/invoke.py --repo',run);self.assertNotIn('python3 -B '+g.OLD_SOURCE+'/test_source.py',run);self.assertNotIn('python3 -B '+g.OLD_SOURCE+'/test_toolchain.py',run);self.assertEqual(run.count('/invoke.py --repo'),1);self.assertIn(g.SCHEMA,run)
  self.assertNotIn('simctl',run);self.assertNotIn('swiftc',run);self.assertNotIn('test_execution.py "$PWD" -q',run)
  actual=self.text.split('          phase=APP_COMPILE\n',1)[1]
  want=t.split('          phase=APP_COMPILE\n',1)[1].replace('SELECTED36_F02_F03_E06_D06_APP_COMPILE_V2_DEPTH1024',g.MARKER).replace(g.OLD_NS,g.NS).replace(g.OLD_SCHEMA,g.SCHEMA).replace(g.OLD_SOURCE+'/invoke.py',g.SOURCE+'/invoke.py').replace('Transfer only selected36 compile ciphertext','Transfer only F04 selected37 compile ciphertext').replace('Remove only this selected36 compile transfer','Remove only this F04 selected37 compile transfer')
  self.assertEqual(actual,want)
  for step in (self.steps[0],self.steps[2],self.steps[3]):sp.run(['bash','-n'],input=step['run'].encode(),check=True)
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':self.text.replace('invoke.py --repo','receipt.py --repo').encode()}):
   with self.assertRaises(ValueError):g.verify(self.repo,PARENT,self.activation(**opts))
  with self.assertRaises(ValueError):g.render(self.repo,head)
  with self.assertRaises(ValueError):g.render(self.repo,self.commit(PARENT,[(g.SOURCE+'/scope.py',b'drift','100644')],'drift'))
 def test_actual_shallow_no_native(self):
  _,_,_,counts,_,_,_=g.source(self.repo,PARENT)
  tree=self.git('rev-parse',PARENT+'^{tree}');padded=PARENT
  for _ in range(max(0,512-max(counts.values()))):padded=self.git('commit-tree',tree,'-p',padded,'-m','offline boundary padding')
  raw=g.render(self.repo,padded);head=self.commit(padded,[(g.NEW,raw.encode(),'100644')],g.MESSAGE);g.verify(self.repo,padded,head)
  self.assertGreaterEqual(int(self.git('rev-list','--count','de2f9c57f752ec1bc0b961b2becc6a8107b866e5..'+head)),512)
  self.git('update-ref','refs/heads/offline-f04-selected37-depth1024',head)
  body=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'].split('phase=ENCRYPTOR\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  for depth in (1024,512,256):
   with tempfile.TemporaryDirectory() as d:
    root=Path(d);fake=root/'fake';fake.mkdir();sent=root/'SENTINEL';runner=root/'runner';runner.mkdir()
    for n in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
     p=fake/n;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,GITHUB_RUN_ID='123',PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    result=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=420)
    self.assertEqual(result.returncode==0,depth==1024,result.stdout);self.assertEqual(g.STATIC in result.stdout,depth==1024);self.assertFalse(sent.exists(),'native/age before source gate')
 def test_actual_transfer_outcome_and_cleanup(self):
  shell=self.steps[2]['run'];cleanup=self.steps[3]['run']
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);env=dict(os.environ,RUNNER_TEMP=str(root),GITHUB_RUN_ID='123',TRANSFER_OUTCOME='success',TRANSFER_ID='123',TRANSFER_DIGEST='a'*64)
   self.assertEqual(sp.run(['bash','-c',shell],env=env).returncode,0)
   fail=root/(g.NS+'-failed-123');fail.touch();self.assertNotEqual(sp.run(['bash','-c',shell],env=env).returncode,0)
   for overrides in ({'TRANSFER_OUTCOME':'failure'},{'TRANSFER_ID':''},{'TRANSFER_DIGEST':'bad'}):self.assertNotEqual(sp.run(['bash','-c',shell],env=dict(env,**overrides)).returncode,0)
   self.assertNotEqual(sp.run(['bash','-c',cleanup],env=dict(env,GITHUB_RUN_ID='../escape')).returncode,0)
   owned=root/(g.NS+'-transfer-123');owned.mkdir();(owned/'diagnostics.age').write_bytes(b'synthetic')
   other=root/(g.NS+'-transfer-456');other.mkdir();(other/'diagnostics.age').write_bytes(b'untouched')
   self.assertEqual(sp.run(['bash','-c',cleanup],env=env).returncode,0);self.assertFalse(owned.exists());self.assertFalse(fail.exists());self.assertEqual((other/'diagnostics.age').read_bytes(),b'untouched')
   owned.symlink_to(other,target_is_directory=True);self.assertNotEqual(sp.run(['bash','-c',cleanup],env=env).returncode,0);self.assertEqual((other/'diagnostics.age').read_bytes(),b'untouched')
 def test_reserve_refuses_expired_history(self):
  _,_,_,counts,_,_,_=g.source(self.repo,PARENT);remaining=1024-8-max(counts.values());self.assertGreater(remaining,0)
  tree=self.git('rev-parse',PARENT+'^{tree}');parent=PARENT
  for _ in range(remaining):parent=self.git('commit-tree',tree,'-p',parent,'-m','offline synthetic history')
  with self.assertRaises(ValueError):g.render(self.repo,parent)
if __name__=='__main__':unittest.main()
