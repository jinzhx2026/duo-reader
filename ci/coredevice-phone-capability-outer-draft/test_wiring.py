"""Offline exact source scope and shallow512 physical alias, intentional failed transfer."""
import os,re,subprocess as sp,tempfile,unittest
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
  git(cls.repo,'add',g.DIR);git(cls.repo,'-c','user.name=test','-c','user.email=test@example.invalid','commit','-m','synthetic outer');cls.parent=git(cls.repo,'rev-parse','HEAD')
  cls.text,cls.pins,cls.counts=g.render(cls.repo,cls.parent);p=cls.repo/g.NEW;p.write_text(cls.text);p.chmod(0o644);git(cls.repo,'add',g.NEW);git(cls.repo,'-c','user.name=test','-c','user.email=test@example.invalid','commit','-m',g.MESSAGE);cls.head=git(cls.repo,'rev-parse','HEAD')
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def test_exact_scope_one_sender_and_capability_only(self):
  g.verify(self.repo,self.parent,self.head);self.assertEqual(len(self.pins),24);self.assertEqual(self.text.count(g.SOURCE+'/run.py" --repo'),1)
  for x in ('group: duo-d09-root-273','timeout-minutes: 30','runs-on: xcode-27','retention-days: 1','test "$host_rc" = 1','PHONE_CAP_TEST_AGE','GITHUB_SHA="$GITHUB_SHA" GITHUB_RUN_ID="$GITHUB_RUN_ID"','COREDEVICE PHONE CAPABILITY CIPHERTEXT SHA256','31<s.st_size<=(1<<30)+(64<<20)'):
   self.assertIn(x,self.text)
  for x in ('downloadPlatform','downloadComponent','host_hardened.py 3>&-','workflow_dispatch','python3 -I -B "$PWD/'+g.SOURCE+'/run.py'):
   self.assertNotIn(x,self.text)
  self.assertEqual(self.text.count('actions/upload-artifact@'),1)
  first=self.text.split('      - name: Transfer one diagnostic ciphertext',1)[0];self.assertIn('cipher_sha="$(python3 -I -B ci/archive-live-generated-v5-draft/cipher_sha.py "$runner_temp/coredevice-phone-capability-transfer-',first)
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.parent)
  git(self.repo,'reset','--soft',self.parent);(self.repo/'extra').write_text('x');git(self.repo,'add','extra');git(self.repo,'-c','user.name=test','-c','user.email=test@example.invalid','commit','-m',g.MESSAGE)
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,git(self.repo,'rev-parse','HEAD'))
  git(self.repo,'reset','--hard',self.head)
 def test_actual_shallow512_physical_temp_and_shallow64_reject(self):
  s=self.text.split('        run: |\n',1)[1].split('      - name:',1)[0];shell='\n'.join(l[10:] for l in s.splitlines())+'\n';run('bash','-n',input=shell.encode())
  prefix=shell.split('phase=ENCRYPTOR\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  physical=self.base/'runner';physical.mkdir();alias=self.base/'alias';alias.symlink_to(physical,target_is_directory=True)
  env=dict(os.environ,RUNNER_TEMP=str(alias),GITHUB_RUN_ID='123',GITHUB_SHA=self.head);run('bash','-c',prefix,env=env)
  self.assertTrue((physical/'coredevice-phone-capability-transfer-123').is_dir());self.assertEqual(list(physical.glob('coredevice-phone-capability.*')),[])
  env['GITHUB_RUN_ID']='124';result=sp.run(['bash','-c',prefix.replace('--depth=512','--depth=64')],env=env,capture_output=True);self.assertNotEqual(result.returncode,0)
 def test_transfer_intentional_red_cleanup_exact(self):
  s=self.text.split('      - name: Validate actual transfer',1)[1].split('      - name: Remove only this diagnostic transfer',1)[0].split('        run: |\n',1)[1];body='\n'.join(l[10:] for l in s.splitlines())+'\n'
  env=dict(os.environ,TRANSFER_OUTCOME='success',TRANSFER_ID='1',TRANSFER_DIGEST='a'*64)
  self.assertEqual(sp.run(['bash','-c',body],env=env,capture_output=True).returncode,1);self.assertNotEqual(sp.run(['bash','-c',body],env=dict(env,TRANSFER_OUTCOME='failure'),capture_output=True).returncode,0)
  d=self.base/'clean';d.mkdir();x=d/'coredevice-phone-capability-transfer-1';x.mkdir();(x/'object.age').write_bytes(b'cipher');y=d/'unrelated';y.write_bytes(b'x')
  body=self.text.rsplit('        run: |\n',1)[1];body='\n'.join(l[10:] for l in body.splitlines())+'\n';run('bash','-c',body,env=dict(os.environ,RUNNER_TEMP=str(d),GITHUB_RUN_ID='1'));self.assertFalse(x.exists());self.assertEqual(y.read_bytes(),b'x')
if __name__=='__main__':unittest.main()
