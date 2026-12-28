"""Local actual shallow and exact one-child source-only negative tests."""
import os,subprocess as sp,tempfile,unittest
from pathlib import Path
import generate as g
def git(repo,*a):return sp.check_output(['git','-C',str(repo),*a],stderr=sp.DEVNULL).decode().strip()
def commit(repo,*paths,message=g.MESSAGE):
 git(repo,'add',*paths);git(repo,'-c','user.name=Offline E07','-c','user.email=offline@example.invalid','commit','-qm',message);return git(repo,'rev-parse','HEAD')
class Tests(unittest.TestCase):
 def test_scope(self):
  import yaml
  repo=Path.cwd();parent=git(repo,'rev-parse','HEAD');raw,pins,counts=g.render(repo,parent);y=yaml.safe_load(raw);job=y['jobs']['pure-swift'];script=job['steps'][0]['run']
  self.assertEqual(y['on']['push']['paths'],[g.NEW]);self.assertEqual(y['concurrency'],{'group':'duo-f04-independent-host-273','cancel-in-progress':False});self.assertEqual(y['permissions'],{})
  self.assertEqual(job['runs-on'],'ubuntu-24.04');self.assertEqual(job['timeout-minutes'],5);self.assertEqual(len(job['steps']),1);self.assertIn(parent,job['if']);self.assertIn("github.run_attempt == '1'",job['if'])
  self.assertEqual(len(pins),288);self.assertEqual(len(counts),73);self.assertEqual(pins[g.TEMPLATE],g.TEMPLATE_SHA);self.assertGreater(max(counts.values()),512);self.assertLess(max(counts.values())+8,1024)
  g.reserve({'x':1015})
  with self.assertRaises(ValueError):g.reserve({'x':1016})
  self.assertIn('--depth=1024',script);self.assertIn("Swift version 6[.]4[.]3",script);self.assertIn("Target: x86_64-unknown-linux-gnu",script)
  self.assertIn('LanguageProjectionChecks.swift -o language-test',script);self.assertIn('D06_CURRENT_AUTHORIZATION_LANGUAGE_PRESENTATION_OK',script);self.assertNotIn('FoundationModels',script);self.assertNotIn('actions/upload-artifact',raw)
  self.assertIn('unset GH_TOKEN GITHUB_TOKEN ACTIONS_RUNTIME_TOKEN GITHUB_ENV GITHUB_OUTPUT GITHUB_STEP_SUMMARY',script)
  self.assertIn('exec >/dev/null 2>&1',script);sp.run(['bash','-n'],input=script.encode(),check=True)
 def test_actual_shallow(self):
  import yaml
  src=Path.cwd();parent=git(src,'rev-parse','HEAD');raw,_,_=g.render(src,parent);script=yaml.safe_load(raw)['jobs']['pure-swift']['steps'][0]['run']
  with tempfile.TemporaryDirectory() as d:
   top=Path(d).resolve();repo=top/'repo'
   sp.run(['git','clone','--no-checkout',str(src),str(repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
   git(repo,'checkout','--detach',parent)
   (repo/g.NEW).write_text(raw);head=commit(repo,g.NEW);g.verify(repo,parent,head)
   body=script.split('phase=TOOLCHAIN\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',repo.as_uri())
   # Local source can itself be shallow beyond the reviewed oldest ancestor;
   # allow only local transfer of that existing shallow boundary.
   if git(repo,'rev-parse','--is-shallow-repository')=='true':body=body.replace('fetch -q --no-tags','fetch -q --no-tags --update-shallow')
   real=top/'real';real.mkdir(mode=0o700);alias=top/'alias';alias.symlink_to(real,target_is_directory=True)
   for depth,ok in ((1024,True),(512,False),(256,False)):
    with tempfile.TemporaryDirectory(dir=real) as temp:
     env={**os.environ,'RUNNER_TEMP':temp,'GITHUB_SHA':head,'TMPDIR':str(alias)}
     env.pop('RUNNER_DEBUG',None)
     p=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(depth))+'\nprintf "PRE_SWIFT_SENTINEL\\n" >&3\n'],env=env,text=True,capture_output=True,timeout=180)
     self.assertEqual(p.returncode==0,ok,p.stdout+p.stderr)
     self.assertEqual('PRE_SWIFT_SENTINEL' in p.stdout,ok)
     if ok:self.assertIn('D06 AUTHORIZED LANGUAGE LINUX INPUTS OK',p.stdout);self.assertNotIn('SWIFT COMPILE OK',p.stdout)
   git(repo,'reset','--hard',parent);(repo/g.NEW).write_text(raw);p=repo/g.SOURCE/'LanguageProjectionChecks.swift';p.write_bytes(p.read_bytes()+b'\n');new=commit(repo,g.NEW,g.SOURCE+'/LanguageProjectionChecks.swift')
   with self.assertRaises(ValueError):g.verify(repo,parent,new)
   with self.assertRaises(ValueError):g.render(repo,new)
   git(repo,'reset','--hard',parent);(repo/g.NEW).write_text(raw);new=commit(repo,g.NEW,message='wrong trigger')
   with self.assertRaises(ValueError):g.verify(repo,parent,new)
   git(repo,'reset','--hard',parent);p=repo/g.NEW;p.write_text(raw);p.chmod(0o755);new=commit(repo,g.NEW)
   with self.assertRaises(ValueError):g.verify(repo,parent,new)
if __name__=='__main__':unittest.main()
