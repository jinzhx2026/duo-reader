"""Real shallow source-only exact runner and negative guards; no Apple command."""
import contextlib,io,os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import generate as g,execute as e
import yaml
REPO=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/'repo'
  sp.run(['git','clone','--shared','--no-checkout',str(REPO),str(cls.repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);cls.git('checkout','--detach',PARENT);cls.git('config','user.name','Offline lines');cls.git('config','user.email','offline@example.invalid');cls.text=g.render(cls.repo,PARENT);cls.script=yaml.safe_load(cls.text)['jobs']['verify']['steps'][0]['run']
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @classmethod
 def git(cls,*args,data=None):return sp.check_output(['git','-C',str(cls.repo),*args],input=data,stderr=sp.DEVNULL).decode().strip()
 def commit(self,parent,files,message):
  self.git('read-tree',parent)
  for path,raw,mode in files:
   oid=self.git('hash-object','-w','--stdin',data=raw);self.git('update-index','--add','--cacheinfo',f'{mode},{oid},{path}')
  return self.git('commit-tree',self.git('write-tree'),'-p',parent,'-m',message)
 def child(self,raw=None,extra=(),message=g.MESSAGE,mode='100644'):
  return self.commit(PARENT,[(g.NEW,self.text.encode() if raw is None else raw,mode),*extra],message)
 def test_scope_and_caps(self):
  old,pins,refs,counts,ci,oldci=g.inputs(self.repo,PARENT);self.assertEqual((len(counts),len(pins)),(12,20));self.assertGreater(max(counts.values()),512);self.assertLess(max(counts.values())+8,1024)
  wf=yaml.safe_load(self.text);job=wf['jobs']['verify']
  self.assertEqual(wf['permissions'],{});self.assertEqual(wf['concurrency'],{'group':'duo-f04-independent-host-273','cancel-in-progress':False});self.assertEqual(wf['on']['push']['paths'],[g.NEW]);self.assertEqual(job['timeout-minutes'],12);self.assertEqual(job['runs-on'],'xcode-27')
  self.assertIn('p.wait(timeout=90)',self.script);self.assertIn('execute.py --source',self.script);self.assertIn('execute.py --layers',self.script)
  self.assertEqual(self.text.split('          PINS\n',1)[1],old.split('          PINS\n',1)[1].replace(g.OLD_OUTER+'/execute.py',g.DIR+'/execute.py'))
  for forbidden in ('upload-artifact','downloadPlatform','downloadComponent','codesign','simctl','xcodebuild build','test-without-building','workflow_dispatch','secrets.','age --'):
   self.assertNotIn(forbidden,self.text)
  sp.run(['bash','-n'],input=self.script.encode(),check=True)
  head=self.child();g.verify(self.repo,PARENT,head)
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':self.text.replace('--layers','--source').encode()}):
   with self.assertRaises(ValueError):g.verify(self.repo,PARENT,self.child(**opts))
  with self.assertRaises(ValueError):g.render(self.repo,head)
  for path in (g.OLD,g.OLD_SOURCE+'/probe.py',g.SOURCE+'/probe.py',g.DIR+'/execute.py','DuoReader/PersonalShelf.swift'):
   with self.subTest(path=path),self.assertRaises(ValueError):g.render(self.repo,self.commit(PARENT,[(path,b'drift','100644')],'drift'))
 def test_real_shallow_source_only(self):
  head=self.child();g.verify(self.repo,PARENT,head);self.git('update-ref','refs/heads/offline-docx-lines',head)
  body=self.script.split('phase=LAYERS',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  for depth in (1024,512,256):
   with tempfile.TemporaryDirectory() as d:
    root=Path(d).resolve();fake=root/'fake';fake.mkdir();sent=root/'sentinel';real=root/'runner-physical';real.mkdir();runner=root/'runner-link';runner.symlink_to(real,target_is_directory=True)
    for name in ('xcrun','xcodebuild','swiftc','simctl','codesign','curl','age'):
     p=fake/name;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    x=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=200)
    self.assertEqual(x.returncode==0,depth==1024,x.stdout);self.assertEqual(g.STATIC in x.stdout,depth==1024);self.assertFalse(sent.exists());self.assertFalse(any(real.iterdir()))
 def test_source_caps_and_no_raw(self):
  seen=[]
  def bounded(cmd,seconds):seen.append((cmd,seconds));return 0
  with patch.object(e,'bounded',side_effect=bounded),contextlib.redirect_stdout(io.StringIO()) as result:e.source(REPO)
  self.assertEqual(result.getvalue().strip(),g.STATIC);self.assertEqual([x[1] for x in seen],[60,60]);self.assertEqual([Path(x[0][4]).name for x in seen],['probe.py','test_probe.py'])
  with patch.object(e,'bounded',return_value=1),contextlib.redirect_stdout(io.StringIO()) as result:
   with self.assertRaises(ValueError):e.source(REPO)
  self.assertEqual(result.getvalue(),'')
 def test_reserve_expiry(self):
  _,_,_,counts,_,_=g.inputs(self.repo,PARENT);remaining=1024-8-max(counts.values());self.assertGreater(remaining,0);tree=self.git('rev-parse',PARENT+'^{tree}');parent=PARENT
  for _ in range(remaining):parent=self.git('commit-tree',tree,'-p',parent,'-m','offline reserve expiry')
  with self.assertRaises(ValueError):g.render(self.repo,parent)
if __name__=='__main__':unittest.main()
