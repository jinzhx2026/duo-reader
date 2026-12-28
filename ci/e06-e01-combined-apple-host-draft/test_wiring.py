"""Exact source preparation, bounded old native command contract and shallow scope."""
import os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import generate as g,run as r
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.t=tempfile.TemporaryDirectory();cls.top=Path(cls.t.name);cls.repo=cls.top/'repo'
  sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(cls.repo)],check=True)
  cls.git('checkout','-q','--detach',g.git(REPO,'rev-parse','HEAD').decode().strip());cls.git('config','user.name','Offline Source Test');cls.git('config','user.email','source-test@example.invalid')
  dest=cls.repo/g.DIR;dest.mkdir(parents=True,exist_ok=True);prior=cls.git('rev-parse','HEAD')
  allowed={g.DIR+'/'+n for n in g.FILES};g.need(set(cls.git('ls-tree','-r','--name-only',prior,'--',g.DIR).splitlines()) in (set(),allowed),'exact existing package')
  for n in g.FILES:shutil.copyfile(HERE/n,dest/n)
  cls.git('add',g.DIR);changes=cls.git('diff','--cached','--no-renames','--name-status').splitlines()
  g.need(all(x.split('\t')[0] in ('A','M') and x.split('\t')[1] in allowed for x in changes),'exact staging')
  if changes:cls.git('commit','-qm','Synthetic source-only Apple host test')
  cls.parent=cls.git('rev-parse','HEAD');g.need(not cls.git('status','--short','--untracked-files=all'),'clean checkout')
  cls.raw,cls.pins,cls.counts=g.render(cls.repo,cls.parent)
  q=cls.repo/g.NEW;q.write_text(cls.raw);q.chmod(0o644);cls.git('add',g.NEW);cls.git('commit','-qm',g.MESSAGE);cls.head=cls.git('rev-parse','HEAD')
  cls.script='\n'.join(x[10:] for x in cls.raw.split('        run: |\n',1)[1].splitlines())+'\n'
 @classmethod
 def git(cls,*a):return g.git(cls.repo,*a).decode().strip()
 @classmethod
 def tearDownClass(cls):cls.t.cleanup()
 def test_scope(self):
  g.verify(self.repo,self.parent,self.head);sp.run(['bash','-n'],input=self.script.encode(),check=True)
  self.assertEqual(len(self.pins),185);self.assertGreater(max(self.counts.values()),512)
  self.assertIn('runs-on: xcode-27',self.raw);self.assertIn('timeout-minutes: 60',self.raw);self.assertIn(g.MARKER,self.raw)
  self.assertNotIn('upload-artifact',self.raw);self.assertNotIn('age --encrypt',self.raw);self.assertNotIn('simctl',self.raw)
  self.git('reset','--quiet','--hard',self.parent);q=self.repo/g.NEW;q.write_text(self.raw+'\n');self.git('add',g.NEW);self.git('commit','-qm',g.MESSAGE)
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.git('rev-parse','HEAD'))
  self.git('reset','--quiet','--hard',self.head)
 def test_exact_source_and_commands(self):
  oldpwd=Path.cwd();os.chdir(self.repo)
  try:
   old,loaded=r.load(self.repo,self.head);self.assertEqual(loaded[-1],r.EXPECTED)
   out=self.top/'extract';old.extract(self.repo,self.head,out,loaded)
   self.assertEqual({n.name:r.sha(n.read_bytes()) for n in out.iterdir()},r.EXPECTED)
   fixture=old.make_fixtures(self.repo,self.top,loaded);loaded[0].verify_fixtures(fixture,loaded[4])
   zipcmd,hostcmd,testcmd=old.compile_commands(self.repo,loaded[0],'/exact/synthetic/sdk',self.top,[self.top/'ZIP.swift'],r.EXPECTED)
   self.assertEqual(hostcmd[:6],['xcrun','--sdk','macosx','swiftc','-swift-version','5'])
   self.assertEqual({Path(v).name for v in hostcmd if str(v).endswith('.swift')},set(r.EXPECTED)|{'ChapterSnapshotChecks.swift'})
   self.assertIn('-lZIPFoundation',hostcmd);self.assertEqual(Path(testcmd[0]).name,'chapter-snapshot')
   record=out/r.RECORD;record.write_bytes(record.read_bytes()+b'\n')
   with self.assertRaises(RuntimeError):old.verify_extract(out,r.EXPECTED)
  finally:os.chdir(oldpwd)
 def test_real_shallow(self):
  body=self.script.split('phase=APPLE_HOST\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  real=self.top/'physical';real.mkdir(mode=0o700);alias=self.top/'alias';alias.symlink_to(real,target_is_directory=True)
  for depth,ok in ((1024,True),(512,False),(256,False)):
   with tempfile.TemporaryDirectory(dir=real) as tmp:
    env={**os.environ,'RUNNER_TEMP':tmp,'TMPDIR':str(alias),'GITHUB_SHA':self.head};env.pop('RUNNER_DEBUG',None)
    x=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(depth))+'\nprintf "PRE_APPLE_SENTINEL\\n" >&3\n'],env=env,capture_output=True,text=True,timeout=180)
    self.assertEqual(x.returncode==0,ok,x.stdout+x.stderr)
    self.assertEqual('PRE_APPLE_SENTINEL' in x.stdout,ok)
    self.assertNotIn(g.MARKER,x.stdout)
    if ok:self.assertIn(g.SOURCE_MARKER,x.stdout)
if __name__=='__main__':unittest.main()
