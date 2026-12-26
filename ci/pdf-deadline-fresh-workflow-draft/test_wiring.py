import hashlib,os,re,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import build_wiring as g
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
AGE=Path(os.environ.get('PDF_TEST_AGE',str(REPO.parent/'tools-local/age/age'))).resolve()
class Test(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.tmp.cleanup);cls.top=Path(cls.tmp.name).resolve();cls.repo=cls.top/'repo'
  sp.run(['git','clone','-q','--shared',str(REPO),str(cls.repo)],check=True)
  g.git(cls.repo,'checkout','-q','--detach',g.git(REPO,'rev-parse','HEAD').decode().strip())
  dest=cls.repo/g.FOLDER;dest.mkdir(parents=True,exist_ok=True)
  for n in ('build_wiring.py','test_wiring.py','README.md'):shutil.copyfile(HERE/n,dest/n)
  if g.git(cls.repo,'status','--porcelain','--untracked-files=all','--',g.FOLDER):cls.commit('Dormant PDF fresh generator',[g.FOLDER])
  cls.parent=g.git(cls.repo,'rev-parse','HEAD').decode().strip()
 @classmethod
 def commit(cls,msg,paths):
  g.git(cls.repo,'add','--',*paths);g.git(cls.repo,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-q','-m',msg)
 def test_actual_shallow_full_regression_and_native_identical(self):
  text=g.render(self.repo,self.parent);old=g.git(self.repo,'show',g.BASE+':'+g.OLD).decode()
  self.assertEqual(text.split('          phase=NATIVE\n',1)[1],old.split('          phase=NATIVE\n',1)[1].replace('d09-pdf-dual-deadline-','d09-pdf-dual-deadline-fresh-'))
  self.assertTrue(set(g.inputs(old).items())<=set(g.inputs(text).items()));self.assertEqual(len(g.inputs(text)),102)
  run=text.split('        run: |\n',1)[1].split('      - name: Admit bounded ciphertext transfer',1)[0]
  script='\n'.join(line[10:] for line in run.splitlines());sp.run(['bash','-n'],input=script,text=True,check=True)
  p=self.repo/g.NEW;p.write_text(text);self.commit(g.MESSAGE,[g.NEW]);head=g.git(self.repo,'rev-parse','HEAD').decode().strip();g.verify_activation(self.repo,self.parent,head)
  with self.assertRaises(ValueError):g.render(self.repo,head)
  g.git(self.repo,'branch','offline-pdf-fresh',head)
  shallow=self.top/'shallow';sp.run(['git','clone','-q','--depth=256','--no-tags','--branch','offline-pdf-fresh','file://'+str(self.repo),str(shallow)],check=True)
  self.assertEqual(g.git(shallow,'rev-parse','--is-shallow-repository').strip(),b'true')
  for ref,count in re.findall(r'git rev-list --count ([0-9a-f]{40})\.\.HEAD\)" = "([0-9]+)"',text):
   g.git(shallow,'merge-base','--is-ancestor',ref,'HEAD')
   self.assertEqual(g.git(shallow,'rev-list','--count',ref+'..HEAD').decode().strip(),count)
  for p,d in g.inputs(text).items():self.assertEqual(hashlib.sha256((shallow/p).read_bytes()).hexdigest(),d,p)
  private=self.top/'private';private.mkdir(mode=0o700);real=self.top/'real';real.mkdir();alias=self.top/'alias';alias.symlink_to(real,target_is_directory=True)
  env=dict(os.environ,temp=str(private),TMPDIR=str(alias),GITHUB_SHA=head)
  block='phase=REGRESSIONS\n'+script.split('phase=REGRESSIONS\n',1)[1].split('phase=TOOLCHAIN\n',1)[0]
  result=sp.run(['bash','-c','set -euo pipefail; umask 077; exec 3>&1; exec >/dev/null 2>&1\n'+block],cwd=shallow,env=env,capture_output=True,text=True)
  self.assertEqual(result.returncode,0,result.stdout)
  self.assertEqual(result.stderr,'')
  for label in g.LABELS:self.assertRegex(result.stdout,r'(?m)^PDF DUAL REGRESSION '+label+r' script=.++ END utc=[0-9TZ:-]+ PASS exit=0$'.replace('.++','.+'))
  self.assertIn('PDF_DUAL_DEADLINE_REGRESSIONS OK',result.stdout);self.assertIn('CANDIDATE OK',result.stdout)
  self.assertEqual(g.git(shallow,'status','--short','--untracked-files=all'),b'')
  if AGE.is_file():
   self.assertEqual(sp.check_output([str(AGE),'--version'],text=True).strip(),'v1.3.1')
   dest=shallow.parent/'tools-local/age/age';dest.parent.mkdir(parents=True);shutil.copyfile(AGE,dest);dest.chmod(0o700)
   line=next(x for x in script.splitlines() if x.startswith('run_regression AGE-SMOKE'))
   prefix=g.regression_prefix().split('regression_utc() {',1)[1]
   ageblock='regression_tmp="'+str(private/'regression-tmp')+'"\nregression_utc() {'+prefix+'\n'+line
   result=sp.run(['bash','-c','set -euo pipefail; umask 077; exec 3>&1; exec >/dev/null 2>&1\n'+ageblock],cwd=shallow,env=env,capture_output=True,text=True)
   self.assertEqual(result.returncode,0,result.stdout);self.assertIn('AGE-SMOKE',result.stdout);self.assertIn('PASS exit=0',result.stdout)
  else:self.skipTest('authorized local v1.3.1 age unavailable; actual synthetic age commands not run')
 def test_fixed_failure_marker_no_raw_output(self):
  private=self.top/'fail-private';private.mkdir(mode=0o700)
  fake=self.top/'bin';fake.mkdir();python=fake/'python3';python.write_text('#!/bin/sh\nif [ "$1" = -B ] && [ "$2" = -c ]; then printf "3.14.1\\n"; exit 0; fi\nprintf "private raw sentinel\\n" >&2\nexit 7\n');python.chmod(0o700)
  env=dict(os.environ,temp=str(private),PATH=str(fake)+':'+os.environ['PATH'])
  block=g.regression_prefix()+'run_regression D09 ci/d09 python3 -I -B -m unittest discover -s ci/d09 -v'
  result=sp.run(['bash','-c','set -euo pipefail; umask 077; exec 3>&1; exec >/dev/null 2>&1\n'+block],env=env,cwd=self.repo,capture_output=True,text=True)
  self.assertEqual(result.returncode,7);self.assertEqual(result.stderr,'');self.assertNotIn('private raw sentinel',result.stdout)
  self.assertRegex(result.stdout,r'(?m)^PDF DUAL REGRESSION D09 script=ci/d09 END utc=[0-9TZ:-]+ FAIL exit=7$')
 def test_wrong_parent_path_and_pin_negatives(self):
  with self.assertRaises((ValueError,sp.CalledProcessError)):g.render(self.repo,g.OLD_PARENT)
  g.git(self.repo,'checkout','-q','--detach',self.parent)
  p=self.repo/'ci/pdf-dual-picker-draft/root_ready.py';p.write_bytes(p.read_bytes()+b'\n# drift');self.commit('pin drift',[str(p.relative_to(self.repo))])
  with self.assertRaises(ValueError):g.render(self.repo,g.git(self.repo,'rev-parse','HEAD').decode().strip())
  g.git(self.repo,'checkout','-q','--detach',self.parent)
  text=g.render(self.repo,self.parent);(self.repo/g.NEW).write_text(text);(self.repo/'unexpected').write_text('extra');self.commit(g.MESSAGE,[g.NEW,'unexpected'])
  with self.assertRaises(ValueError):g.verify_activation(self.repo,self.parent,g.git(self.repo,'rev-parse','HEAD').decode().strip())
  g.git(self.repo,'checkout','-q','--detach',self.parent)
if __name__=='__main__':unittest.main()
