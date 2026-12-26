import hashlib,os,re,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import generate as g
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.tmp.cleanup);cls.top=Path(cls.tmp.name).resolve();cls.repo=cls.top/'repo'
  sp.run(['git','clone','-q','--shared',str(REPO),str(cls.repo)],check=True)
  g.git(cls.repo,'checkout','-q','--detach',os.environ.get('D10_PARENT',g.git(REPO,'rev-parse','HEAD').decode().strip()))
  dest=cls.repo/g.FOLDER;dest.mkdir(parents=True,exist_ok=True)
  for n in ('generate.py','test_wiring.py','README.md'):shutil.copyfile(HERE/n,dest/n)
  if g.git(cls.repo,'status','--porcelain','--untracked-files=all','--',g.FOLDER):cls.commit('Dormant canonical regression TMPDIR generator',[g.FOLDER])
  cls.parent=g.git(cls.repo,'rev-parse','HEAD').decode().strip()
 @classmethod
 def commit(cls,msg,paths):
  g.git(cls.repo,'add','--',*paths)
  g.git(cls.repo,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-q','-m',msg)
 def test_actual_shallow_all_regressions_alias_and_override(self):
  text=g.render(self.repo,self.parent);old=g.git(self.repo,'show',g.BASE+':'+g.OLD_PATH).decode()
  # Native lifecycle/toolchain/receiver unchanged except names needed for
  # disjoint transfer. Preserve exact remaining shell/YAML bytes.
  old_tail=old.split('          phase=TOOLCHAIN\n',1)[1]
  new_tail=text.split('          phase=TOOLCHAIN\n',1)[1]
  self.assertEqual(new_tail,old_tail.replace('d10v3-transfer-','d10v3tmp-transfer-').replace('d10v3-failed-','d10v3tmp-failed-').replace('d10-archive-live-structural-v3-','d10-archive-live-structural-v3-canonical-tmp-'))
  self.assertEqual(g.here_rows(old,'TREE_PINS'),g.here_rows(text,'TREE_PINS'))
  self.assertTrue(set(g.here_rows(old,'INPUTS'))<=set(g.here_rows(text,'INPUTS')))
  run=text.split('        run: |\n',1)[1].split('      - name: Transfer ciphertext only',1)[0]
  script='\n'.join(line[10:] for line in run.splitlines())
  sp.run(['bash','-n'],text=True,input=script,check=True)
  dest=self.repo/g.PATH;dest.write_text(text);self.commit(g.MESSAGE,[g.PATH]);head=g.git(self.repo,'rev-parse','HEAD').decode().strip();g.verify_activation(self.repo,self.parent,head)
  with self.assertRaises(ValueError):g.render(self.repo,head)
  g.git(self.repo,'branch','offline-canonical-tmp',head)
  shallow=self.top/'shallow';sp.run(['git','clone','-q','--depth=256','--no-tags','--branch','offline-canonical-tmp','file://'+str(self.repo),str(shallow)],check=True)
  self.assertEqual(g.git(shallow,'rev-parse','HEAD').decode().strip(),head)
  self.assertEqual(g.git(shallow,'rev-parse','--is-shallow-repository').strip(),b'true')
  for line in script.splitlines():
   if line.startswith('git merge-base --is-ancestor '):g.git(shallow,*line.split()[1:])
  for row in g.here_rows(text,'INPUTS'):
   digest,path=row.split('  ');self.assertEqual(hashlib.sha256((shallow/path).read_bytes()).hexdigest(),digest)
  self.assertEqual(g.git(shallow,'status','--short','--untracked-files=all'),b'')
  real=self.top/'real-default';real.mkdir(mode=0o700);alias=self.top/'alias-default';alias.symlink_to(real,target_is_directory=True)
  private=self.top/'private-run';private.mkdir(mode=0o700)
  env=dict(os.environ,TMPDIR=str(alias),temp=str(private))
  # Exact old regression sequence reproduces the first actual source error
  # under a symlink path; this is not a claim about actual Mac logs.
  old_block=old.split('          phase=REGRESSIONS\n',1)[1].split('          phase=TOOLCHAIN\n',1)[0]
  old_script='\n'.join(line[10:] for line in old_block.splitlines())
  bad=sp.run(['bash','-c','set -euo pipefail; umask 077; exec 3>&1\n'+old_script],cwd=shallow,env=env,capture_output=True,text=True)
  self.assertNotEqual(bad.returncode,0);self.assertIn('test_exact_preparation',bad.stderr);self.assertIn('prepared source drift',bad.stderr)
  self.assertEqual(g.git(shallow,'status','--short','--untracked-files=all'),b'')
  # Run all actual eight suites and clean check through generated block,
  # same aliased default TMPDIR, with only fixed public markers.
  block=script.split('phase=REGRESSIONS\n',1)[1].split('phase=TOOLCHAIN\n',1)[0]
  fixed=sp.run(['bash','-c','set -euo pipefail; umask 077; exec 3>&1; exec >/dev/null 2>&1\nphase=REGRESSIONS\n'+block],cwd=shallow,env=env,capture_output=True,text=True)
  self.assertEqual(fixed.returncode,0,fixed.stdout)
  lines=fixed.stdout.splitlines();self.assertEqual(len(lines),20)
  self.assertRegex(lines[0],r'^D10 V3 REGRESSION ENV python=[0-9]+\.[0-9]+\.[0-9]+ platform=(Darwin|Linux) arch=(arm64|aarch64|x86_64)$')
  scripts=('archive-live-native-draft/test_candidate.py','archive-live-host-draft/test_host.py','archive-live-host-draft/test_original.py','archive-live-lifecycle-draft/test_lifecycle.py','archive-live-receipt-draft/test_state.py','archive-live-structural-draft/test_structural.py','archive-live-structural-v3-draft/test_structural.py','archive-live-structural-v3-draft/test_review.py','git-status')
  utc=r'([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z)'
  for i,(label,scriptname) in enumerate(zip(g.LABELS,scripts)):
   prefix='D10 V3 REGRESSION '+label+' script='+scriptname
   begin=re.fullmatch(re.escape(prefix)+' BEGIN utc='+utc,lines[1+2*i])
   end=re.fullmatch(re.escape(prefix)+' END utc='+utc+' PASS exit=0',lines[2+2*i])
   self.assertIsNotNone(begin);self.assertIsNotNone(end);self.assertLessEqual(begin.group(1),end.group(1))
  self.assertEqual(lines[-1],'D10 V3 SOURCE REGRESSIONS OK')
  self.assertEqual(fixed.stderr,'');self.assertEqual(g.git(shallow,'status','--short','--untracked-files=all'),b'')
 def test_public_failure_marker_no_raw(self):
  private=self.top/'fail-private';private.mkdir(mode=0o700)
  fake=self.top/'bin';fake.mkdir();python=fake/'python3';python.write_text('#!/bin/sh\nif [ "$1" = -B ] && [ "$2" = -c ]; then printf "3.14.1\\n"; exit 0; fi\nprintf "private raw sentinel\\n" >&2\nprintf "private raw sentinel\\n"\nexit 7\n');python.chmod(0o700)
  env=dict(os.environ,temp=str(private),PATH=str(fake)+':'+os.environ['PATH'])
  block='set -euo pipefail; umask 077; exec 3>&1; exec >/dev/null 2>&1\n'+g.regression_script()
  result=sp.run(['bash','-c',block],env=env,cwd=self.repo,capture_output=True,text=True)
  self.assertEqual(result.returncode,7);lines=result.stdout.splitlines();self.assertEqual(len(lines),3)
  self.assertRegex(lines[0],r'^D10 V3 REGRESSION ENV python=3\.14\.1 platform=(Darwin|Linux) arch=(arm64|aarch64|x86_64)$')
  self.assertRegex(lines[1],r'^D10 V3 REGRESSION CANDIDATE script=archive-live-native-draft/test_candidate\.py BEGIN utc=[0-9TZ:-]+$')
  self.assertRegex(lines[2],r'^D10 V3 REGRESSION CANDIDATE script=archive-live-native-draft/test_candidate\.py END utc=[0-9TZ:-]+ FAIL exit=7$')
  self.assertEqual(result.stderr,'');self.assertNotIn('private raw sentinel',result.stdout)
  malformed=self.top/'malformed-private';malformed.mkdir(mode=0o700)
  python.write_text('#!/bin/sh\nprintf "private raw sentinel\\n"; exit 0\n')
  result=sp.run(['bash','-c',block],env=dict(env,temp=str(malformed)),cwd=self.repo,capture_output=True,text=True)
  self.assertNotEqual(result.returncode,0);self.assertEqual(result.stdout,'');self.assertEqual(result.stderr,'')
 def test_wrong_parent_path_pins(self):
  with self.assertRaises((ValueError,sp.CalledProcessError)):g.render(self.repo,g.OLD_PARENT)
  g.git(self.repo,'checkout','-q','--detach',self.parent)
  p=self.repo/'ci/archive-live-structural-v3-draft/structural.py';p.write_bytes(p.read_bytes()+b'\n# drift')
  self.commit('tampered pinned sender',[str(p.relative_to(self.repo))]);bad=g.git(self.repo,'rev-parse','HEAD').decode().strip()
  with self.assertRaises(ValueError):g.render(self.repo,bad)
  g.git(self.repo,'checkout','-q','--detach',self.parent)
  p=self.repo/g.OLD_PATH;p.write_bytes(p.read_bytes()+b'\n# drift')
  self.commit('tampered old activation',[g.OLD_PATH]);bad=g.git(self.repo,'rev-parse','HEAD').decode().strip()
  with self.assertRaises(ValueError):g.render(self.repo,bad)
  g.git(self.repo,'checkout','-q','--detach',self.parent)
  text=g.render(self.repo,self.parent);p=self.repo/g.PATH;p.write_text(text)
  extra=self.repo/'extra-test';extra.write_text('bad');self.commit(g.MESSAGE,[g.PATH,'extra-test']);bad=g.git(self.repo,'rev-parse','HEAD').decode().strip()
  with self.assertRaises(ValueError):g.verify_activation(self.repo,self.parent,bad)
  g.git(self.repo,'checkout','-q','--detach',self.parent)
if __name__=='__main__':unittest.main()
