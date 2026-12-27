"""Offline exact scope/physical shallow512 and native/transfer wiring checks."""
import os,subprocess as sp,tempfile,unittest,re
from pathlib import Path
import generate as g
ROOT=Path.cwd().resolve()
def run(*a,**kw):return sp.run(a,check=True,stdout=sp.PIPE,stderr=sp.PIPE,**kw)
def git(p,*a):return run('git','-C',str(p),*a).stdout.decode().strip()
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.base=Path(cls.tmp.name).resolve();cls.repo=cls.base/'repo'
  run('git','clone','--shared','--no-checkout',str(ROOT),str(cls.repo));git(cls.repo,'checkout','--detach',g.FREEZE)
  (cls.repo/g.DIR).mkdir()
  for n in g.FILES:(cls.repo/g.DIR/n).write_bytes((Path(__file__).resolve().parent/n).read_bytes())
  git(cls.repo,'add',g.DIR);git(cls.repo,'-c','user.name=test','-c','user.email=test@example.invalid','commit','-m','synthetic dormant outer');cls.parent=git(cls.repo,'rev-parse','HEAD')
  cls.text,cls.pins,cls.counts=g.render(cls.repo,cls.parent)
  p=cls.repo/g.NEW;p.write_text(cls.text);p.chmod(0o644);git(cls.repo,'add',g.NEW);git(cls.repo,'-c','user.name=test','-c','user.email=test@example.invalid','commit','-m',g.MESSAGE);cls.head=git(cls.repo,'rev-parse','HEAD')
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def test_exact_one_path_and_wrong_scope(self):
  g.verify(self.repo,self.parent,self.head)
  self.assertEqual(self.text.count(g.SOURCE+'/run.py --repo'),1);self.assertEqual(self.text.count('actions/upload-artifact@'),1)
  self.assertNotIn('epub16-prequit-receipt-draft/run.py --repo',self.text);self.assertNotIn('workflow_dispatch',self.text)
  self.assertIn('group: duo-d09-root-273',self.text);self.assertIn('cancel-in-progress: false',self.text)
  self.assertIn('if state=="missing":',self.text);self.assertNotIn('c.metal()',self.text.replace('# c.metal()', '# bypassed old helper'))
  self.assertIn('name: recorder-transport-control-v1-',self.text);self.assertIn('path: ${{ runner.temp }}/recorder-transport-control-transfer-',self.text)
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.parent)
  git(self.repo,'reset','--soft',self.parent);(self.repo/'unexpected').write_text('x');git(self.repo,'add','unexpected');git(self.repo,'-c','user.name=test','-c','user.email=test@example.invalid','commit','-m',g.MESSAGE);wrong=git(self.repo,'rev-parse','HEAD')
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,wrong)
  git(self.repo,'reset','--hard',self.head)
 def test_actual_shallow512_and_physical_temp(self):
  shell=self.text.split('        run: |\n',1)[1].split('      - name:',1)[0]
  shell='\n'.join(line[10:] for line in shell.splitlines())+'\n'
  prefix=shell.split('phase=SOURCE\n',1)[0]
  prefix=prefix.replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  # Linux only test of syntax and exact checkout/ancestry/pins; no native or downloads.
  physical=self.base/'runner';physical.mkdir();alias=self.base/'link';alias.symlink_to(physical,target_is_directory=True)
  env=dict(os.environ,RUNNER_TEMP=str(alias),GITHUB_RUN_ID='123',GITHUB_SHA=self.head);run('bash','-n',input=shell.encode());run('bash','-c',prefix,env=env)
  self.assertTrue((physical/'recorder-transport-control-transfer-123').is_dir());self.assertEqual(list(physical.glob('recorder-transport-control.*')),[])
  env['GITHUB_RUN_ID']='124';result=sp.run(['bash','-c',prefix.replace('--depth=512','--depth=64')],env=env,capture_output=True);self.assertNotEqual(result.returncode,0)
 def test_transfer_red_does_not_turn_green(self):
  shell=self.text.rsplit('        run: |\n',1)[1];shell='\n'.join(l[10:] for l in shell.splitlines())+'\n'
  p=self.base/'transfer-check';p.mkdir();d=p/'recorder-transport-control-transfer-1';d.mkdir()
  env=dict(os.environ,RUNNER_TEMP=str(p),GITHUB_RUN_ID='1',TRANSFER_OUTCOME='success',TRANSFER_ID='1',TRANSFER_DIGEST='a'*64)
  run('bash','-c',shell,env=env);(d/'failed').touch();self.assertNotEqual(sp.run(['bash','-c',shell],env=env,capture_output=True).returncode,0)
  (d/'failed').unlink();env['TRANSFER_OUTCOME']='failure';self.assertNotEqual(sp.run(['bash','-c',shell],env=env,capture_output=True).returncode,0)
if __name__=='__main__':unittest.main()
