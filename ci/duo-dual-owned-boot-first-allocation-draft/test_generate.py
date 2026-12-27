"""Actual local shallow first-allocation pretoolchain; no native/tools."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
ROOT=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/'repo'
  sp.run(['git','clone','--shared','--no-checkout',str(ROOT),str(cls.repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
  cls.git('config','user.name','Offline');cls.git('config','user.email','offline@example.invalid')
  cls.parent=PARENT if g.row(cls.repo,PARENT,g.DIR) else cls.commit(PARENT,[(g.DIR+'/'+n,(HERE/n).read_bytes(),'100644') for n in g.FILES],'offline exact package')
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @classmethod
 def git(cls,*a,data=None):return sp.check_output(['git','-C',str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
 @classmethod
 def commit(cls,parent,items,message):
  cls.git('read-tree',parent)
  for path,raw,mode in items:
   oid=cls.git('hash-object','-w','--stdin',data=raw);cls.git('update-index','--add','--cacheinfo',f'{mode},{oid},{path}')
  return cls.git('commit-tree',cls.git('write-tree'),'-p',parent,'-m',message)
 def child(self,raw=None,msg=g.MESSAGE,extra=()):
  raw=g.render(self.repo,self.parent)[0].encode() if raw is None else raw
  return self.commit(self.parent,[(g.NEW,raw,'100644'),*extra],msg)
 def test_exact_scope(self):
  raw,pins,counts=g.render(self.repo,self.parent);self.assertEqual((len(pins),len(counts)),(219,78))
  head=self.child();g.verify(self.repo,self.parent,head)
  wf=yaml.safe_load(raw);job=wf['jobs']['verify'];self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],48)
  self.assertIn("github.run_attempt == '1'",job['if']);self.assertEqual(wf['on']['push']['paths'],[g.NEW])
  self.assertEqual(wf['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False})
  for s in (job['steps'][0],job['steps'][2],job['steps'][3]):sp.run(['bash','-n'],input=s['run'].encode(),check=True)
  for candidate in (self.child(msg='wrong'),self.child(extra=[('extra.md',b'x','100644')]),self.child(raw=raw.replace("github.run_attempt == '1'","github.run_attempt == '2'").encode())):
   with self.assertRaises(ValueError):g.verify(self.repo,self.parent,candidate)
  with self.assertRaises(ValueError):g.render(self.repo,head)
  drift=self.commit(self.parent,[(g.OLD,b'drift','100644')],'drift')
  with self.assertRaises(ValueError):g.render(self.repo,drift)
 def test_receiver_exact_successor_identity_and_partial(self):
  import receiver as r,importlib.util,json
  head=self.child();self.git('checkout','--detach',head);self.git('reset','--hard',head)
  path=self.repo/r.FINAL;spec=importlib.util.spec_from_file_location('old_receiver_test',path);f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f);m=f.load(self.repo,head)
  with tempfile.TemporaryDirectory() as td:
   root=Path(td).resolve();(root/'run.log').write_bytes(b'raw interrupted');(root/'run.log').chmod(0o600)
   self.assertEqual(m.prepare(self.repo,head,root,143),'outer-incomplete-no-capability-proof')
   files={p.name:m.meta(p.read_bytes()) for p in root.iterdir()}
   manifest=m.canon(dict(version='D09-1',result='fail',run='123',commit=head,files=files,missing=sorted(m.D09-set(files))))
   (root/'manifest.json').write_bytes(manifest);(root/'manifest.json').chmod(0o600)
   out=r.classify(self.repo,root,'123',head);self.assertFalse(out['strictCleanup']);self.assertFalse(out['productEvidence'])
   with self.assertRaises(ValueError):r.classify(self.repo,root,'124',head)
 def test_actual_shallow(self):
  raw,_,_=g.render(self.repo,self.parent);head=self.child();self.git('update-ref','refs/heads/offline-first-allocation',head)
  body=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'].split('export DEVELOPER_DIR=',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  for depth in (1024,512):
   with tempfile.TemporaryDirectory() as d:
    root=Path(d);fake=root/'fake';fake.mkdir();sent=root/'sentinel';runner=root/'runner';runner.mkdir()
    for n in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
     p=fake/n;p.write_text('#!/bin/sh\ntouch '+str(sent)+'\nexit 97\n');p.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,GITHUB_RUN_ID='123',PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    x=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=360)
    self.assertEqual(x.returncode==0,depth==1024,x.stdout+x.stderr);self.assertFalse(sent.exists())
if __name__=='__main__':unittest.main()
