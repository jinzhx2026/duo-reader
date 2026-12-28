"""Exact official parent scope and real shallow pretoolchain, no native or toolchain."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.cwd=Path.cwd();cls.tmp=tempfile.TemporaryDirectory();cls.top=Path(cls.tmp.name).resolve();cls.repo=cls.top/'repo'
  sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True);os.chdir(cls.repo)
  cls.git('config','user.name','Offline E02 Quote Layout');cls.git('config','user.email','offline@example.invalid')
  global PARENT
  if not cls.git('ls-tree',PARENT,'--',g.OWN):
   cls.git('read-tree',PARENT)
   for n in g.FILES:
    raw=(HERE/n).read_bytes();oid=cls.git('hash-object','-w','--stdin',data=raw);cls.git('update-index','--add','--cacheinfo',f'100644,{oid},{g.OWN}/{n}')
   PARENT=cls.git('commit-tree',cls.git('write-tree'),'-p',PARENT,'-m','isolated dormant outer package')
 @classmethod
 def tearDownClass(cls):os.chdir(cls.cwd);cls.tmp.cleanup()
 @classmethod
 def git(cls,*a,data=None):return sp.check_output(['git','-C',str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
 def commit(self,parent,files,message):
  self.git('read-tree',parent)
  for path,raw,mode in files:
   oid=self.git('hash-object','-w','--stdin',data=raw);self.git('update-index','--add','--cacheinfo',f'{mode},{oid},{path}')
  return self.git('commit-tree',self.git('write-tree'),'-p',parent,'-m',message)
 def child(self,raw=None,extra=(),message=g.MESSAGE,mode='100644'):
  raw=g.render(PARENT)[0].encode() if raw is None else raw
  return self.commit(PARENT,[(g.NEW,raw,mode),*extra],message)
 def test_exact_scope_and_native_delta(self):
  text,pins,anc=g.render(PARENT);g.verify(PARENT,self.child())
  self.assertEqual(len(pins),208);self.assertEqual(len(anc),39);self.assertGreater(max(anc.values()),512);self.assertLess(max(anc.values())+8,1024)
  old=g.blob(g.tree(g.ACT),g.OLD).decode()
  def block(v,start,end):return v.split('          phase='+start+'\n',1)[1].split('          phase='+end+'\n',1)[0]
  self.assertEqual(block(text,'NATIVE','SEALED'),block(old,'NATIVE','SEALED').replace('ci/e02-note-ax-native-draft/adapter.py',g.DIR+'/adapter.py').replace('E02 ORDINARY PHONE NATIVE OUTCOME','E02 QUOTE LAYOUT V4 NATIVE OUTCOME'))
  self.assertEqual(block(text,'TOOLCHAIN','NATIVE'),block(old,'TOOLCHAIN','NATIVE'))
  wf=yaml.safe_load(text);job=wf['jobs']['verify'];steps=job['steps'];run=steps[0]['run']
  self.assertEqual(wf['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]})
  self.assertEqual(wf['concurrency'],{'group':'duo-f04-independent-host-273','cancel-in-progress':False});self.assertEqual(wf['permissions'],{})
  self.assertIn(PARENT,job['if']);self.assertIn(g.MESSAGE,job['if']);self.assertIn("github.run_attempt == '1'",job['if'])
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],120)
  self.assertIn('E02-QUOTE-LAYOUT-SOURCE',run);self.assertIn('E02-QUOTE-LAYOUT-RECEIPT',run);self.assertIn('exec >/dev/null 2>&1',run)
  old_reg=[x for x in old.splitlines() if x.startswith('          run_regression ')];self.assertTrue(all(x in text for x in old_reg))
  self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/e02quotelayoutv4-transfer-${{ github.run_id }}/object.age')
  for step in (steps[0],steps[2],steps[3]):sp.run(['bash','-n'],input=step['run'].encode(),check=True)
 def test_exact_child_and_pin_negatives(self):
  raw=g.render(PARENT)[0]
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('--depth=1024','--depth=512').encode()}):
   with self.assertRaises(RuntimeError):g.verify(PARENT,self.child(**opts))
  for p in (*g.PINS,g.DIR+'/extra.py',g.SRC+'/extra.py',g.OWN+'/extra.py','ci/e02-generated-span-draft/span.py','DuoReader/SpreadReader.swift','DuoReader/HingeBookWindow.swift','DuoReader/ShelfView.swift'):
   with self.subTest(path=p),self.assertRaises(RuntimeError):g.render(self.commit(PARENT,[(p,b'drift','100644')],'drift'))
  with self.assertRaises(RuntimeError):g.render(self.child())
 def test_reserve(self):
  g.reserve(1014)
  with self.assertRaises(RuntimeError):g.reserve(1015)
 def test_actual_shallow_pretoolchain(self):
  text=g.render(PARENT)[0];head=self.child();self.git('update-ref','refs/heads/offline-e02-quote-layout',head)
  run=yaml.safe_load(text)['jobs']['verify']['steps'][0]['run'];script=run.split('phase=TOOLCHAIN\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  real=self.top/'real';real.mkdir();alias=self.top/'alias';alias.symlink_to(real,target_is_directory=True)
  fake=self.top/'fake';fake.mkdir();sent=self.top/'SENTINEL'
  for name in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
   p=fake/name;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
  for depth in (1024,512,256):
   with self.subTest(depth=depth),tempfile.TemporaryDirectory(dir=real) as d:
    env=dict(os.environ,RUNNER_TEMP=d,GITHUB_SHA=head,GITHUB_RUN_ID='123',TMPDIR=str(alias),PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    out=sp.run(['bash','-c',script.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=600)
    self.assertEqual(out.returncode==0,depth==1024,out.stdout+out.stderr);self.assertEqual('E02 SOURCE REGRESSIONS OK' in out.stdout,depth==1024);self.assertFalse(sent.exists())
if __name__=='__main__':unittest.main()
