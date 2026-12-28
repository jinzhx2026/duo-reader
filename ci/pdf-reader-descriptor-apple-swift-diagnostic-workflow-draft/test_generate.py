"""Only new six-ancestor diagnostic composition/trigger/true shallow checks."""
import ast,os,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import generate as g,execute as e
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.cwd=Path.cwd();cls.tmp=tempfile.TemporaryDirectory();cls.top=Path(cls.tmp.name).resolve();cls.repo=cls.top/'repo'
  sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True);os.chdir(cls.repo)
  cls.git('config','user.name','Offline PDF Swift diagnostic scope');cls.git('config','user.email','offline@example.invalid')
  global PARENT
  if not cls.git('ls-tree',PARENT,'--',g.OWN):
   cls.git('read-tree',PARENT)
   files=[(g.OWN+'/'+n,HERE/n) for n in g.FILES]+[(g.DIAG+'/runner.py',HERE.parent/Path(g.DIAG).name/'runner.py')]
   for path,file in files:
    oid=cls.git('hash-object','-w','--stdin',data=file.read_bytes())
    cls.git('update-index','--add','--cacheinfo',f'100644,{oid},{path}')
   PARENT=cls.git('commit-tree',cls.git('write-tree'),'-p',PARENT,'-F','-',data=b'local diagnostic draft package only\n')
 @classmethod
 def tearDownClass(cls):os.chdir(cls.cwd);cls.tmp.cleanup()
 @classmethod
 def git(cls,*a,data=None):
  return sp.check_output(['git','-C',str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
 def child(self,text,extra=()):
  self.git('read-tree',PARENT)
  for path,raw in ((g.NEW,text.encode()),*extra):
   oid=self.git('hash-object','-w','--stdin',data=raw);self.git('update-index','--add','--cacheinfo',f'100644,{oid},{path}')
  ordinary=self.git('commit-tree',self.git('write-tree'),'-p',PARENT,'-F','-',data=g.MESSAGE.encode()+b'\n')
  raw=sp.check_output(['git','cat-file','commit',ordinary]);self.assertTrue(raw.endswith(g.MESSAGE.encode()+b'\n'))
  return self.git('hash-object','-t','commit','-w','--stdin',data=raw[:-1])
 def script(self,text):
  start='        run: |\n';self.assertEqual(text.count(start),1)
  return ''.join(line[10:]+'\n' for line in text.split(start,1)[1].splitlines())
 def test_exact_derived_postimages_and_unextended_budget(self):
  runner,outer=g.derived(PARENT);self.assertEqual(g.sha(runner),g.PINS[g.DIAG+'/runner.py'])
  self.assertEqual(g.sha(outer),g.EXECUTE_POST)
  self.assertEqual(runner,g.blob(PARENT,g.DIAG+'/runner.py'))
  self.assertEqual(outer,(HERE/'execute.py').read_bytes())
  m=types.ModuleType('frozen_diagnostic');exec(compile(g.blob(PARENT,g.DIAG+'/derive.py'),'derive.py','exec'),m.__dict__)
  exact=m.outer(g.blob(g.ACT,g.OLD_OWN+'/execute.py'))
  self.assertEqual(g.sha(exact),m.OUTER_POST)
  inverse=outer
  for a,b in reversed(g.ANCESTRY_STEPS):
   self.assertEqual(inverse.count(b),1);inverse=inverse.replace(b,a,1)
  self.assertEqual(inverse,exact)
  self.assertEqual((len(e.GIT_CAPS),sum(e.GIT_CAPS),e.HOST_CAP,e.LIMIT),(23,230,1600,2010))
  self.assertEqual(sum(e.GIT_CAPS)+len(e.GIT_CAPS)*e.STOP+e.HOST_CAP+e.STOP,1950)
  self.assertEqual(e.LIMIT-1950,60);e.budget()
 def test_distinct_exact_child_six_ancestors_and_old_activation(self):
  text,pins,counts=g.render(PARENT);self.assertEqual(len(pins),22)
  self.assertEqual(set(counts),{g.BASE,g.PDF_FREEZE,g.E02_REF,g.HOST_FREEZE,g.ACT,g.DIAG_FREEZE})
  self.assertLess(max(counts.values())+g.RESERVE,g.DEPTH)
  self.assertEqual(g.sha(g.blob(PARENT,g.OLD_WORKFLOW)),g.PINS[g.OLD_WORKFLOW])
  self.assertNotEqual(g.NEW,g.OLD_WORKFLOW)
  head=self.child(text);g.verify(PARENT,head)
  with self.assertRaises(ValueError):g.verify(PARENT,self.child(text,extra=(('extra.txt',b'bad'),)))
  with self.assertRaises(ValueError):g.render(head)
  script=self.script(text);sp.run(['bash','-n'],input=script.encode(),check=True)
  self.assertIn('timeout-minutes: 35',text);self.assertIn('group: duo-f04-independent-host-273',text)
  self.assertEqual(text.count('run(CONFIG,RUNNER)'),1)
  self.assertIn("need(len(config['counts'])==6)",script)
  self.assertIn("SWIFT_STDERR",script);self.assertNotIn('upload-artifact',text)
 def test_actual_shallow_six_history_source_only(self):
  text=g.render(PARENT)[0];head=self.child(text);self.git('update-ref','refs/heads/offline-pdf-swift-diagnostic',head)
  script=self.script(text).replace('run(CONFIG,RUNNER)','run(CONFIG,RUNNER,offline=True)').replace("'url': 'https://github.com/jinzhx2026/duo-reader.git'","'url': "+repr(self.repo.as_uri()))
  for depth,drop in ((g.DEPTH,False),(2,False),(1,False),(g.DEPTH,True)):
   with self.subTest(depth=depth,drop_new_ancestry=drop),tempfile.TemporaryDirectory(dir=self.top) as d:
    s=script.replace("'depth': 128","'depth': "+str(depth))
    if drop:
     line=next(x for x in s.splitlines() if x.startswith('CONFIG='))
     config=ast.literal_eval(line[len('CONFIG='):])
     del config['counts'][g.ACT];del config['counts'][g.DIAG_FREEZE]
     s=s.replace(line,'CONFIG='+repr(config),1)
    env=dict(os.environ,RUNNER_TEMP=d,GITHUB_SHA=head,GITHUB_ACTIONS='true',RUNNER_ENVIRONMENT='github-hosted')
    env.pop('RUNNER_DEBUG',None);r=sp.run(['bash','-c',s],env=env,text=True,capture_output=True,timeout=180)
    ok=depth==g.DEPTH and not drop
    self.assertEqual(r.returncode==0,ok,r.stdout+r.stderr)
    self.assertEqual(e.SOURCE_MARK in r.stdout,ok)
    self.assertNotIn(e.FINAL_MARK,r.stdout);self.assertIn('SCRATCH RETAINED',r.stdout)
    retained=next(Path(d).iterdir())/'repo'
    self.assertEqual(sp.check_output(['git','-C',str(retained),'rev-parse','--is-shallow-repository']).strip(),b'true')
if __name__=='__main__':unittest.main()
