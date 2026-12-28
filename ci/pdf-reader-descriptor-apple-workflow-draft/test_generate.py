"""Generator exact single-child and real local shallow source-only proof."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import generate as g,execute as e
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.cwd=Path.cwd();cls.tmp=tempfile.TemporaryDirectory();cls.top=Path(cls.tmp.name).resolve();cls.repo=cls.top/'repo'
  sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True);os.chdir(cls.repo)
  cls.git('config','user.name','Offline PDF descriptor scope');cls.git('config','user.email','offline@example.invalid')
  global PARENT
  if not cls.git('ls-tree',PARENT,'--',g.OWN):
   cls.git('read-tree',PARENT)
   for n in g.FILES:
    oid=cls.git('hash-object','-w','--stdin',data=(HERE/n).read_bytes())
    cls.git('update-index','--add','--cacheinfo',f'100644,{oid},{g.OWN}/{n}')
   PARENT=cls.git('commit-tree',cls.git('write-tree'),'-p',PARENT,'-F','-',data=b'local dormant package only\n')
 @classmethod
 def tearDownClass(cls):os.chdir(cls.cwd);cls.tmp.cleanup()
 @classmethod
 def git(cls,*a,data=None):
  return sp.check_output(['git','-C',str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
 def commit(self,parent,files,message):
  self.git('read-tree',parent)
  for path,raw,mode in files:
   oid=self.git('hash-object','-w','--stdin',data=raw);self.git('update-index','--add','--cacheinfo',f'{mode},{oid},{path}')
  ordinary=self.git('commit-tree',self.git('write-tree'),'-p',parent,'-F','-',data=message.encode()+b'\n')
  raw=sp.check_output(['git','cat-file','commit',ordinary]);self.assertTrue(raw.endswith(message.encode()+b'\n'))
  return self.git('hash-object','-t','commit','-w','--stdin',data=raw[:-1])
 def child(self,raw=None,extra=(),message=g.MESSAGE,mode='100644'):
  if raw is None:raw=g.render(PARENT)[0].encode()
  return self.commit(PARENT,[(g.NEW,raw,mode),*extra],message)
 def script(self,text):
  start='        run: |\n';self.assertEqual(text.count(start),1)
  return ''.join(line[10:]+'\n' for line in text.split(start,1)[1].splitlines())
 def test_exact_scope_and_budget(self):
  text,pins,counts=g.render(PARENT);head=self.child();g.verify(PARENT,head)
  self.assertEqual(len(pins),13);self.assertEqual(set(counts),{g.BASE,g.PDF_FREEZE,g.E02_REF,g.HOST_FREEZE})
  self.assertLess(max(counts.values())+g.RESERVE,g.DEPTH)
  for token in ('permissions: {}','runs-on: xcode-27','timeout-minutes: 35','group: duo-f04-independent-host-273','cancel-in-progress: false',"github.run_attempt == '1'","github.event.repository.private == false",PARENT,g.MESSAGE,g.NEW):
   self.assertIn(token,text)
  script=self.script(text)
  self.assertIn('env -i PATH="$PATH" USER="$account" LOGNAME="$account"',script)
  for forbidden in ('build-for-testing','simctl','codesign','upload-artifact','secrets.','git push','actions/checkout','rm -rf','os.killpg('):
   self.assertNotIn(forbidden,text)
  self.assertEqual(text.count('run(CONFIG,RUNNER)'),1)
  sp.run(['bash','-n'],input=script.encode(),check=True)
  self.assertEqual((e.SOURCE_GIT_COUNT,e.SOURCE_GIT_CAP,len(e.HOST_TOOLS),sum(e.HOST_TOOLS)),(18,30,9,350))
  self.assertEqual((len(e.GIT_CAPS),sum(e.GIT_CAPS),e.HOST_CAP,e.LIMIT),(19,210,1600,2010))
  self.assertEqual(2*18*30+350+9*5,1475)
  self.assertEqual(sum(e.GIT_CAPS)+len(e.GIT_CAPS)*5+e.HOST_CAP+5,1910);e.budget()
 def test_exact_raw_child_and_drift(self):
  text=g.render(PARENT)[0];head=self.child();raw=sp.check_output(['git','cat-file','commit',head])
  e.raw_commit(raw,PARENT,g.MESSAGE)
  self.assertEqual(sp.check_output(['git','show','-s','--format=%B',head]),g.MESSAGE.encode()+b'\n')
  for altered in (raw+b'\n',raw+b'\n\n',raw[:-1],raw.replace(g.MESSAGE.encode(),b'wrong')):
   with self.assertRaises(ValueError):e.raw_commit(altered,PARENT,g.MESSAGE)
   bad=self.git('hash-object','-t','commit','-w','--stdin',data=altered)
   with self.assertRaises(ValueError):g.verify(PARENT,bad)
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':text.replace("'depth': 128","'depth': 2").encode()}):
   with self.assertRaises(ValueError):g.verify(PARENT,self.child(**opts))
  for path in (*g.PINS,g.PDF_DIR+'/extra.py',g.HOST_DIR+'/other.swift',g.OWN+'/extra.py','DuoReader/KnowledgeMap.swift'):
   with self.subTest(path=path),self.assertRaises(ValueError):g.render(self.commit(PARENT,[(path,b'drift','100644')],'drift'))
  with self.assertRaises(ValueError):g.render(head)
  g.reserve(118)
  with self.assertRaises(ValueError):g.reserve(119)
 def test_exact_host_fixed_stage_allowlist(self):
  p=e.VERIFIED;q=e.RETAINED
  def line(stage):return ('PDF HOST '+stage+' BLOCKED\n').encode()
  self.assertEqual(e.host_status(0,p+b'PDF HOST ALL_ASSERTIONS\n',b''),'ALL_ASSERTIONS')
  self.assertEqual(e.host_status(1,p+b'PDF HOST LEGACY_NOT_REPRODUCED\n',b''),'LEGACY_NOT_REPRODUCED')
  self.assertEqual(e.host_status(1,p+b'PDF HOST FIXTURE_BLOCKED\n',b''),'FIXTURE_BLOCKED')
  for stage in ('PLATFORM','WORKSPACE'):
   self.assertEqual(e.host_status(1,line(stage),b''),stage+'_BLOCKED')
  for prefix in (q,p):self.assertEqual(e.host_status(1,prefix+line('SOURCE'),b''),'SOURCE_BLOCKED')
  for stage in ('XCODE','IOS_SDK','MAC_SDK','SWIFT_PATH','SWIFT','COMPILE','ARCH','FIXTURE','FINAL_SOURCE','FINAL_TOOLCHAIN'):
   self.assertEqual(e.host_status(1,p+line(stage),b''),stage+'_BLOCKED')
   self.assertIsNone(e.host_status(1,q+line(stage),b''))
  for rc,raw,err in ((0,p+line('COMPILE'),b''),(1,p+b'PDF HOST ALL_ASSERTIONS\n',b''),(1,p+line('COMPILE'),b'raw'),(1,p+line('UNKNOWN'),b''),(1,p+line('PLATFORM'),b''),(1,line('SOURCE'),b''),(1,p+line('COMPILE')+b'raw\n',b''),(1,p+line('COMPILE')*2,b''),(1,q+p+line('SWIFT'),b''),(2,p+line('FIXTURE'),b''),(1,p+b'PDF HOST LEGACY_NOT_REPRODUCED\n',b'raw'),(1,p+b'PDF HOST FIXTURE_BLOCKED\nraw\n',b'')):
   self.assertIsNone(e.host_status(rc,raw,err))
 def test_real_shallow_source_only(self):
  text=g.render(PARENT)[0];head=self.child();self.git('update-ref','refs/heads/offline-pdf-descriptor',head)
  script=self.script(text).replace('run(CONFIG,RUNNER)','run(CONFIG,RUNNER,offline=True)').replace("'url': 'https://github.com/jinzhx2026/duo-reader.git'","'url': "+repr(self.repo.as_uri()))
  self.assertIn('offline=True',script)
  for depth in (g.DEPTH,2,1):
   with self.subTest(depth=depth),tempfile.TemporaryDirectory(dir=self.top) as d:
    env=dict(os.environ,RUNNER_TEMP=d,GITHUB_SHA=head,GITHUB_ACTIONS='true',RUNNER_ENVIRONMENT='github-hosted',GH_TOKEN='synthetic-no-forward',GITHUB_OUTPUT='synthetic-no-forward')
    env.pop('RUNNER_DEBUG',None)
    r=sp.run(['bash','-c',script.replace("'depth': 128","'depth': "+str(depth))],env=env,text=True,capture_output=True,timeout=180)
    self.assertEqual(r.returncode==0,depth==g.DEPTH,r.stdout+r.stderr)
    self.assertEqual(e.SOURCE_MARK in r.stdout,depth==g.DEPTH)
    self.assertNotIn(e.FINAL_MARK,r.stdout);self.assertIn('SCRATCH RETAINED',r.stdout)
    self.assertNotIn('synthetic-no-forward',r.stdout+r.stderr)
    self.assertEqual(len(list(Path(d).iterdir())),1)
    retained=next(Path(d).iterdir())/'repo'
    self.assertEqual(sp.check_output(['git','-C',str(retained),'rev-parse','--is-shallow-repository']).strip(),b'true')
if __name__=='__main__':unittest.main()
