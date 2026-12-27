"""Exact V3 dormant workflow, real local shallow source stage, no native."""
import json,os,re,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import generate as g
import yaml
REPO=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/'repo'
  sp.run(['git','clone','--shared','--no-checkout',str(REPO),str(cls.repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);cls.git('checkout','--detach',PARENT);cls.git('config','user.name','Offline migration V3');cls.git('config','user.email','offline@example.invalid');cls.text=g.render(cls.repo,PARENT);cls.steps=yaml.safe_load(cls.text)['jobs']['verify']['steps']
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @classmethod
 def git(cls,*a,data=None):return sp.check_output(['git','-C',str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
 def commit(self,parent,files,message):
  self.git('read-tree',parent)
  for p,raw,mode in files:
   oid=self.git('hash-object','-w','--stdin',data=raw);self.git('update-index','--add','--cacheinfo',f'{mode},{oid},{p}')
  return self.git('commit-tree',self.git('write-tree'),'-p',parent,'-m',message)
 def child(self,raw=None,extra=(),message=g.MESSAGE,mode='100644'):
  return self.commit(PARENT,[(g.NEW,self.text.encode() if raw is None else raw,mode),*extra],message)
 def test_exact_scope_and_original_transport(self):
  old,pins,refs,counts,ci,oldci,parent=g.source(self.repo,PARENT);self.assertEqual(len(pins),84);self.assertEqual(len(refs),26);self.assertLess(max(counts.values())+8,512)
  self.assertEqual(self.text,g.transform(old,pins,refs,counts,ci,oldci,parent));head=self.child();g.verify(self.repo,PARENT,head)
  wf=yaml.safe_load(self.text);job=wf['jobs']['verify'];run=self.steps[0]['run']
  self.assertEqual(wf['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]});self.assertEqual(wf['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False});self.assertEqual(wf['permissions'],{})
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],120);self.assertIn("github.run_attempt == '1'",job['if'])
  for term in (g.VERSION,g.SOURCE+'/test_runtime.py',g.OLD_SOURCE+'/test_preflight.py','0<s.st_size<=8<<20','9437184','--depth=512','setupLedger'):
   self.assertIn(term,run)
  self.assertEqual(run.count('diagnostic.diagnostic('),1);self.assertNotIn('downloadPlatform',run);self.assertNotIn('recordingAttempted=True',run);self.assertNotIn('test_execution.py "$PWD" -q',run)
  # Source prefix and exact V3 diagnostic path differ; after SEAL only
  # versioned fallback/envelope and transfer identity/marker change.
  want=old.split('          phase=SEAL\n',1)[1].replace("dict(schema='F02-F03-FILES-MIGRATION-NATIVE-STATE-1',run=","dict(schema='F02-F03-FILES-MIGRATION-NATIVE-STATE-1',runtimeAdmissionVersion='"+g.VERSION+"',run=").replace("          assert 'setupLedger' in r or (not r['diagnosticCompleted'] and r.get('blocker')=='UnexpectedInvocationExit')","          assert r['runtimeAdmissionVersion']=='"+g.VERSION+"'\n          assert 'setupLedger' in r or (not r['diagnosticCompleted'] and r.get('blocker')=='UnexpectedInvocationExit')").replace('F02_F03_FILES_MIGRATION_STATE_ONLY_V2',g.MARKER).replace(g.OLD_NS,g.NS)
  self.assertEqual(self.text.split('          phase=SEAL\n',1)[1],want)
  for step in (self.steps[0],self.steps[2],self.steps[3]):sp.run(['bash','-n'],input=step['run'].encode(),check=True)
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':self.text.replace('diagnostic.diagnostic','diagnostic.fake').encode()}):
   with self.assertRaises(ValueError):g.verify(self.repo,PARENT,self.child(**opts))
  with self.assertRaises(ValueError):g.render(self.repo,head)
  for p in (g.OLD,g.SOURCE+'/runtime_policy.py',g.SOURCE+'/receipt.py','ci/f02-f03-files-migration-native-draft/lifecycle.py','DuoReader/CollectionPassages.swift'):
   with self.subTest(path=p),self.assertRaises(ValueError):g.render(self.repo,self.commit(PARENT,[(p,b'drift','100644')],'drift'))
 def test_actual_shallow_no_native(self):
  head=self.child();g.verify(self.repo,PARENT,head);self.git('update-ref','refs/heads/offline-f23-v3',head)
  body=self.steps[0]['run'].split('phase=ENCRYPTOR',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  for depth in (512,256,64):
   with tempfile.TemporaryDirectory() as d:
    root=Path(d).resolve();fake=root/'fake';fake.mkdir();sent=root/'SENTINEL';real=root/'runner-physical';real.mkdir();runner=root/'runner-link';runner.symlink_to(real,target_is_directory=True)
    for n in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
     p=fake/n;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,GITHUB_RUN_ID='123',PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    x=sp.run(['bash','-c',body.replace('--depth=512','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=420)
    self.assertEqual(x.returncode==0,depth==512,x.stdout);self.assertEqual(g.STATIC in x.stdout,depth==512);self.assertFalse(sent.exists());self.assertFalse(any(p.name.startswith(g.NS+'.') for p in real.iterdir()))
 def test_v3_fallback_and_envelope_negatives(self):
  run=self.steps[0]['run'];fallback=run.split("<<'MIGRATION_FALLBACK'\n",1)[1].split('\nMIGRATION_FALLBACK',1)[0];env=run.split("<<'MIGRATION_ENVELOPE'\n",1)[1].split('\nMIGRATION_ENVELOPE',1)[0]
  with tempfile.TemporaryDirectory() as d:
   path=Path(d)/'fallback.json';ref='a'*40
   sp.run([sys.executable,'-I','-B','-',str(path),'123',ref],input=fallback,text=True,check=True)
   data=json.loads(path.read_bytes());self.assertEqual(data['runtimeAdmissionVersion'],g.VERSION)
   def check():return sp.run([sys.executable,'-I','-B','-',str(path),'123',ref],input=env,text=True,capture_output=True)
   self.assertEqual(check().stdout.strip(),'blocked')
   for kind in ('missing','wrong','native','run','complete'):
    m=dict(data)
    if kind=='missing':m.pop('runtimeAdmissionVersion')
    elif kind=='wrong':m['runtimeAdmissionVersion']='other'
    elif kind=='native':m['productEvidence']=True
    elif kind=='run':m['run']='456'
    elif kind=='complete':m['diagnosticCompleted']=True
    path.write_text(json.dumps(m,sort_keys=True,separators=(',',':')))
    with self.subTest(kind=kind):self.assertNotEqual(check().returncode,0)
 def test_transfer_red_and_owned_cleanup(self):
  steps=self.steps
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);owned=root/(g.NS+'-transfer-123');owned.mkdir();(owned/'diagnostics.age').write_bytes(b'synthetic')
   other=root/(g.NS+'-transfer-456');other.mkdir();(other/'diagnostics.age').write_bytes(b'untouched')
   prior=root/(g.OLD_NS+'-transfer-123');prior.mkdir();(prior/'diagnostics.age').write_bytes(b'prior')
   for outcome,ident,digest in [('success','123','a'*64),('failure','123','a'*64),('success','','a'*64),('success','123','bad')]:
    env=dict(os.environ,RUNNER_TEMP=d,GITHUB_RUN_ID='123',TRANSFER_OUTCOME=outcome,TRANSFER_ID=ident,TRANSFER_DIGEST=digest);self.assertNotEqual(sp.run(['bash','-c',steps[2]['run']],env=env).returncode,0)
   sp.run(['bash','-c',steps[3]['run']],env=dict(os.environ,RUNNER_TEMP=d,GITHUB_RUN_ID='123'),check=True)
   self.assertFalse(owned.exists());self.assertEqual((other/'diagnostics.age').read_bytes(),b'untouched');self.assertEqual((prior/'diagnostics.age').read_bytes(),b'prior')
 def test_reserve_refusal(self):
  _,_,_,counts,_,_,_=g.source(self.repo,PARENT);remaining=512-8-max(counts.values());self.assertGreater(remaining,0)
  tree=self.git('rev-parse',PARENT+'^{tree}');parent=PARENT
  for _ in range(remaining):parent=self.git('commit-tree',tree,'-p',parent,'-m','offline synthetic depth expiry')
  with self.assertRaises(ValueError):g.render(self.repo,parent)
if __name__=='__main__':unittest.main()
