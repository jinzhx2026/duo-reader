import errno,os,sys,subprocess as sp,tempfile,shutil,unittest,types
from pathlib import Path
from unittest.mock import Mock,patch
import generate as g,execute as e
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 def test_direct(self):
  exited=types.SimpleNamespace(si_pid=321)
  for states,pgid,sid,kill in (([None,None],321,321,True),([exited],321,321,False),([None,exited],321,321,False),([ChildProcessError()],321,321,False),([ProcessLookupError(errno.ESRCH,'gone')],321,321,False),([None],999,321,False),([None],321,999,False),([NotImplementedError()],321,321,False)):
   child=Mock(pid=321)
   with patch.object(e.os,'waitid',side_effect=states),patch.object(e.os,'getpgid',return_value=pgid),patch.object(e.os,'getsid',return_value=sid),patch.object(e.os,'killpg',side_effect=AssertionError('forbidden')) as group:
    e.stop_direct(child);self.assertEqual(child.kill.called,kill);child.wait.assert_called_once_with(timeout=5);group.assert_not_called()
 def test_bounds(self):
  with tempfile.TemporaryDirectory() as d:
   self.assertEqual(e.bounded([sys.executable,'-c','print("ok")'],3,d,dict(os.environ)).stdout,b'ok\n')
   for cmd,cap in (('import time;time.sleep(5)',.1),('print("x"*1048577)',3)):
    with self.assertRaises((ValueError,sp.TimeoutExpired)):e.bounded([sys.executable,'-c',cmd],cap,d,dict(os.environ))
 def test_shallow(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);repo=p/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(repo)],check=True)
   def git(*a):return g.git(repo,*a)
   git('checkout','-q','--detach',g.git(REPO,'rev-parse','HEAD'));git('config','user.name','Offline');git('config','user.email','offline@example.invalid')
   out=repo/g.DIR;out.mkdir(parents=True,exist_ok=True)
   for n in g.FILES:shutil.copyfile(Path(__file__).parent/n,out/n)
   git('add',g.DIR)
   if git('diff','--cached','--name-only'):git('commit','-qm','Offline candidate')
   parent=git('rev-parse','HEAD');raw=g.render(repo,parent);q=repo/g.NEW;q.write_text(raw);git('add',g.NEW);git('commit','-qm',g.MESSAGE);head=git('rev-parse','HEAD');g.verify(repo,parent,head)
   script='\n'.join(x[10:] for x in raw.split('        run: |\n',1)[1].splitlines())+'\n'
   sp.run(['bash','-n'],input=script.encode(),check=True)
   body=script.split('phase=APPLE_HOST',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',repo.as_uri())
   for depth in (1024,512):
    runner=p/str(depth);runner.mkdir();env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head);env.pop('RUNNER_DEBUG',None)
    r=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=180)
    self.assertEqual(r.returncode==0,depth==1024,r.stdout);self.assertEqual(e.STATIC in r.stdout,depth==1024);self.assertNotIn(e.SUCCESS,r.stdout);self.assertIn('SCRATCH RETAINED',r.stdout);self.assertEqual(len(list(runner.iterdir())),1)
if __name__=='__main__':unittest.main()
