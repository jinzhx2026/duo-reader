"""Actual exact V9 outer child and shallow pretoolchain checks only."""
import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
sys.path.insert(0,str(Path(__file__).resolve().parent));import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.cwd=Path.cwd();cls.tmp=tempfile.TemporaryDirectory();cls.top=Path(cls.tmp.name).resolve();cls.repo=cls.top/'repo'
  sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True);os.chdir(cls.repo)
  cls.git('config','user.name','Offline F02 V9');cls.git('config','user.email','offline@example.invalid')
 @classmethod
 def tearDownClass(cls):os.chdir(cls.cwd);cls.tmp.cleanup()
 @classmethod
 def git(cls,*a,data=None):return sp.check_output(['git','-C',str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
 def commit(self,parent,files,message):
  self.git('read-tree',parent)
  for path,raw,mode in files:
   oid=self.git('hash-object','-w','--stdin',data=raw);self.git('update-index','--add','--cacheinfo',f'{mode},{oid},{path}')
  return self.git('commit-tree',self.git('write-tree'),'-p',parent,'-m',message)
 def child(self,raw=None,extra=(),message=g.MESSAGE,mode='100644'):
  raw=g.render(PARENT)[0].encode() if raw is None else raw
  return self.commit(PARENT,[(g.NEW,raw,mode),*extra],message)
 def test_exact_scope_and_old_receipt_unchanged(self):
  text,pins,anc=g.render(PARENT);g.verify(PARENT,self.child())
  self.assertEqual(len(pins),138);self.assertGreater(max(anc.values()),512);self.assertLess(max(anc.values())+8,1024)
  old=g.blob(g.ACTUAL,g.OLD).decode()
  tail=lambda t:t.split('          phase=SEAL\n',1)[1]
  self.assertEqual(tail(text),tail(old).replace(g.OLD_NS,g.NS).replace('F02_F03_FILES_MIGRATION_STATE_ONLY_V6','F02_F03_FILES_MIGRATION_STATE_ONLY_V9'))
  wf=yaml.safe_load(text);job=wf['jobs']['verify'];steps=job['steps'];run=steps[0]['run']
  self.assertEqual(wf['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]})
  self.assertEqual(wf['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False});self.assertEqual(wf['permissions'],{})
  self.assertIn(PARENT,job['if']);self.assertIn(g.MESSAGE,job['if']);self.assertIn("github.run_attempt == '1'",job['if'])
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],120)
  self.assertIn('F02 F03 FILES MIGRATION V9 INITIAL PS SOURCE ONLY OK',run);self.assertIn('F02 F03 MIGRATION V9 ENTRY INVOCATION EXIT %s',run)
  self.assertIn(g.DIR+'/entrypoint.py "$PWD" "$temp/build" "$temp/proof" "$GITHUB_RUN_ID" "$GITHUB_SHA" 3>&- || rc=$?',run)
  self.assertIn('ci/f02-f03-migration-origin-v6-draft/test_sender_receipt.py',run)
  self.assertIn('ci/f02-f03-migration-entry-v7-draft/test_entrypoint.py',run);self.assertIn('ci/f02-f03-runner-admission-v8-draft/test_entrypoint.py',run);self.assertIn('ci/f02-f03-runner-admission-v8-draft/test_admission.py',run)
  self.assertNotIn('NSPOSIXErrorDomain',run);self.assertNotIn('get_app_container',run)
  self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/'+g.NS+'-transfer-${{ github.run_id }}/diagnostics.age')
  for s in (steps[0],steps[2],steps[3]):sp.run(['bash','-n'],input=s['run'].encode(),check=True)
 def test_exact_child_and_drift(self):
  raw=g.render(PARENT)[0]
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('--depth=1024','--depth=512').encode()}):
   with self.assertRaises(RuntimeError):g.verify(PARENT,self.child(**opts))
  for p in (*g.PINS,g.DIR+'/extra.py','ci/f02-f03-migration-origin-v6-draft/diagnostic.py','ci/f02-v6-phase-localization-draft/localize.py','ci/f02-f03-migration-entry-v7-draft/entrypoint.py','ci/f02-f03-runner-admission-v8-draft/admission.py','DuoReader/SpreadReader.swift'):
   with self.subTest(path=p),self.assertRaises(RuntimeError):g.render(self.commit(PARENT,[(p,b'drift','100644')],'drift'))
  with self.assertRaises(RuntimeError):g.render(self.child())
 def test_actual_shallow_pretoolchain(self):
  text=g.render(PARENT)[0];head=self.child();self.git('update-ref','refs/heads/offline-f02-v9-initial-ps',head)
  run=yaml.safe_load(text)['jobs']['verify']['steps'][0]['run'];script=run.split('phase=ENCRYPTOR\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  fake=self.top/'fake';fake.mkdir();sent=self.top/'SENTINEL'
  for name in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
   p=fake/name;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
  for depth in (1024,512):
   with self.subTest(depth=depth),tempfile.TemporaryDirectory() as d:
    env=dict(os.environ,RUNNER_TEMP=d,GITHUB_SHA=head,GITHUB_RUN_ID='123',PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    out=sp.run(['bash','-c',script.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=600)
    self.assertEqual(out.returncode==0,depth==1024,out.stdout+out.stderr);self.assertEqual('F02 F03 FILES MIGRATION V9 INITIAL PS SOURCE ONLY OK' in out.stdout,depth==1024);self.assertFalse(sent.exists())
if __name__=='__main__':unittest.main()
