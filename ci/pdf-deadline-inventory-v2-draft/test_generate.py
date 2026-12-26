import hashlib,os,re,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));import generate as g
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"pdf-deadline-fresh-workflow-draft"));import build_wiring as old
def input_pins(text):return dict((row.strip().split("  ",1)[1],row.strip().split("  ",1)[0]) for row in text.split("          cat > ../inputs <<'END'\n",1)[1].split("\n          END",1)[0].splitlines())
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
AGE=Path(os.environ.get('PDF_TEST_AGE',str(REPO.parent/'tools-local/age/age'))).resolve()
class Test(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.tmp.cleanup);cls.top=Path(cls.tmp.name).resolve();cls.repo=cls.top/'repo'
  sp.run(['git','clone','-q','--shared',str(REPO),str(cls.repo)],check=True)
  g.git(cls.repo,'checkout','-q','--detach',g.git(REPO,'rev-parse','HEAD').decode().strip())
  dest=cls.repo/g.FOLDER;dest.mkdir(parents=True,exist_ok=True)
  for n in g.FILES:shutil.copyfile(HERE/n,dest/n)
  if g.git(cls.repo,'status','--porcelain','--untracked-files=all','--',g.FOLDER):cls.commit('Dormant PDF independent inventory V2 generator',[g.FOLDER])
  cls.parent=g.git(cls.repo,'rev-parse','HEAD').decode().strip()
 @classmethod
 def commit(cls,msg,paths):
  g.git(cls.repo,'add','--',*paths);g.git(cls.repo,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-q','-m',msg)
 def test_actual_shallow_full_regression_and_native_identical(self):
  text=g.render(self.repo,self.parent);oldtext=g.earlier(self.repo,self.parent)[0]
  self.assertEqual(text.split('          phase=NATIVE\n',1)[1],oldtext.split('          phase=NATIVE\n',1)[1].replace('ci/pdf-deadline-coordinator-draft/coordinator.py run-disposable',g.FOLDER+'/coordinator_v2.py run-disposable').replace('ci/pdf-deadline-coordinator-draft/evidence.py 3>&-',g.FOLDER+'/evidence_v2.py 3>&-').replace('d09-pdf-dual-deadline-fresh-','d09-pdf-dual-deadline-inventory-v2-'))
  self.assertTrue(set(input_pins(oldtext).items())<=set(input_pins(text).items()));self.assertEqual(len(input_pins(text)),110)
  run=text.split('        run: |\n',1)[1].split('      - name: Admit bounded ciphertext transfer',1)[0]
  script='\n'.join(line[10:] for line in run.splitlines());sp.run(['bash','-n'],input=script,text=True,check=True)
  p=self.repo/g.NEW;p.write_text(text);self.commit(g.MESSAGE,[g.NEW]);head=g.git(self.repo,'rev-parse','HEAD').decode().strip();g.verify(self.repo,self.parent,head)
  with self.assertRaises(ValueError):g.render(self.repo,head)
  g.git(self.repo,'branch','offline-pdf-inventory-v2',head)
  shallow=self.top/'shallow';sp.run(['git','clone','-q','--depth=512','--no-tags','--branch','offline-pdf-inventory-v2','file://'+str(self.repo),str(shallow)],check=True)
  self.assertEqual(g.git(shallow,'rev-parse','--is-shallow-repository').strip(),b'true')
  for ref,count in re.findall(r'git rev-list --count ([0-9a-f]{40})\.\.HEAD\)" = "([0-9]+)"',text):
   g.git(shallow,'merge-base','--is-ancestor',ref,'HEAD')
   self.assertEqual(g.git(shallow,'rev-list','--count',ref+'..HEAD').decode().strip(),count)
  for p,d in input_pins(text).items():self.assertEqual(hashlib.sha256((shallow/p).read_bytes()).hexdigest(),d,p)
  private=self.top/'private';private.mkdir(mode=0o700);real=self.top/'real';real.mkdir();alias=self.top/'alias';alias.symlink_to(real,target_is_directory=True)
  runner=self.top/'runner';runner.mkdir(mode=0o700);env=dict(os.environ,temp=str(private),TMPDIR=str(alias),RUNNER_TEMP=str(runner),GITHUB_SHA=head,GITHUB_RUN_ID='123');env.pop('RUNNER_DEBUG',None)
  block=script.split('phase=TOOLCHAIN\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  result=sp.run(['bash','-c',block],cwd=shallow,env=env,capture_output=True,text=True,timeout=480)
  self.assertEqual(result.returncode,0,result.stdout)
  self.assertEqual(result.stderr,'')
  for label in old.LABELS+('INVENTORY-V2','INVENTORY-HELPER'):self.assertRegex(result.stdout,r'(?m)^PDF DUAL REGRESSION '+label+r' script=.++ END utc=[0-9TZ:-]+ PASS exit=0$'.replace('.++','.+'))
  self.assertIn('PDF_DUAL_DEADLINE_REGRESSIONS OK',result.stdout);self.assertIn('CANDIDATE OK',result.stdout)
  self.assertEqual(g.git(shallow,'status','--short','--untracked-files=all'),b'')
  if AGE.is_file():
   self.assertEqual(sp.check_output([str(AGE),'--version'],text=True).strip(),'v1.3.1')
   dest=shallow.parent/'tools-local/age/age';dest.parent.mkdir(parents=True);shutil.copyfile(AGE,dest);dest.chmod(0o700)
   line=next(x for x in script.splitlines() if x.startswith('run_regression AGE-SMOKE'))
   (private/'regression-tmp').mkdir(mode=0o700)
   prefix=old.regression_prefix().split('regression_utc() {',1)[1]
   ageblock='regression_tmp="'+str(private/'regression-tmp')+'"\nregression_utc() {'+prefix+'\n'+line
   result=sp.run(['bash','-c','set -euo pipefail; umask 077; exec 3>&1; exec >/dev/null 2>&1\n'+ageblock],cwd=shallow,env=env,capture_output=True,text=True)
   self.assertEqual(result.returncode,0,result.stdout);self.assertIn('AGE-SMOKE',result.stdout);self.assertIn('PASS exit=0',result.stdout)
  else:self.skipTest('authorized local v1.3.1 age unavailable; actual synthetic age commands not run')
 def test_fixed_failure_marker_no_raw_output(self):
  private=self.top/'fail-private';private.mkdir(mode=0o700)
  fake=self.top/'bin';fake.mkdir();python=fake/'python3';python.write_text('#!/bin/sh\nif [ "$1" = -B ] && [ "$2" = -c ]; then printf "3.14.1\\n"; exit 0; fi\nprintf "private raw sentinel\\n" >&2\nexit 7\n');python.chmod(0o700)
  env=dict(os.environ,temp=str(private),PATH=str(fake)+':'+os.environ['PATH'])
  block=old.regression_prefix()+'run_regression D09 ci/d09 python3 -I -B -m unittest discover -s ci/d09 -v'
  result=sp.run(['bash','-c','set -euo pipefail; umask 077; exec 3>&1; exec >/dev/null 2>&1\n'+block],env=env,cwd=self.repo,capture_output=True,text=True)
  self.assertEqual(result.returncode,7);self.assertEqual(result.stderr,'');self.assertNotIn('private raw sentinel',result.stdout)
  self.assertRegex(result.stdout,r'(?m)^PDF DUAL REGRESSION D09 script=ci/d09 END utc=[0-9TZ:-]+ FAIL exit=7$')
 def test_wrong_parent_path_and_pin_negatives(self):
  with self.assertRaises((ValueError,sp.CalledProcessError)):g.render(self.repo,g.FRESH_FREEZE)
  g.git(self.repo,'checkout','-q','--detach',self.parent)
  p=self.repo/'ci/pdf-dual-picker-draft/root_ready.py';p.write_bytes(p.read_bytes()+b'\n# drift');self.commit('pin drift',[str(p.relative_to(self.repo))])
  with self.assertRaises(ValueError):g.render(self.repo,g.git(self.repo,'rev-parse','HEAD').decode().strip())
  g.git(self.repo,'checkout','-q','--detach',self.parent)
  text=g.render(self.repo,self.parent);(self.repo/g.NEW).write_text(text);(self.repo/'unexpected').write_text('extra');self.commit(g.MESSAGE,[g.NEW,'unexpected'])
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,g.git(self.repo,'rev-parse','HEAD').decode().strip())
  g.git(self.repo,'checkout','-q','--detach',self.parent)
  old_path=self.repo/g.OLD;old_path.write_text('old prior route sentinel');self.commit('prior route exists',[g.OLD])
  with self.assertRaises(ValueError):g.render(self.repo,g.git(self.repo,'rev-parse','HEAD').decode().strip())
  g.git(self.repo,'checkout','-q','--detach',self.parent)
 def test_bounded_future_growth(self):
  parent=self.parent;tree=g.git(self.repo,'show','-s','--format=%T',parent).decode().strip()
  for _ in range(45):parent=g.git(self.repo,'commit-tree',tree,'-p',parent,'-m','offline bounded growth').decode().strip()
  text=g.render(self.repo,parent);self.assertIn('--depth=512',text)
  count=int(g.git(self.repo,'rev-list','--count','de2f9c57f752ec1bc0b961b2becc6a8107b866e5..'+parent));self.assertGreater(count,255)
  g.git(self.repo,'-c','advice.detachedHead=false','checkout','-q','--detach',parent)
  (self.repo/g.NEW).write_text(text);self.commit(g.MESSAGE,[g.NEW]);head=g.git(self.repo,'rev-parse','HEAD').decode().strip();g.verify(self.repo,parent,head)
  g.git(self.repo,'branch','offline-pdf-growth',head)
  for depth in (512,256):
   shallow=self.top/('growth-'+str(depth));sp.run(['git','clone','-q','--depth='+str(depth),'--no-tags','--branch','offline-pdf-growth','file://'+str(self.repo),str(shallow)],check=True)
   if depth==512:
    for ref,n in re.findall(r'git rev-list --count ([0-9a-f]{40})\.\.HEAD\)" = "([0-9]+)"',text):self.assertEqual(g.git(shallow,'rev-list','--count',ref+'..HEAD').decode().strip(),n)
   else:
    with self.assertRaises(sp.CalledProcessError):g.git(shallow,'cat-file','-e','de2f9c57f752ec1bc0b961b2becc6a8107b866e5^{commit}')
  g.git(self.repo,'checkout','-q','--detach',self.parent)
if __name__=='__main__':unittest.main()
