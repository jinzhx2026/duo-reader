"""Exact actual shallow D01 native wrapper wiring; no real Mac/external action."""
import os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
def git(repo,*a):return sp.check_output(['git','-C',str(repo),*a],stderr=sp.DEVNULL).decode().strip()
def commit(repo,*paths,message=g.MESSAGE):
 git(repo,'add',*paths);git(repo,'-c','user.name=Offline D01','-c','user.email=offline@example.invalid','commit','-qm',message);return git(repo,'rev-parse','HEAD')
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.t=tempfile.TemporaryDirectory();cls.top=Path(cls.t.name).resolve();cls.repo=cls.top/'repo'
  sp.run(['git','clone','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);git(cls.repo,'checkout','--detach',PARENT)
  folder=cls.repo/g.DIR
  if not folder.exists():folder.mkdir()
  for n in ('README.md','generate.py','test_wiring.py'):
   source=Path(__file__).resolve().with_name(n)
   if (folder/n).exists():assert (folder/n).read_bytes()==source.read_bytes(),'tracked package mismatch'
   else:shutil.copyfile(source,folder/n)
  if git(cls.repo,'status','--short','--untracked-files=all'):
   cls.parent=commit(cls.repo,g.DIR,message='Offline dormant D01 outer source only')
  else:cls.parent=PARENT
  cls.raw,cls.pins,cls.counts=g.render(cls.repo,cls.parent)
 @classmethod
 def tearDownClass(cls):cls.t.cleanup()
 def test_scope_and_one_case_private_path(self):
  wf=yaml.safe_load(self.raw);job=wf['jobs']['verify'];steps=job['steps'];script=steps[0]['run']
  self.assertEqual(wf['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]});self.assertEqual(wf['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False});self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],120)
  self.assertIn('!cancelled()',job['if']);self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn('python3 -B '+g.RECEIPT+'/run.py',script)
  self.assertIn('GITHUB_RUN_ID="$GITHUB_RUN_ID" GITHUB_SHA="$GITHUB_SHA"',script);self.assertIn('umask 077',script);self.assertIn('--depth=1024',script)
  self.assertNotIn('test_actual_pure_swift',script);self.assertNotIn('swiftc',script.split('phase=TOOLCHAIN')[0]);self.assertEqual(script.count('run_regression UI '),1);self.assertEqual(script.count('run_regression NATIVE_SOURCE '),1)
  self.assertIn('D01 RECENT CIPHERTEXT SHA256',script);self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/d01recent1024-transfer-${{ github.run_id }}/object.age');self.assertEqual(steps[1]['timeout-minutes'],3);self.assertEqual(steps[1]['id'],'transfer_ciphertext');self.assertIn('steps.transfer_ciphertext.outputs',steps[2]['env']['TRANSFER_DIGEST'])
  self.assertIn(g.COMPILE,self.pins);self.assertIn(g.D10,self.pins);self.assertIn('ci/e07-consent-native-draft/receipt.py',self.pins);self.assertGreater(max(self.counts.values()),512);self.assertLess(max(self.counts.values())+8,1024)
  sp.run(['bash','-n'],input=script.encode(),check=True)
  git(self.repo,'reset','--hard',self.parent);(self.repo/g.OLD).write_text(self.raw);old=commit(self.repo,g.OLD)
  with self.assertRaises(ValueError):g.render(self.repo,old)
  git(self.repo,'reset','--hard',self.parent);(self.repo/g.NEW).write_text(self.raw);head=commit(self.repo,g.NEW);g.verify(self.repo,self.parent,head)
  with self.assertRaises(ValueError):g.render(self.repo,head)
  git(self.repo,'reset','--hard',self.parent);(self.repo/g.NEW).write_text(self.raw);pin=self.repo/g.RECEIPT/'receipt.py';pin.write_bytes(pin.read_bytes()+b'\n');mixed=commit(self.repo,g.NEW,g.RECEIPT+'/receipt.py')
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,mixed)
  git(self.repo,'reset','--hard',self.parent);(self.repo/g.NEW).write_text(self.raw);wrong=commit(self.repo,g.NEW,message='Wrong exact trigger')
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,wrong)
  git(self.repo,'reset','--hard',self.parent);(self.repo/g.NEW).write_text(self.raw);(self.repo/g.NEW).chmod(0o755);mode=commit(self.repo,g.NEW)
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,mode)
  git(self.repo,'reset','--hard',self.parent)
 def test_actual_shallow_pretoolchain_and_no_native(self):
  git(self.repo,'reset','--hard',self.parent);(self.repo/g.NEW).write_text(self.raw);head=commit(self.repo,g.NEW)
  script=yaml.safe_load(self.raw)['jobs']['verify']['steps'][0]['run'];body=script.split('phase=TOOLCHAIN\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  with tempfile.TemporaryDirectory() as d:
   top=Path(d).resolve();real=top/'real';real.mkdir(mode=0o700);alias=top/'alias';alias.symlink_to(real,target_is_directory=True)
   fake=top/'fake-bin';fake.mkdir();sentinel=top/'NATIVE_WAS_RUN'
   for n in ('swiftc','swift','xcrun','xcodebuild','age'):
    ff=fake/n;ff.write_text("#!/bin/sh\ntouch '"+str(sentinel)+"'\nexit 97\n");ff.chmod(0o700)
   for depth,ok in ((1024,True),(512,False),(256,False),(64,False)):
    with tempfile.TemporaryDirectory(dir=real) as t:
     env={**os.environ,'RUNNER_TEMP':t,'GITHUB_SHA':head,'GITHUB_RUN_ID':'123','TMPDIR':str(alias),'PATH':str(fake)+':'+os.environ['PATH']};env.pop('RUNNER_DEBUG',None)
     z=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=420)
     self.assertEqual(z.returncode==0,ok,z.stdout+z.stderr);self.assertFalse(sentinel.exists(),'native execution before toolchain')
     if ok:self.assertEqual(z.stdout.count(' PASS exit=0'),2);self.assertIn('D01 RECENT SOURCE REGRESSIONS OK',z.stdout);self.assertEqual(z.stderr,'')
     else:self.assertNotIn('D01 RECENT SOURCE REGRESSIONS OK',z.stdout)
  git(self.repo,'reset','--hard',self.parent)
 def test_public_diagnostics_exclude_raw(self):
  script=yaml.safe_load(self.raw)['jobs']['verify']['steps'][0]['run'];prefix=script.split('phase=SOURCE_STATIC\n',1)[1].split('run_regression UI',1)[0]
  with tempfile.TemporaryDirectory() as d:
   z=sp.run(['bash','-s'],input=('set -euo pipefail\numask 077\nexec 3>&1\nexec >/dev/null 2>&1\ntemp='+str(Path(d).resolve())+'\n'+prefix+"run_regression PROBE test.py bash -c 'echo RAW_PRIVATE_SENTINEL; echo RAW_PRIVATE_SENTINEL >&2; exit 7'\n").encode(),capture_output=True)
   self.assertEqual(z.returncode,7);self.assertIn(b'FAIL exit=7',z.stdout);self.assertNotIn(b'RAW_PRIVATE_SENTINEL',z.stdout+z.stderr)
if __name__=='__main__':unittest.main()
