"""Offline exact source scope, shallow512 real path, failed diagnostic transfer only."""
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
 def test_exact_child_wrong_scope_and_short_help_only(self):
  g.verify(self.repo,self.parent,self.head);self.assertEqual(len(self.pins),12);self.assertEqual(self.text.count(g.SOURCE+'/help.py run --repo'),1)
  for x in ('group: duo-d09-root-273','timeout-minutes: 15','runs-on: xcode-27','retention-days: 1','test "$host_rc" = 2','ci/d09/seal.py fail','age/age age/age-keygen','COREDEVICE SCREENRECORDING HELP CIPHERTEXT SHA256'):
   self.assertIn(x,self.text)
  for x in ('simctl','downloadPlatform','downloadComponent','host_hardened.py 3>&-','devicectl device ','workflow_dispatch'):
   self.assertNotIn(x,self.text)
  self.assertEqual(self.text.count('actions/upload-artifact@'),1)
  first=self.text.split('      - name: Transfer one diagnostic ciphertext',1)[0]
  self.assertIn('cipher_sha="$(python3 -I -B ci/archive-live-generated-v5-draft/cipher_sha.py "$runner_temp/coredevice-screenrecording-help-transfer-',first)
  self.assertNotIn('$RUNNER_TEMP/coredevice-screenrecording-help-transfer-',first)
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.parent)
  git(self.repo,'reset','--soft',self.parent);(self.repo/'extra').write_text('x');git(self.repo,'add','extra');git(self.repo,'-c','user.name=test','-c','user.email=test@example.invalid','commit','-m',g.MESSAGE)
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,git(self.repo,'rev-parse','HEAD'))
  git(self.repo,'reset','--hard',self.head)
 def test_actual_shallow512_physical_temp_and_shallow64_reject(self):
  s=self.text.split('        run: |\n',1)[1].split('      - name:',1)[0];shell='\n'.join(l[10:] for l in s.splitlines())+'\n';run('bash','-n',input=shell.encode())
  prefix=shell.split('phase=ENCRYPTOR\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  # Exact source mode is Linux safe and is included in the preflight.
  physical=self.base/'runner';physical.mkdir();alias=self.base/'alias';alias.symlink_to(physical,target_is_directory=True)
  env=dict(os.environ,RUNNER_TEMP=str(alias),GITHUB_RUN_ID='123',GITHUB_SHA=self.head);run('bash','-c',prefix,env=env)
  self.assertTrue((physical/'coredevice-screenrecording-help-transfer-123').is_dir());self.assertEqual(list(physical.glob('coredevice-screenrecording-help.*')),[])
  env['GITHUB_RUN_ID']='124';result=sp.run(['bash','-c',prefix.replace('--depth=512','--depth=64')],env=env,capture_output=True);self.assertNotEqual(result.returncode,0)
 def test_transfer_intentional_red_and_cleanup_scope(self):
  s=self.text.split('      - name: Validate actual transfer',1)[1].split('      - name: Remove only this diagnostic transfer',1)[0].split('        run: |\n',1)[1]
  body='\n'.join(l[10:] for l in s.splitlines())+'\n';env=dict(os.environ,TRANSFER_OUTCOME='success',TRANSFER_ID='1',TRANSFER_DIGEST='a'*64)
  self.assertEqual(sp.run(['bash','-c',body],env=env,capture_output=True).returncode,1)
  self.assertNotEqual(sp.run(['bash','-c',body],env=dict(env,TRANSFER_OUTCOME='failure'),capture_output=True).returncode,0)
  d=self.base/'clean';d.mkdir();x=d/'coredevice-screenrecording-help-transfer-1';x.mkdir();(x/'object.age').write_bytes(b'cipher');y=d/'unrelated';y.write_bytes(b'x')
  body=self.text.rsplit('        run: |\n',1)[1];body='\n'.join(l[10:] for l in body.splitlines())+'\n';run('bash','-c',body,env=dict(os.environ,RUNNER_TEMP=str(d),GITHUB_RUN_ID='1'));self.assertFalse(x.exists());self.assertEqual(y.read_bytes(),b'x')
if __name__=='__main__':unittest.main()
