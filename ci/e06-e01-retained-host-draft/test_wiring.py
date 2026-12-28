"""Actual local shallow input scope only; no Apple commands."""
import os,subprocess as sp,tempfile,unittest
from pathlib import Path
import generate as g,run as r
def git(repo,*a):return sp.check_output(['git','-C',str(repo),*a],stderr=sp.DEVNULL).decode().strip()
def commit(repo,*paths,message=g.MESSAGE):
 git(repo,'add',*paths);git(repo,'-c','user.name=Offline E06','-c','user.email=offline@example.invalid','commit','-qm',message);return git(repo,'rev-parse','HEAD')
class Tests(unittest.TestCase):
 def test_scope(self):
  import yaml
  repo=Path.cwd();parent=git(repo,'rev-parse','HEAD');raw,pins,counts=g.render(repo,parent);w=yaml.safe_load(raw);job=w['jobs']['verify'];script=job['steps'][0]['run']
  self.assertEqual(w['on']['push']['paths'],[g.NEW]);self.assertEqual(w['concurrency'],{'group':'duo-f04-independent-host-273','cancel-in-progress':False});self.assertEqual(w['permissions'],{})
  self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],35);self.assertEqual(len(job['steps']),1)
  self.assertIn(parent,job['if']);self.assertEqual(len(pins),194);self.assertEqual(len(counts),36);self.assertIn('env -i HOME="$HOME"',script);self.assertLess(max(counts.values())+8,1024);self.assertGreater(max(counts.values()),512)
  self.assertEqual(r.budget(0),1990);self.assertIn('start="$(python3 -B -c',script);self.assertLess(script.index('time.monotonic()'),script.index('git init'));self.assertIn('0 git init -q',script);self.assertIn('3 bash',script);self.assertIn(str(len(r.PLAN)-1)+' bash -c',script);self.assertLess(script.index('phase=FINAL_STATUS'),script.index('E06_E01_RETAINED_APPLE_HOST_ONLY_OK'));self.assertIn('set -euo pipefail; status="$(git status --short --untracked-files=all)"; test -z "$status"',script)
  self.assertNotEqual(sp.run(['bash','-c','set -euo pipefail; status="$(false)"; test -z "$status"']).returncode,0)
  self.assertIn(str(dict((i,r.budget(i)) for i in (*range(4),len(r.PLAN)-1))),script)
  self.assertIn('p.wait(timeout=5)',script);self.assertNotIn('killpg',script);self.assertNotIn('rm -rf',script)
  self.assertNotIn('simctl',script);self.assertNotIn('codesign',script);self.assertNotIn('actions/upload-artifact',raw)
  sp.run(['bash','-n'],input=script.encode(),check=True)
 def test_real_shallow(self):
  import yaml
  src=Path.cwd();parent=git(src,'rev-parse','HEAD');raw,_,_=g.render(src,parent);script=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run']
  top=Path(tempfile.mkdtemp(prefix='e06-retained-wiring-')).resolve();repo=top/'repo'
  sp.run(['git','clone','--no-checkout',str(src),str(repo)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL);git(repo,'checkout','--detach',parent)
  (repo/g.NEW).write_text(raw);head=commit(repo,g.NEW);g.verify(repo,parent,head)
  body=script.split('phase=APPLE_HOST\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',repo.as_uri())
  if git(repo,'rev-parse','--is-shallow-repository')=='true':body=body.replace('fetch -q --no-tags','fetch -q --no-tags --update-shallow')
  real=top/'real';real.mkdir(mode=0o700)
  for depth,ok in ((1024,True),(512,False),(256,False)):
   temp=Path(tempfile.mkdtemp(dir=real));env={**os.environ,'RUNNER_TEMP':str(temp),'GITHUB_SHA':head};env.pop('RUNNER_DEBUG',None)
   p=sp.run(['bash','-c',body.replace('--depth=1024','--depth='+str(depth))+'\nprintf "PRE_APPLE_SENTINEL\\n" >&3\n'],env=env,text=True,capture_output=True,timeout=180)
   self.assertEqual(p.returncode==0,ok,p.stdout+p.stderr);self.assertEqual('PRE_APPLE_SENTINEL' in p.stdout,ok)
   if ok:self.assertIn('E06 RETAINED INPUTS OK',p.stdout)
  git(repo,'reset','--hard',parent);(repo/g.NEW).write_text(raw);q=repo/g.DIR/'run.py';q.write_bytes(q.read_bytes()+b'\n');new=commit(repo,g.NEW,g.DIR+'/run.py')
  with self.assertRaises(ValueError):g.verify(repo,parent,new)
  git(repo,'reset','--hard',parent);(repo/g.NEW).write_text(raw);new=commit(repo,g.NEW,message='wrong trigger')
  with self.assertRaises(ValueError):g.verify(repo,parent,new)
  git(repo,'reset','--hard',parent);q=repo/g.NEW;q.write_text(raw);q.chmod(0o755);new=commit(repo,g.NEW)
  with self.assertRaises(ValueError):g.verify(repo,parent,new)
if __name__=='__main__':unittest.main()
