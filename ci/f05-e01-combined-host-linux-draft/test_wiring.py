import os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import generate as g,prepare as p
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.t=tempfile.TemporaryDirectory();cls.top=Path(cls.t.name);cls.repo=cls.top/'repo'
  sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(cls.repo)],check=True)
  cls.git('checkout','-q','--detach',g.git(REPO,'rev-parse','HEAD').decode().strip());cls.git('config','user.name','Offline Source Test');cls.git('config','user.email','source-test@example.invalid')
  dest=cls.repo/g.DIR;dest.mkdir(parents=True,exist_ok=True)
  prior=cls.git('rev-parse','HEAD');allowed={g.DIR+'/'+n for n in g.FILES}
  g.need(set(cls.git('ls-tree','-r','--name-only',prior,'--',g.DIR).splitlines()) in (set(),allowed),'exact prior package')
  for name in g.FILES:shutil.copyfile(HERE/name,dest/name)
  cls.git('add',g.DIR);changes=cls.git('diff','--cached','--no-renames','--name-status').splitlines()
  g.need(all(r.split('\t')[0] in ('A','M') and r.split('\t')[1] in allowed for r in changes),'exact test staging')
  if changes:cls.git('commit','-qm','Synthetic source-only host fixture')
  cls.parent=cls.git('rev-parse','HEAD');g.need(not cls.git('status','--short','--untracked-files=all'),'clean candidate')
  cls.raw,cls.pins,cls.counts=g.render(cls.repo,cls.parent)
  q=cls.repo/g.NEW;q.write_text(cls.raw);q.chmod(0o644);cls.git('add',g.NEW);cls.git('commit','-qm',g.MESSAGE);cls.head=cls.git('rev-parse','HEAD')
  cls.script='\n'.join(x[10:] for x in cls.raw.split('        run: |\n',1)[1].splitlines())+'\n'
 @classmethod
 def git(cls,*a):return g.git(cls.repo,*a).decode().strip()
 @classmethod
 def tearDownClass(cls):cls.t.cleanup()
 def test_scope(self):
  g.verify(self.repo,self.parent,self.head);sp.run(['bash','-n'],input=self.script.encode(),check=True)
  self.assertEqual(len(self.pins),198);self.assertEqual(len(self.counts),37)
  self.assertIn(g.MARKER,self.script);self.assertIn('Swift version 6[.]4[.]3',self.script);self.assertIn('F05_SAME_KEY_SIBLING_TITLE_ONLY_OK',self.script);self.assertIn('SiblingTitleTests.swift -o sibling-test',self.script)
  self.assertNotIn('upload-artifact',self.raw);self.assertNotIn('CryptoKit',self.script);self.assertNotIn('test_source.py "$PWD"',self.script)
  self.git('reset','--quiet','--hard',self.parent);q=self.repo/g.NEW;q.write_text(self.raw+'\n');self.git('add',g.NEW);self.git('commit','-qm',g.MESSAGE)
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.git('rev-parse','HEAD'))
  self.git('reset','--quiet','--hard',self.head)
 def test_exact_preparation(self):
  out=self.top/'host';out.mkdir()
  self.assertEqual(p.prepare(self.repo,self.head,out),p.HOST)
  self.assertEqual({n.name:p.sha(n.read_bytes()) for n in out.iterdir()},{**{Path(n).name:h for n,h in p.HOST.items()},p.FIXTURE:p.FIXTURE_SHA})
  with self.assertRaises(ValueError):p.record((out/'ReadingRecord.swift').read_bytes(),(self.repo/p.PATCH).read_bytes())
  with self.assertRaises(ValueError):p.record(p.git(self.repo,'show',self.head+':'+p.RECORD),b'wrong')
 def test_real_shallow(self):
  body=self.script.split('phase=TOOLCHAIN\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  real=self.top/'real';real.mkdir(mode=0o700);alias=self.top/'alias';alias.symlink_to(real,target_is_directory=True)
  for depth,ok in ((1024,True),(512,False),(256,False)):
   with tempfile.TemporaryDirectory(dir=real) as tmp:
    env={**os.environ,'RUNNER_TEMP':tmp,'TMPDIR':str(alias),'GITHUB_SHA':self.head};env.pop('RUNNER_DEBUG',None)
    run=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(depth))+'\nprintf "PRE_SWIFT_SENTINEL\\n" >&3\n'],env=env,text=True,capture_output=True,timeout=180)
    self.assertEqual(run.returncode==0,ok,run.stdout+run.stderr)
    self.assertEqual('PRE_SWIFT_SENTINEL' in run.stdout,ok)
    self.assertNotIn('SWIFT COMPILE OK',run.stdout)
    if ok:self.assertIn(g.MARKER+' INPUTS OK',run.stdout)
if __name__=='__main__':unittest.main()
