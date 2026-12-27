"""Offline exact scope, actual shallow history, partial fail-only transfer."""
import json,os,re,subprocess as sp,tempfile,types,unittest
from pathlib import Path
import generate as g,finalize as f
ROOT=Path.cwd().resolve()
def run(*a,**kw):return sp.run(a,check=True,stdout=sp.PIPE,stderr=sp.PIPE,**kw)
def git(p,*a):return run('git','-C',str(p),*a).stdout.decode().strip()
def private(root,name,raw):
 p=root/name;p.write_bytes(raw);p.chmod(0o600)
def manifest(root,ref,run_id):
 data={p.name:p.read_bytes() for p in root.iterdir() if p.name!='manifest.json'}
 private(root,'manifest.json',f.canon(dict(version='D09-1',result='fail',run=run_id,commit=ref,files={k:f.meta(v) for k,v in data.items()},missing=sorted(f.D09-set(data)))))
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.base=Path(cls.tmp.name).resolve();cls.repo=cls.base/'repo'
  run('git','clone','--shared','--no-checkout',str(ROOT),str(cls.repo));git(cls.repo,'checkout','--detach',g.FREEZE)
  (cls.repo/g.DIR).mkdir()
  for n in g.FILES:(cls.repo/g.DIR/n).write_bytes((Path(__file__).resolve().parent/n).read_bytes())
  git(cls.repo,'add',g.DIR);git(cls.repo,'-c','user.name=test','-c','user.email=test@example.invalid','commit','-m','synthetic outer source');cls.parent=git(cls.repo,'rev-parse','HEAD')
  cls.text,cls.pins,cls.counts=g.render(cls.repo,cls.parent);p=cls.repo/g.NEW;p.write_text(cls.text);p.chmod(0o644);git(cls.repo,'add',g.NEW);git(cls.repo,'-c','user.name=test','-c','user.email=test@example.invalid','commit','-m',g.MESSAGE);cls.head=git(cls.repo,'rev-parse','HEAD')
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def test_exact_single_child_and_no_extra_native_commands(self):
  g.verify(self.repo,self.parent,self.head);self.assertEqual(len(self.pins),23);self.assertEqual(len(self.counts),6);self.assertEqual(self.text.count(g.SOURCE+'/diagnostic.py run --repo'),1)
  for x in ('group: duo-d09-root-273','timeout-minutes: 36','runs-on: xcode-27','retention-days: 1','ci/d09/seal.py fail','GITHUB_SHA="$GITHUB_SHA" GITHUB_RUN_ID="$GITHUB_RUN_ID"','COREDEVICE DISPLAY READONLY CIPHERTEXT SHA256','finalize.py prepare'):
   self.assertIn(x,self.text)
  for x in ('simctl','downloadPlatform','downloadComponent','host_hardened.py 3>&-','devicectl device ','workflow_dispatch','recordVideo','age/age-keygen'):
   self.assertNotIn(x,self.text)
  self.assertEqual(self.text.count('actions/upload-artifact@'),1)
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.parent)
  git(self.repo,'reset','--soft',self.parent);(self.repo/'extra').write_text('x');git(self.repo,'add','extra');git(self.repo,'-c','user.name=test','-c','user.email=test@example.invalid','commit','-m',g.MESSAGE)
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,git(self.repo,'rev-parse','HEAD'))
  git(self.repo,'reset','--hard',self.head)
 def test_actual_shallow512_physical_temp_and_smaller_reject(self):
  s=self.text.split('        run: |\n',1)[1].split('      - name:',1)[0];shell='\n'.join(l[10:] for l in s.splitlines())+'\n';run('bash','-n',input=shell.encode())
  prefix=shell.split('phase=ENCRYPTOR\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  physical=self.base/'runner';physical.mkdir();alias=self.base/'alias';alias.symlink_to(physical,target_is_directory=True)
  env=dict(os.environ,RUNNER_TEMP=str(alias),GITHUB_RUN_ID='123',GITHUB_SHA=self.head);run('bash','-c',prefix,env=env)
  self.assertTrue((physical/'coredevice-display-readonly-transfer-123').is_dir());self.assertEqual(list(physical.glob('coredevice-display-readonly.*')),[])
  for depth,n in ((256,'124'),(64,'125')):
   env['GITHUB_RUN_ID']=n;result=sp.run(['bash','-c',prefix.replace('--depth=512','--depth='+str(depth))],env=env,capture_output=True);self.assertNotEqual(result.returncode,0)
 def test_transfer_intentionally_red_and_exact_cleanup(self):
  s=self.text.split('      - name: Validate actual transfer',1)[1].split('      - name: Remove only this diagnostic transfer',1)[0].split('        run: |\n',1)[1]
  body='\n'.join(l[10:] for l in s.splitlines())+'\n';env=dict(os.environ,TRANSFER_OUTCOME='success',TRANSFER_ID='1',TRANSFER_DIGEST='a'*64)
  self.assertEqual(sp.run(['bash','-c',body],env=env,capture_output=True).returncode,1)
  self.assertNotEqual(sp.run(['bash','-c',body],env=dict(env,TRANSFER_OUTCOME='failure'),capture_output=True).returncode,0)
  root=self.base/'cleanup';root.mkdir();a=root/'coredevice-display-readonly-transfer-1';a.mkdir();(a/'object.age').write_bytes(b'cipher');b=root/'unrelated';b.write_bytes(b'x')
  body=self.text.rsplit('        run: |\n',1)[1];body='\n'.join(l[10:] for l in body.splitlines())+'\n';run('bash','-c',body,env=dict(os.environ,RUNNER_TEMP=str(root),GITHUB_RUN_ID='1'));self.assertFalse(a.exists());self.assertEqual(b.read_bytes(),b'x')
 def test_existing_source_blocked_proof_unchanged(self):
  # Source host preflight failure is valid diagnostic, no commands/device.
  root=self.base/'normal';root.mkdir(mode=0o700);m=f.source(self.repo,self.head);report=m.base(False);report['blocker']='RuntimeError'
  report_raw=f.canon(report);log=f.canon({'coredeviceDisplay':report})+b'\n';private(root,'checks.json',report_raw);private(root,'run.log',log)
  self.assertEqual(f.prepare(self.repo,self.head,root,2),'source-diagnostic-replayed')
  self.assertEqual((root/'checks.json').read_bytes(),report_raw);self.assertEqual((root/'run.log').read_bytes(),log)
  manifest(root,self.head,'123');result=f.classify(self.repo,self.head,root,'123',self.head);self.assertFalse(result['capabilityPass']);self.assertFalse(result['strictCleanup'])
 def test_partial_fallback_preserves_bytes_and_rejects_tamper(self):
  for n,host_exit,partial in (('missing',2,{}),('partial',143,{'run.log':b'raw incomplete\nno final line','checks.json':b'{broken report','toolchain.txt':b''}),('replay',2,{'run.log':b'not a source log','checks.json':b'{}'})):
   root=self.base/n;root.mkdir(mode=0o700)
   for k,v in partial.items():private(root,k,v)
   self.assertEqual(f.prepare(self.repo,self.head,root,host_exit),'outer-incomplete-no-capability-proof')
   raw=(root/'run.log').read_bytes();self.assertTrue(raw.startswith(partial.get('run.log',b'')))
   if partial.get('checks.json'):self.assertEqual((root/'checks.json').read_bytes(),partial['checks.json'])
   manifest(root,self.head,'129');result=f.classify(self.repo,self.head,root,'129',self.head);self.assertEqual(result['classification'],'outer-incomplete-no-capability-proof');self.assertFalse(result['strictCleanup']);self.assertFalse(result['capabilityPass'])
   # Recreate synthetic manifest over changed raw. Independent original-prefix
   # replay must reject even if transport/member digests match the new bytes.
   if partial.get('run.log'):
    private(root,'run.log',b'X'+raw[1:]);manifest(root,self.head,'129')
    with self.assertRaises(ValueError):f.classify(self.repo,self.head,root,'129',self.head)
if __name__=='__main__':unittest.main()
