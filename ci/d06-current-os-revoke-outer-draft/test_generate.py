"""Exact host regression local child and actual shallow pretoolchain checks; no native."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/'repo'
  sp.run(['git','clone','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
  cls.git('config','user.name','Offline D06 current OS revoke');cls.git('config','user.email','offline@example.invalid')
  if not g.row(cls.repo,PARENT,g.DIR):
   cls.parent=cls.commit(PARENT,[(g.DIR+'/'+n,(HERE/n).read_bytes(),'100644') for n in g.FILES],'offline exact renderer package')
  else:cls.parent=PARENT
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @classmethod
 def git(cls,*a,data=None):return sp.check_output(['git','-C',str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
 @classmethod
 def commit(cls,parent,files,message):
  cls.git('read-tree',parent)
  for path,raw,mode in files:
   oid=cls.git('hash-object','-w','--stdin',data=raw);cls.git('update-index','--add','--cacheinfo',f'{mode},{oid},{path}')
  return cls.git('commit-tree',cls.git('write-tree'),'-p',parent,'-m',message)
 def child(self,parent=None,raw=None,extra=(),message=g.MESSAGE,mode='100644'):
  parent=self.parent if parent is None else parent
  raw=g.render(self.repo,parent)[0].encode() if raw is None else raw
  return self.commit(parent,[(g.NEW,raw,mode),*extra],message)
 def test_exact_scope_and_no_duplicate(self):
  raw,pins,counts=g.render(self.repo,self.parent);head=self.child();g.verify(self.repo,self.parent,head)
  self.assertEqual(len(pins),315);self.assertLess(max(counts.values())+8,1024)
  wf=yaml.safe_load(raw);job=wf['jobs']['verify'];steps=job['steps'];run=steps[0]['run']
  self.assertEqual(wf['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]})
  self.assertEqual(wf['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False});self.assertEqual(wf['permissions'],{})
  self.assertIn('github.event.repository.private == false',job['if'])
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],100)
  self.assertIn('github.event.repository.private == false',job['if'])
  self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn(self.parent,job['if'])
  self.assertEqual(run.count(g.EXEC+'/invoke.py --repo'),1);self.assertIn(g.EXEC+'/test_native.py "$PWD" -q',run)
  self.assertIn('runner_temp="$(cd "$RUNNER_TEMP" && pwd -P)"',run);self.assertIn('--depth=1024',run)
  self.assertIn(' -le 9437184',run);self.assertIn('D06-CURRENT-OS-REVOKE-STATE-1',run)
  self.assertNotIn('ci/d06-authorized-transfer-execution-draft/invoke.py --repo',run);self.assertNotIn('ci/d06-current-authorization-host-draft/invoke.py --repo',run)
  self.assertNotIn('simctl privacy',run);self.assertNotIn('downloadPlatform',run);self.assertNotIn('import diagnostic',run);self.assertIn('exit 1',steps[2]['run'])
  self.assertEqual(steps[1]['with']['path'],'$'+'{{ runner.temp }}/d06-current-os-revocation-state-v1-transfer-$'+'{{ github.run_id }}/diagnostics.age')
  for s in (steps[0],steps[2],steps[3]):sp.run(['bash','-n'],input=s['run'].encode(),check=True)
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('invoke.py --repo','fake.py --repo').encode()}):
   with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.child(**opts))
  with self.assertRaises(ValueError):g.render(self.repo,head)
  for path in (g.OLD,g.TRANSFER,g.SELECTED_WF,g.BUILD,g.SOURCE+'/prepare.py',g.SOURCE+'/D06CurrentOSRevokeTests.swift',g.EXEC+'/invoke.py',g.EXEC+'/transaction.py',g.EXEC+'/receipt.py','ci/duo-pose-metal-prefix-v5-draft/run.py','ci/coredevice-phone-capability-runtime-v2-draft/diagnostic.py','DuoReader/SourcePolicy.swift',g.DIR+'/extra.py'):
   with self.subTest(path=path),self.assertRaises(ValueError):g.render(self.repo,self.commit(self.parent,[(path,b'drift','100644')],'drift'))
 def test_actual_shallow_pretoolchain(self):
  # Current real ancestor count already exceeds 512; do not manufacture history.
  padded=self.parent
  raw,_,counts=g.render(self.repo,padded);self.assertGreater(max(counts.values()),512);self.assertLess(max(counts.values())+8,1024)
  head=self.child(parent=padded);g.verify(self.repo,padded,head);self.git('update-ref','refs/heads/offline-d06-current-os-revocation-state-v1',head)
  run=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];body=run.split('phase=ENCRYPTOR',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  for depth in (1024,512,256):
   with self.subTest(depth=depth),tempfile.TemporaryDirectory() as d:
    root=Path(d).resolve();fake=root/'fake';fake.mkdir();sent=root/'SENTINEL';real=root/'runner-physical';real.mkdir();runner=root/'runner-link';runner.symlink_to(real,target_is_directory=True)
    for n in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
     p=fake/n;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,GITHUB_RUN_ID='123',PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    x=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=360)
    self.assertEqual(x.returncode==0,depth==1024,x.stdout+x.stderr);self.assertEqual('D06 CURRENT OS REVOKE SOURCE ONLY OK' in x.stdout,depth==1024);self.assertFalse(sent.exists(),'native/age before toolchain')
    self.assertFalse(any(x.name.startswith('d06-current-os-revocation-state-v1.') for x in real.iterdir()))
 def test_strict_reserve(self):
  g.reserve(1014)
  with self.assertRaises(ValueError):g.reserve(1015)
  with self.assertRaises(ValueError):g.reserve(-1)
 def test_private_envelope_and_intentional_red_cleanup(self):
  steps=yaml.safe_load(g.render(self.repo,self.parent)[0])['jobs']['verify']['steps'];run=steps[0]['run']
  body=run.split("<<'MIGRATION_ENVELOPE'\n",1)[1].split('\nMIGRATION_ENVELOPE',1)[0]
  import json
  base=dict(schema=g.SCHEMA,run='123',commit='a'*40,scope=g.SCOPE,productEvidence=False,recordingAttempted=False,visual='not-evaluated',diagnosticCompleted=False,blocker='UnexpectedInvocationExit')
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);plain=root/'report.json'
   for delta,expected in [({},'blocked'),({'schema':'old'},None),({'productEvidence':True},None),({'recordingAttempted':True},None),({'actualOSRevocationTransaction':True},None),({'diagnosticCompleted':True},None),({'diagnosticCompleted':'true'},None)]:
    obj={**base,**delta};plain.write_bytes(json.dumps(obj,sort_keys=True,separators=(',',':')).encode())
    p=sp.run([sys.executable,'-I','-B','-',str(plain),'123','a'*40],input=body.encode(),capture_output=True)
    self.assertEqual(p.returncode==0,expected is not None)
    if expected:self.assertEqual(p.stdout.decode().strip(),expected)
   # Actual receiver independently rejects fabricated complete envelopes; the
   # static current source suite checks the full synthetic transaction negatives.
   owned=root/(g.NS+'-transfer-123');owned.mkdir();(owned/'diagnostics.age').write_bytes(b'synthetic')
   other=root/(g.NS+'-transfer-456');other.mkdir();(other/'diagnostics.age').write_bytes(b'untouched')
   prior=root/'f02-f03-real-files-migration-state-v4-transfer-123';prior.mkdir();(prior/'diagnostics.age').write_bytes(b'prior')
   for outcome,ident,digest in [('success','123','a'*64),('failure','123','a'*64),('success','','a'*64),('success','123','bad')]:
    env=dict(os.environ,RUNNER_TEMP=d,GITHUB_RUN_ID='123',TRANSFER_OUTCOME=outcome,TRANSFER_ID=ident,TRANSFER_DIGEST=digest)
    self.assertNotEqual(sp.run(['bash','-c',steps[2]['run']],env=env).returncode,0)
   env=dict(os.environ,RUNNER_TEMP=d,GITHUB_RUN_ID='123');sp.run(['bash','-c',steps[3]['run']],env=env,check=True)
   self.assertFalse(owned.exists());self.assertEqual((other/'diagnostics.age').read_bytes(),b'untouched');self.assertEqual((prior/'diagnostics.age').read_bytes(),b'prior')
if __name__=='__main__':unittest.main()
