"""Exact B12 Linux dormant workflow, actual shallow source preflight only."""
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
  cls.git('config','user.name','Offline B12 Linux');cls.git('config','user.email','offline@example.invalid')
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
 def test_exact_scope_and_actual_linux_toolchain(self):
  text,pins,anc=g.render(PARENT);g.verify(PARENT,self.child())
  self.assertEqual(len(pins),9);self.assertGreater(max(anc.values()),512);self.assertLess(max(anc.values())+8,1024)
  wf=yaml.safe_load(text);job=wf['jobs']['pure-swift'];run=job['steps'][0]['run']
  self.assertEqual(wf['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]})
  self.assertEqual(wf['concurrency'],{'group':'duo-f04-independent-host-273','cancel-in-progress':False});self.assertEqual(wf['permissions'],{})
  self.assertIn(PARENT,job['if']);self.assertIn(g.MESSAGE,job['if']);self.assertIn("github.run_attempt == '1'",job['if'])
  self.assertEqual(job['runs-on'],'ubuntu-24.04');self.assertEqual(job['timeout-minutes'],5);self.assertEqual(len(job['steps']),1)
  self.assertIn('Swift version 6[.]4[.]3',run);self.assertIn('Target: x86_64-unknown-linux-gnu',run)
  self.assertIn('DraftSelectionEvidence.swift DraftSelectionChecks.swift -o selection-test',run);self.assertIn('B12_DRAFT_SELECTION_EVIDENCE_HOST_OK',run)
  self.assertNotIn('LocalInsightRequest.swift',run);self.assertNotIn('actions/upload-artifact',text);self.assertNotIn('secrets.',text)
  self.assertIn('unset GH_TOKEN GITHUB_TOKEN ACTIONS_RUNTIME_TOKEN GITHUB_ENV GITHUB_OUTPUT GITHUB_STEP_SUMMARY',run)
  sp.run(['bash','-n'],input=run.encode(),check=True)
 def test_exact_child_and_drift(self):
  raw=g.render(PARENT)[0]
  for opts in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('--depth=1024','--depth=512').encode()}):
   with self.assertRaises(RuntimeError):g.verify(PARENT,self.child(**opts))
  for p in (*g.PINS,g.DIR+'/extra.swift','DuoReader/ReadingNote.swift'):
   with self.subTest(path=p),self.assertRaises(RuntimeError):g.render(self.commit(PARENT,[(p,b'drift','100644')],'drift'))
  with self.assertRaises(RuntimeError):g.render(self.child())
 def test_actual_shallow_pretoolchain(self):
  text=g.render(PARENT)[0];head=self.child();self.git('update-ref','refs/heads/offline-b12-linux',head)
  run=yaml.safe_load(text)['jobs']['pure-swift']['steps'][0]['run'];script=run.split('phase=TOOLCHAIN\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  fake=self.top/'fake';fake.mkdir();sent=self.top/'SENTINEL'
  for name in ('swift','swiftc','curl','xcrun','simctl'):
   p=fake/name;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
  for depth in (1024,512,256):
   with self.subTest(depth=depth),tempfile.TemporaryDirectory() as d:
    env=dict(os.environ,RUNNER_TEMP=d,GITHUB_SHA=head,PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    out=sp.run(['bash','-c',script.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=90)
    self.assertEqual(out.returncode==0,depth==1024,out.stdout+out.stderr);self.assertEqual('B12 DRAFT SELECTION LINUX INPUTS OK' in out.stdout,depth==1024);self.assertFalse(sent.exists())
if __name__=='__main__':unittest.main()
