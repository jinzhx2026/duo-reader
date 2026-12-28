"""Actual shallow Linux source guard and scope negatives; no Swift run."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml,generate as g
REPO=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/'repo'
  sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(cls.repo)],check=True)
  if sp.run(['git','-C',str(cls.repo),'cat-file','-e',PARENT+'^{tree}'],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode:
   cls.git('fetch','--no-tags',REPO.as_uri(),PARENT)
  cls.git('config','user.name','Offline F03');cls.git('config','user.email','offline@example.invalid')
  cls.parent=PARENT if g.row(cls.repo,PARENT,g.DIR) else cls.commit(PARENT,[(g.DIR+'/'+n,(HERE/n).read_bytes(),'100644') for n in g.FILES],'offline exact outer')
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @classmethod
 def git(cls,*a,data=None):return sp.check_output(['git','-C',str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
 @classmethod
 def commit(cls,parent,files,msg):
  cls.git('read-tree',parent)
  for path,raw,mode in files:
   oid=cls.git('hash-object','-w','--stdin',data=raw);cls.git('update-index','--add','--cacheinfo',f'{mode},{oid},{path}')
  return cls.git('commit-tree',cls.git('write-tree'),'-p',parent,'-m',msg)
 def child(self,raw=None,extra=(),msg=g.MESSAGE,mode='100644'):
  raw=g.render(self.repo,self.parent)[0].encode() if raw is None else raw
  return self.commit(self.parent,[(g.NEW,raw,mode),*extra],msg)
 def test_scope(self):
  raw,pins,counts=g.render(self.repo,self.parent);head=self.child();g.verify(self.repo,self.parent,head)
  self.assertEqual(len(pins),16);self.assertGreater(max(counts.values()),512);self.assertLess(max(counts.values())+8,1024)
  obj=yaml.safe_load(raw);job=obj['jobs']['pure-swift'];run=job['steps'][0]['run']
  self.assertEqual(obj['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]})
  self.assertEqual(obj['permissions'],{});self.assertEqual(obj['concurrency'],{'group':'duo-f04-independent-host-273','cancel-in-progress':False})
  self.assertEqual(job['runs-on'],'ubuntu-24.04');self.assertEqual(job['timeout-minutes'],15);self.assertEqual(len(job['steps']),1)
  self.assertEqual(run.count('bash '+g.HOSTDIR+'/run_linux.sh'),1)
  for bad in ('apt-get','sudo','upload-artifact','secrets.','simctl','xcodebuild','e07-observed-readiness-draft/test_source.py'):
   self.assertNotIn(bad,run)
  sp.run(['bash','-n'],input=run.encode(),check=True)
  for kwargs in ({'msg':'wrong'},{'mode':'100755'},{'extra':[('extra',b'x','100644')]},{'raw':raw.replace('run_linux.sh "$PWD"','fake.sh "$PWD"').encode()}):
   with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.child(**kwargs))
  for path in (g.OLD,g.HOSTDIR+'/run_linux.sh',g.HOSTDIR+'/PositionDomainCheck.swift',g.SOURCEDIR+'/position-domain.patch','DuoReader/PassageIndex.swift',g.DIR+'/extra.py'):
   with self.subTest(path=path),self.assertRaises(ValueError):g.render(self.repo,self.commit(self.parent,[(path,b'drift','100644')],'drift'))
 def test_actual_shallow_pretoolchain(self):
  head=self.child();self.git('update-ref','refs/heads/offline-f03-position-domain',head)
  raw,_,_=g.render(self.repo,self.parent);run=yaml.safe_load(raw)['jobs']['pure-swift']['steps'][0]['run']
  body=run.split('          phase=TOOLCHAIN',1)[0] if '          phase=TOOLCHAIN' in run else run.split('phase=TOOLCHAIN',1)[0]
  body=body.replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  for depth in (1024,512,64):
   with self.subTest(depth=depth),tempfile.TemporaryDirectory() as t:
    root=Path(t);physical=root/'physical';physical.mkdir();runner=root/'runner';runner.symlink_to(physical,target_is_directory=True)
    fake=root/'fake';fake.mkdir();sent=root/'sentinel'
    for n in ('swiftc','swift','pkg-config','curl','sudo','apt-get'):
     p=fake/n;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    r=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=180)
    self.assertEqual(r.returncode==0,depth==1024,r.stdout+r.stderr)
    self.assertEqual('F03 POSITION DOMAIN LINUX INPUTS OK' in r.stdout,depth==1024)
    self.assertFalse(sent.exists());self.assertFalse(any(physical.iterdir()))
if __name__=='__main__':unittest.main()
