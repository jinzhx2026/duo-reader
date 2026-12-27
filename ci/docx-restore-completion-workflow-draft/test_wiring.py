"""Actual shallow source preflight, exact native tail and failure transport; no native."""
from pathlib import Path
import os,shutil,subprocess as sp,sys,tempfile,unittest
import yaml
import generate as g
REPO=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
def git(repo,*a):return sp.check_output(['git','-C',str(repo),*a],stderr=sp.DEVNULL).decode().strip()
def commit(repo,msg,*paths):
 git(repo,'add',*paths);git(repo,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm',msg);return git(repo,'rev-parse','HEAD')
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.top=Path(cls.temp.name).resolve();cls.repo=cls.top/'repo'
  sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(cls.repo)],check=True)
  git(cls.repo,'checkout','-q','--detach',PARENT)
  folder=cls.repo/g.DIR
  if not folder.exists():
   folder.mkdir()
   for n in g.FILES:shutil.copy(HERE/n,folder/n)
   cls.parent=commit(cls.repo,'source-only offline DOCX joint restoration',g.DIR)
  else:
   for n in g.FILES:assert (folder/n).read_bytes()==(HERE/n).read_bytes()
   cls.parent=PARENT
  cls.saved=Path.cwd();os.chdir(cls.repo)
  cls.text=g.render(cls.parent);cls.wf=yaml.safe_load(cls.text);cls.script=cls.wf['jobs']['verify']['steps'][0]['run']
 @classmethod
 def tearDownClass(cls):
  os.chdir(cls.saved);cls.temp.cleanup()
 def reset(self):git(self.repo,'reset','--hard',self.parent)
 def child(self,mode=0o644,message=g.MESSAGE,text=None):
  p=self.repo/g.NEW;p.write_text(self.text if text is None else text);p.chmod(mode)
  return commit(self.repo,message,g.NEW)
 def test_exact_actual_tail_and_scope(self):
  self.reset();wf=self.wf;job=wf['jobs']['verify'];script=self.script
  old,pins,refs,counts,*_=g.source(self.parent)
  self.assertEqual(len(pins),125);self.assertEqual(len(refs),22);self.assertLess(max(counts.values())+8,1024)
  self.assertGreaterEqual(max(counts.values()),512)
  self.assertEqual(wf['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]})
  self.assertEqual(wf['permissions'],{});self.assertEqual(wf['concurrency'],{'group':'duo-f04-independent-host-273','cancel-in-progress':False})
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],180)
  self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn(self.parent,job['if']);self.assertIn(g.MESSAGE,job['if']);self.assertIn('github.event.repository.private == false',job['if'])
  self.assertIn('--depth=1024 ',script);self.assertIn(g.SOURCE+'/test_native.py "$PWD" -v',script);self.assertIn('scope.classify(log,sys.argv[1])',script)
  # The entire actual TOOLCHAIN -> RUNTIME -> ENCRYPTOR -> one native case ->
  # SEAL -> transfer/outcome byte sequence changes only runner and namespace.
  marker='          phase=TOOLCHAIN\n'
  expected=old.split(marker,1)[1].replace(g.OLD_RUN+' 3>&- || result=fail',g.SOURCE+'/run.py 3>&- || result=fail').replace(g.OLD_NS,g.NS).replace('          phase=SEAL\n',g.GATE+'          phase=SEAL\n')
  self.assertEqual(self.text.split(marker,1)[1],expected)
  self.assertEqual(script.count('D09 ORIGINAL SAMPLE GATE OK '),1);self.assertEqual(script.count(g.SOURCE+'/run.py 3>&-'),1)
  self.assertIn('ci/d09/seal.py "$result"',script);self.assertIn('age --encrypt --recipient "$RECIPIENT"',script)
  self.assertIn('D09 DOCX ANCHOR PARSER_DECODER_BINDING_OK',script);self.assertIn('ci/docx-anchor-toolchain-v2-draft/setup.py toolchain',script);self.assertIn('ci/docx-anchor-toolchain-v2-draft/setup.py runtime',script)
  self.assertIn('steps.transfer.outputs.artifact-digest',job['steps'][2]['env']['TRANSFER_DIGEST'])
  for s in (job['steps'][0],job['steps'][2]):sp.run(['bash','-n'],input=s['run'].encode(),check=True)
  child=self.child();g.verify(self.parent,child)
  with self.assertRaises(ValueError):g.render(child)
  for opts in ({'mode':0o755},{'message':'Wrong trigger'},{'text':self.text.replace(g.SOURCE+'/run.py 3>&-',g.OLD_RUN+' 3>&-')}):
   self.reset();bad=self.child(**opts)
   with self.assertRaises(ValueError):g.verify(self.parent,bad)
  self.reset();p=self.repo/g.SOURCE/'scope.py';p.write_bytes(p.read_bytes()+b'\n');bad=commit(self.repo,'tampered source',g.SOURCE)
  with self.assertRaises(ValueError):g.render(bad)
  self.reset()
 def test_actual_shallow1024_and_old_depth_failure(self):
  self.reset();head=self.child();body=self.script.split('phase=TOOLCHAIN\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  for depth in (1024,512,256):
   top=self.top/('fetch'+str(depth));top.mkdir();temp=top/'runner';temp.mkdir();fake=top/'fake';fake.mkdir();sentinel=top/'NATIVE_WAS_RUN';alias=top/'tmpalias';alias.symlink_to(temp,target_is_directory=True)
   for n in ('swiftc','xcodebuild','xcrun','age','curl','xcodegen','simctl'):
    p=fake/n;p.write_text("#!/bin/sh\ntouch '"+str(sentinel)+"'\nexit 97\n");p.chmod(0o700)
   env={**os.environ,'RUNNER_TEMP':str(temp),'TMPDIR':str(alias),'GITHUB_SHA':head,'GITHUB_RUN_ID':'123','PATH':str(fake)+':'+os.environ['PATH']};env.pop('RUNNER_DEBUG',None)
   proc=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=420)
   self.assertEqual(proc.returncode==0,depth==1024,proc.stdout+proc.stderr);self.assertFalse(sentinel.exists())
   if depth==1024:
    self.assertEqual(proc.stdout.count(' PASS exit=0'),18);self.assertIn('CANDIDATE OK',proc.stdout);self.assertEqual(proc.stderr,'')
   else:self.assertNotIn('CANDIDATE OK',proc.stdout)
  self.reset()
 def test_expired_history_reserve(self):
  self.reset();_,_,_,counts,*_=g.source(self.parent);remaining=1024-8-max(counts.values());self.assertGreater(remaining,0)
  tree=git(self.repo,'rev-parse',self.parent+'^{tree}');p=self.parent
  for _ in range(remaining):
   p=git(self.repo,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit-tree',tree,'-p',p,'-m','same tree offline history')
  with self.assertRaises(ValueError):g.render(p)
if __name__=='__main__':unittest.main()
