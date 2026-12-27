"""Actual shallow source-only checks for each independent dormant case."""
import os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
SRC=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
def git(repo,*a):return sp.check_output(['git','-C',str(repo),*a],stderr=sp.DEVNULL).decode().strip()
def commit(repo,msg,*paths):
 git(repo,'add',*paths);git(repo,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm',msg);return git(repo,'rev-parse','HEAD')
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.root=Path(cls.temp.name).resolve();cls.repo=cls.root/'repo'
  sp.run(['git','clone','-q','--shared','--no-checkout',str(SRC),str(cls.repo)],check=True)
  git(cls.repo,'checkout','-q','--detach',REF);p=cls.repo/g.DIR
  if p.exists():
   for n in g.FILES:assert (p/n).read_bytes()==(HERE/n).read_bytes()
   cls.parent=REF
  else:
   p.mkdir()
   for n in g.FILES:shutil.copy(HERE/n,p/n)
   cls.parent=commit(cls.repo,'local dormant source only',g.DIR)
 @classmethod
 def tearDownClass(cls):cls.temp.cleanup()
 def test_each_case_source_and_scope(self):
  for case in g.CASES:
   with self.subTest(case=case):
    git(self.repo,'reset','--hard',self.parent)
    t,pins=g.render(self.repo,self.parent,case);new,message=g.CASES[case][2:4]
    old,prior=g.prior(self.repo,self.parent,case)
    expected=prior.split('          phase=ENCRYPTOR\n')[1].replace(old.PREFIX+'-',g.CASES[case][4]+'-').replace(old.ARTIFACT+'-',g.CASES[case][5]+'-')
    self.assertEqual(t.split('          phase=ENCRYPTOR\n')[1],expected)
    w=yaml.safe_load(t);j=w['jobs']['verify'];steps=j['steps'];s=steps[0]['run']
    self.assertEqual(w['on']['push']['paths'],[new]);self.assertEqual(w['concurrency']['group'],'duo-d09-root-273');self.assertEqual(j['runs-on'],'xcode-27');self.assertEqual(j['timeout-minutes'],120)
    self.assertIn(g.SETUP+' toolchain',s);self.assertIn(g.SETUP+' runtime',s);self.assertNotIn('c.metal()',s);self.assertIn('--depth=512',s)
    self.assertEqual(t.count('actions/upload-artifact@'),1)
    for step in steps:
     if 'run' in step:sp.run(['bash','-n'],input=step['run'].encode(),check=True)
    p=self.repo/new;p.write_text(t);head=commit(self.repo,message,new);g.verify(self.repo,self.parent,head,case)
    with self.assertRaises(ValueError):g.render(self.repo,head,case)
    body=s.split('phase=TOOLCHAIN\n')[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
    for depth in (512,256,64):
     with tempfile.TemporaryDirectory() as d:
      d=Path(d).resolve();real=d/'real';real.mkdir();alias=d/'alias';alias.symlink_to(real,target_is_directory=True);fake=d/'fake';fake.mkdir();sent=d/'sentinel'
      for n in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
       q=fake/n;q.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");q.chmod(0o700)
      env={**os.environ,'RUNNER_TEMP':str(real),'TMPDIR':str(alias),'GITHUB_SHA':head,'GITHUB_RUN_ID':'123','PATH':str(fake)+':'+os.environ['PATH']};env.pop('RUNNER_DEBUG',None)
      r=sp.run(['bash','-c',body.replace('--depth=512','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=360)
      self.assertEqual(r.returncode==0,depth==512,r.stdout+r.stderr);self.assertFalse(sent.exists())
      if depth==512:self.assertEqual(r.stdout.count(' PASS exit=0'),6+len(old.REGRESSIONS));self.assertIn('F04 SOURCE REGRESSIONS OK',r.stdout)
    git(self.repo,'reset','--hard',self.parent)
    q=self.repo/old.SENDER/old.RECEIPT_FILE;q.write_bytes(q.read_bytes()+b'\n');bad=commit(self.repo,'tamper',old.SENDER)
    with self.assertRaises(ValueError):g.render(self.repo,bad,case)
  git(self.repo,'reset','--hard',self.parent)
 def test_private_regression_output(self):
  t,_=g.render(self.repo,self.parent,'negative');s=yaml.safe_load(t)['jobs']['verify']['steps'][0]['run'];prefix=s.split('phase=REGRESSIONS\n',1)[1].split('run_regression FAILCLOSED ',1)[0]
  with tempfile.TemporaryDirectory() as d:
   p=sp.run(['bash','-s'],input=('set -euo pipefail\numask 077\nexec 3>&1\nexec >/dev/null 2>&1\ntemp='+d+'\n'+prefix+"run_regression PROBE test.py bash -c 'echo RAW_PRIVATE_SENTINEL; echo RAW_PRIVATE_SENTINEL >&2; exit 7'\n").encode(),capture_output=True)
   self.assertEqual(p.returncode,7);self.assertIn(b'FAIL exit=7',p.stdout);self.assertNotIn(b'RAW_PRIVATE_SENTINEL',p.stdout+p.stderr)
if __name__=='__main__':unittest.main()
