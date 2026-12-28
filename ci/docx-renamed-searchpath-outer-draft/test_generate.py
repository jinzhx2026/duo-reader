"""Real shallow source-only exact runner and negative guards; no Apple command."""
import ast,contextlib,errno,inspect,io,os,subprocess as sp,sys,tempfile,time,types,unittest
from pathlib import Path
from unittest.mock import Mock,patch
import generate as g,execute as e
import yaml
REPO=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/'repo'
  sp.run(['git','clone','--shared','--no-checkout',str(REPO),str(cls.repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);cls.git('checkout','--detach',PARENT);cls.git('config','user.name','Offline searchpath');cls.git('config','user.email','offline@example.invalid');cls.text=g.render(cls.repo,PARENT);cls.script=yaml.safe_load(cls.text)['jobs']['verify']['steps'][0]['run']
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
  old,pins,refs,counts,ci,oldci,parent_tree=g.inputs(self.repo,PARENT);self.assertEqual((len(counts),len(pins)),(24,45));self.assertGreater(max(counts.values()),512);self.assertLess(max(counts.values())+8,1024)
  wf=yaml.safe_load(self.text);job=wf['jobs']['verify']
  self.assertEqual(wf['permissions'],{});self.assertEqual(wf['concurrency'],{'group':'duo-f04-independent-host-273','cancel-in-progress':False});self.assertEqual(wf['on']['push']['paths'],[g.NEW]);self.assertEqual(job['timeout-minutes'],12);self.assertEqual(job['runs-on'],'xcode-27')
  self.assertIn('test "$(git rev-parse HEAD^^{tree})" = "'+parent_tree+'"',self.script);self.assertNotIn('os.killpg(',self.script);self.assertNotIn('rm -rf',self.script);self.assertIn('CLEANUP NOT CONFIRMED SCRATCH RETAINED',self.script);fetch=self.script.split("<<'FETCH'\n",1)[1].split('\nFETCH',1)[0];embedded=next(n for n in ast.parse(fetch).body if isinstance(n,ast.FunctionDef) and n.name=='stop_direct');direct=ast.parse(inspect.getsource(e.stop_direct)).body[0];self.assertEqual(ast.dump(embedded),ast.dump(direct));self.assertIn('p.wait(timeout=90)',self.script);self.assertIn('execute.py --source',self.script);self.assertIn('execute.py --layers',self.script)
  self.assertEqual(self.text.split('          PINS\n',1)[1],old.split('          PINS\n',1)[1].replace(g.OLD_OUTER+'/execute.py',g.DIR+'/execute.py').replace('"$PWD" >&3','"$PWD" --deadline "$deadline" >&3'))
  for forbidden in ('upload-artifact','downloadPlatform','downloadComponent','codesign','simctl','xcodebuild build','test-without-building','workflow_dispatch','secrets.','age --'):
   self.assertNotIn(forbidden,self.text)
  sp.run(['bash','-n'],input=self.script.encode(),check=True)
  head=self.child();g.verify(self.repo,PARENT,head)
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':self.text.replace('--layers','--source').encode()}):
   with self.assertRaises(ValueError):g.verify(self.repo,PARENT,self.child(**opts))
  with self.assertRaises(ValueError):g.render(self.repo,head)
  for path in (g.OLD,g.HIST_RUN,g.OLD_SOURCE+'/probe.py',g.SOURCE+'/probe.py',g.DIR+'/execute.py','DuoReader/PersonalShelf.swift'):
   with self.subTest(path=path),self.assertRaises(ValueError):g.render(self.repo,self.commit(PARENT,[(path,b'drift','100644')],'drift'))
 def test_real_shallow_source_only(self):
  head=self.child();g.verify(self.repo,PARENT,head);self.git('update-ref','refs/heads/offline-docx-renamed',head)
  body=self.script.split('phase=LAYERS',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  for depth in (1024,512,256):
   with tempfile.TemporaryDirectory() as d:
    root=Path(d).resolve();fake=root/'fake';fake.mkdir();sent=root/'sentinel';real=root/'runner-physical';real.mkdir();runner=root/'runner-link';runner.symlink_to(real,target_is_directory=True)
    for name in ('xcrun','xcodebuild','swiftc','simctl','codesign','curl','age'):
     p=fake/name;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    x=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=200)
    self.assertEqual(x.returncode==0,depth==1024,x.stdout);self.assertEqual(g.STATIC in x.stdout,depth==1024);self.assertFalse(sent.exists());self.assertIn('DOCX RENAMED CLEANUP NOT CONFIRMED SCRATCH RETAINED',x.stdout);retained=list(real.iterdir());self.assertEqual(len(retained),1);self.assertTrue(retained[0].name.startswith('docx-renamed-searchpath.'));self.assertTrue(retained[0].is_dir())
 def test_source_caps_and_no_raw(self):
  seen=[]
  def bounded(cmd,seconds):seen.append((cmd,seconds));return 0
  with patch.object(e,'bounded',side_effect=bounded),contextlib.redirect_stdout(io.StringIO()) as result:e.source(REPO,time.monotonic()+720)
  self.assertEqual(result.getvalue().strip(),g.STATIC);self.assertEqual([x[1] for x in seen],[60,60]);self.assertEqual([Path(x[0][6]).name for x in seen],['probe.py','test_probe.py'])
  with patch.object(e,'bounded',return_value=1),contextlib.redirect_stdout(io.StringIO()) as result:
   with self.assertRaises(ValueError):e.source(REPO,time.monotonic()+720)
  self.assertEqual(result.getvalue(),'')
 def test_absolute_budget(self):
  with patch.object(e,'bounded') as b, self.assertRaises(ValueError):e.source(REPO,time.monotonic()+552)
  b.assert_not_called()
  with self.assertRaises(ValueError):e.layer_probe(REPO,time.monotonic()+482)
  for delta in (-1,721,float('inf'),float('nan')):
   with self.assertRaises(ValueError):e.reserve(time.monotonic()+delta,0)
  self.assertIn('time.monotonic()+720',self.script.split('phase=SOURCE',1)[0]);self.assertEqual(self.script.count('--deadline "$deadline"'),2);self.assertIn('708<=remaining<=720',self.script);self.assertIn('sys.argv[2]',self.script)
 def test_direct_child_timeout_fail_closed(self):
  exited=types.SimpleNamespace(si_pid=321)
  for kind,states,pgid,sid,kill in (
    ('live',[None,None],321,321,True),
    ('exited',[exited],321,321,False),
    ('exits-after-first',[None,exited],321,321,False),
    ('waitid-esrch',[ProcessLookupError(errno.ESRCH,'gone')],321,321,False),
    ('pgid-esrch',[None],ProcessLookupError(errno.ESRCH,'gone'),321,False),
    ('foreign-group',[None],999,321,False),
    ('foreign-session',[None],321,999,False),
    ('uncertain',[ChildProcessError('not owned')],321,321,False),
    ('unsupported',[NotImplementedError()],321,321,False)):
   child=Mock(pid=321)
   def query(value):
    if isinstance(value,Exception):raise value
    return value
   with self.subTest(kind=kind),patch.object(e.os,'waitid',side_effect=states),patch.object(e.os,'getpgid',side_effect=lambda _:query(pgid)),patch.object(e.os,'getsid',side_effect=lambda _:query(sid)),patch.object(e.os,'killpg',side_effect=AssertionError('group signal forbidden')) as group:
    e.stop_direct(child);self.assertEqual(child.kill.called,kill);child.wait.assert_called_once_with(timeout=5);group.assert_not_called()
  child=Mock(pid=321);child.kill.side_effect=ProcessLookupError(errno.ESRCH,'gone')
  with patch.object(e.os,'waitid',side_effect=[None,None]),patch.object(e.os,'getpgid',return_value=321),patch.object(e.os,'getsid',return_value=321),patch.object(e.os,'killpg',side_effect=AssertionError('group signal forbidden')) as group:
   e.stop_direct(child);child.kill.assert_called_once();child.wait.assert_called_once_with(timeout=5);group.assert_not_called()
  child=Mock(pid=321);child.wait.side_effect=[sp.TimeoutExpired(['source'],60),sp.TimeoutExpired(['source'],5)]
  with patch.object(e.sp,'Popen',return_value=child),patch.object(e.os,'waitid',side_effect=[None,None]),patch.object(e.os,'getpgid',return_value=321),patch.object(e.os,'getsid',return_value=321),patch.object(e.os,'killpg',side_effect=AssertionError('group signal forbidden')) as group:
   with self.assertRaises(ValueError):e.bounded(['source'],60)
   child.kill.assert_called_once();self.assertEqual([c.kwargs['timeout'] for c in child.wait.call_args_list],[60,5]);group.assert_not_called()
 def test_retain_scratch_even_on_exception(self):
  with tempfile.TemporaryDirectory() as d:
   work=None
   with self.assertRaises(ValueError):
    with e.RetainedTemporaryDirectory(dir=d) as work:
     (Path(work)/'public-synthetic.txt').write_text('synthetic')
     raise ValueError('uncertain child')
   self.assertTrue((Path(work)/'public-synthetic.txt').is_file())
   with e.RetainedTemporaryDirectory(dir=d) as completed:pass
   self.assertTrue(Path(completed).is_dir())
  self.assertIn('tempfile.TemporaryDirectory=RetainedTemporaryDirectory',e.SOURCE_CHILD)
  self.assertNotIn('with tempfile.TemporaryDirectory',inspect.getsource(e.layer_probe))
 def test_reserve_expiry(self):
  _,_,_,counts,_,_,_=g.inputs(self.repo,PARENT);remaining=1024-8-max(counts.values());self.assertGreater(remaining,0);tree=self.git('rev-parse',PARENT+'^{tree}');parent=PARENT
  for _ in range(remaining):parent=self.git('commit-tree',tree,'-p',parent,'-m','offline reserve expiry')
  with self.assertRaises(ValueError):g.render(self.repo,parent)
if __name__=='__main__':unittest.main()
