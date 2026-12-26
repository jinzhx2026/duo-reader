import hashlib,io,os,shutil,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
import generate as g
import run as r
REPO=Path(sys.argv.pop(1)).resolve()
HERE=Path(__file__).resolve().parent
class Generator(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.temp.cleanup);cls.repo=Path(cls.temp.name)/'repo'
  sp.run(['git','clone','-q','--shared',str(REPO),str(cls.repo)],check=True)
  sp.run(['git','-C',str(cls.repo),'checkout','-q','--detach',g.BASE],check=True)
  dest=cls.repo/g.WRAPPER;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(HERE/'run.py',dest)
  cls.commit('Dormant wrapper',[g.WRAPPER]);cls.parent=g.git(cls.repo,'rev-parse','HEAD').decode().strip()
 @classmethod
 def commit(cls,msg,paths):
  sp.run(['git','-C',str(cls.repo),'add','--',*paths],check=True);sp.run(['git','-C',str(cls.repo),'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-q','-m',msg],check=True)
 def test_exact_generation_and_activation(self):
  text=g.render(self.repo,self.parent)
  for x in ("github.event.before == '"+self.parent+"'",'runs-on: xcode-27','group: duo-d09-root-273','permissions: {}','--depth=256','USER="$runner_account" LOGNAME="$runner_account"',g.RECIPIENT,g.WRAPPER,'--run "$GITHUB_RUN_ID"','--commit "$GITHUB_SHA"','object.age','VISUAL REVIEW PENDING'):
   self.assertIn(x,text)
  self.assertNotIn('workflow_dispatch',text);self.assertNotIn('pull_request_target',text)
  # Validate exact shell block syntax only; never execute workflow.
  body=text.split('        run: |\n',1)[1].split('      - name: Transfer ciphertext only',1)[0]
  script='\n'.join(x[10:] for x in body.splitlines())
  sp.run(['bash','-n'],input=script,text=True,check=True)
  dest=self.repo/g.PATH;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(text);self.commit(g.MESSAGE,[g.PATH]);head=g.git(self.repo,'rev-parse','HEAD').decode().strip();g.verify_activation(self.repo,self.parent,head)
  with self.assertRaises(ValueError):g.render(self.repo,head)
 def test_old_parent_refused(self):
  with self.assertRaises(ValueError):g.render(self.repo,g.BASE)
class Wrapper(unittest.TestCase):
 def test_wrapper_pin(self):self.assertEqual(hashlib.sha256((HERE/'run.py').read_bytes()).hexdigest(),g.WRAPPER_SHA)
 def test_result_paths_no_native(self):
  for failed,res,expected in ((False,'native-pass',0),(False,'fail',1),(True,'fail',1)):
   with self.subTest(failed=failed,res=res),tempfile.TemporaryDirectory() as d:
    top=Path(d).resolve();repo=top/'repo';repo.mkdir();scratch=top/'scratch';scratch.mkdir(mode=0o700);transfer=top/'transfer';transfer.mkdir(mode=0o700);age=top/'age';age.write_text('mock');cipher=transfer/'object.age'
    def diagnostic(repo,build,out):
     out.mkdir(mode=0o700)
     if failed:raise ValueError('synthetic diagnostic failure')
    def seal(repo,out,cipher,run,commit,**kw):
     self.assertEqual(kw['native_failed'],failed);cipher.write_bytes(b'synthetic-only');return res
    with patch.object(r.subprocess,'check_output',return_value='a'*40+'\n'),patch.object(r,'load',side_effect=[types.SimpleNamespace(diagnostic=diagnostic),types.SimpleNamespace(seal=seal)]):
     self.assertEqual(r.run(repo,scratch,cipher,age,'1','a'*40),expected)
 def test_setup_failure_no_fake_receipt(self):
  with tempfile.TemporaryDirectory() as d:
   top=Path(d).resolve();repo=top/'repo';repo.mkdir();scratch=top/'scratch';scratch.mkdir(mode=0o700);transfer=top/'transfer';transfer.mkdir(mode=0o700);age=top/'age';age.write_text('mock');cipher=transfer/'object.age'
   def fail(*a):raise ValueError('before evidence')
   with patch.object(r.subprocess,'check_output',return_value='a'*40+'\n'),patch.object(r,'load',side_effect=[types.SimpleNamespace(diagnostic=fail),None]):
    self.assertEqual(r.run(repo,scratch,cipher,age,'1','a'*40),2);self.assertFalse(cipher.exists())
if __name__=='__main__':unittest.main()
