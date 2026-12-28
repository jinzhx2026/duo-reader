"""Exact original process observation and confirmed owned reap controls."""
import importlib.util,os,platform,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));import initial as i,entrypoint as e
REPO=Path(sys.argv.pop(1)).resolve()
V6=REPO/'ci/f02-f03-migration-origin-v6-draft/bind.py'
s=importlib.util.spec_from_file_location('v9_exact_v6',V6);b=importlib.util.module_from_spec(s);s.loader.exec_module(b);mods,_=b.load(REPO);_,h,_,_=mods['support'].modules(REPO)
UID='00000000-0000-0000-0000-000000000007';APP='00000000-0000-0000-0000-000000000008'
class Tests(unittest.TestCase):
 def fixture(self,td,responses):
  root=Path(td).resolve()/UID/'data';exe=root/'Containers/Bundle/Application'/APP/'DuoReader.app/DuoReader';exe.parent.mkdir(parents=True);exe.write_bytes(b'fixture')
  calls=[];seq=list(responses)
  def original(*a,**kw):raise AssertionError('unexpected non-scope collector')
  def strict(args,**kw):
   calls.append((args,kw));x=seq.pop(0)
   if isinstance(x,Exception):raise x
   return sp.CompletedProcess(args,0,x,b'')
  collector=types.SimpleNamespace(bounded_run=original)
  native=types.SimpleNamespace(root=root,lease=types.SimpleNamespace(udid=UID,issued=True,v=collector),host=types.SimpleNamespace(confined=lambda p,r:None))
  return native,exe,calls,strict,original
 def test_exact_initial_timeout_retry_preserves_id_gate(self):
  with tempfile.TemporaryDirectory() as d:
   n,x,c,s,o=self.fixture(d,[sp.TimeoutExpired(i.PS,5),b'1 /sbin/launchd\n'])
   row=i.probe(h,n,x,s);self.assertEqual(h.process_ids(row,n.root,x),[]);self.assertEqual(c,[(i.PS,i.KW)]*2);self.assertIs(n.lease.v.bounded_run,o)
  with tempfile.TemporaryDirectory() as d:
   n,x,c,s,o=self.fixture(d,[sp.TimeoutExpired(i.PS,5),b'1 /sbin/launchd\n'])
   # Real actual process_ids still rejects a nonempty owned inventory via unchanged outer empty check.
   def owned(args,**kw):return sp.CompletedProcess(args,0,('77 '+str(x)+'\n').encode(),b'')
   self.assertEqual(h.process_ids(i.probe(h,n,x,owned),n.root,x),[77])
 def test_no_other_retry_or_second_retry(self):
  for failure,count in [(sp.TimeoutExpired(i.PS,4),1),(sp.TimeoutExpired(['/bin/other'],5),1),(i.ReapUnconfirmed(),1),(ValueError(),1),(sp.TimeoutExpired(i.PS,5),2)]:
   with self.subTest(failure=type(failure).__name__,count=count),tempfile.TemporaryDirectory() as d:
    n,x,c,s,o=self.fixture(d,[failure,sp.TimeoutExpired(i.PS,5)])
    with self.assertRaises((ValueError,sp.TimeoutExpired,i.ReapUnconfirmed)):i.probe(h,n,x,s)
    self.assertEqual(len(c),count);self.assertIs(n.lease.v.bounded_run,o)
 def test_identity_change_before_retry_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   n,x,c,s,o=self.fixture(d,[sp.TimeoutExpired(i.PS,5)])
   def drift(*args,**kw):
    x.write_bytes(b'changed')
    return s(*args,**kw)
   with self.assertRaisesRegex(ValueError,'unchanged initial owned identity'):i.probe(h,n,x,drift)
   self.assertEqual(len(c),1);self.assertIs(n.lease.v.bounded_run,o)
 def test_exact_reap_source_real_child_and_unconfirmed(self):
  raw=i.exact(REPO,i.COLLECT,i.COLLECT_SHA);source=i.strict_source(raw)
  # Actual exact collector on a local synthetic child, no Mac/ps.
  c=importlib.util.spec_from_file_location('v9_test_collector',REPO/i.COLLECT);m=importlib.util.module_from_spec(c);c.loader.exec_module(m)
  strict=i.strict_runner(REPO,m);created=[]
  def popen(*args,**kwargs):
   p=sp.Popen(*args,**kwargs);created.append(p);return p
  strict.__globals__['subprocess']=types.SimpleNamespace(Popen=popen,PIPE=sp.PIPE,TimeoutExpired=sp.TimeoutExpired,CalledProcessError=sp.CalledProcessError)
  with self.assertRaises(sp.TimeoutExpired):strict([sys.executable,'-c','import time;time.sleep(5)'],timeout=.05,check=False,capture_output=True,text=False)
  self.assertEqual(len(created),1);self.assertIsNotNone(created[0].returncode)
  with self.assertRaises(ChildProcessError):os.waitpid(created[0].pid,os.WNOHANG)
  env=dict(m.__dict__,ReapUnconfirmed=i.ReapUnconfirmed);exec(compile(source,'strict-test','exec'),env)
  # Simulated direct child that never confirms reap: typed fatal, not timeout.
  class Stream:
   def __init__(self,n):self.n=n
   def fileno(self):return self.n
   def close(self):pass
  class Proc:
   stdout=Stream(1);stderr=Stream(2)
   killed=False
   def poll(self):return None
   def kill(self):self.killed=True
   def wait(self,timeout):raise sp.TimeoutExpired(i.PS,timeout)
  class Selector:
   def __enter__(self):return self
   def __exit__(self,*a):pass
   def register(self,*a):pass
   def get_map(self):return {1:None}
  p=Proc();env['subprocess']=types.SimpleNamespace(Popen=lambda *a,**kw:p,PIPE=-1,TimeoutExpired=sp.TimeoutExpired)
  env['selectors']=types.SimpleNamespace(DefaultSelector=Selector,EVENT_READ=1)
  with self.assertRaises(i.ReapUnconfirmed):env['bounded_run'](i.PS,timeout=0,check=False,capture_output=True,text=False)
  self.assertTrue(p.killed)
 def test_exact_entry_and_original_guard(self):
  commit=sp.check_output(['git','-C',str(REPO),'rev-parse','HEAD']).decode().strip();f,old,new=e.prepare(REPO,commit)
  self.assertEqual(new.replace(e.NEW,e.ANCHOR,1),old);self.assertEqual(f.__globals__['V6_VERSION'],'F02-F03-RUNNER-FAILURE-ORIGIN-V6')
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);args=[str(REPO),str(root/'build'),str(root/'proof'),'52142761639',commit]
   env=dict(HOME=os.environ['HOME'],PATH=os.environ['PATH'],TMPDIR=str(root),LANG='en_US.UTF-8',USER='offline',DEVELOPER_DIR='/Applications/Xcode_27.3.app/Contents/Developer',GIT_TERMINAL_PROMPT='0',GIT_NO_REPLACE_OBJECTS='1',GITHUB_RUN_ID='52142761639',GITHUB_SHA=commit)
   cmd=[sys.executable,'-I','-B',str(Path(e.__file__).resolve()),*args]
   r=sp.run(cmd+['--check-entry'],cwd=REPO,env=env,capture_output=True,text=True,timeout=60);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout.strip(),'F02_V9_INITIAL_PS_SOURCE_ONLY_OK')
   if platform.system()!='Darwin':
    r=sp.run(cmd,cwd=REPO,env=env,capture_output=True,text=True,timeout=60);self.assertEqual(r.returncode,1);self.assertIn('ValueError: native Apple Silicon only',r.stderr)
   self.assertFalse((root/'build').exists());self.assertFalse((root/'proof').exists())
if __name__=='__main__':unittest.main()
