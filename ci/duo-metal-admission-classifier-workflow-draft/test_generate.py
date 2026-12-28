import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
ROOT=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
def git(repo,*a):return sp.check_output(['git','-C',str(repo),*a],timeout=120).decode().strip()
def commit(repo,msg):
 git(repo,'-c','user.name=Offline','-c','user.email=local@example.invalid','commit','-qm',msg);return git(repo,'rev-parse','HEAD')
class Tests(unittest.TestCase):
 def test_real_shallow_no_native(self):
  import shutil
  with tempfile.TemporaryDirectory() as d:
   base=Path(d);src=base/'src';sp.run(['git','clone','-q','--shared','--no-checkout',str(ROOT),str(src)],check=True);git(src,'checkout','-q','--detach',REF)
   pkg=src/g.DIR
   if not pkg.exists():pkg.mkdir();[shutil.copyfile(HERE/n,pkg/n) for n in g.FILES];git(src,'add',g.DIR);parent=commit(src,'Local exact outer fixture')
   else:
    for n in g.FILES:self.assertEqual((pkg/n).read_bytes(),(HERE/n).read_bytes())
    parent=REF
   raw,pins,counts=g.render(src,parent);self.assertEqual((len(pins),len(counts)),(7,4))
   y=yaml.safe_load(raw);jobs=y['jobs'];self.assertEqual(set(jobs),{'metal'});job=jobs['metal'];self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],8);self.assertEqual(len(job['steps']),1);self.assertEqual(y['permissions'],{});self.assertEqual(y['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False})
   body=job['steps'][0]['run'];self.assertIn('unset GH_TOKEN GITHUB_TOKEN ACTIONS_RUNTIME_TOKEN GITHUB_ENV GITHUB_OUTPUT GITHUB_STEP_SUMMARY',body);sp.run(['bash','-n'],input=body.encode(),check=True)
   self.assertIn("github.run_attempt == '1'",job['if']);self.assertEqual(y.get('on',y.get(True))['push']['paths'],[g.NEW])
   p=src/g.NEW;p.write_text(raw);git(src,'add',g.NEW);head=commit(src,g.MESSAGE);g.verify(src,parent,head)
   with self.assertRaises(ValueError):g.verify(src,parent,parent)
   with self.assertRaises(ValueError):g.render(src,head)
   guard=body.split('stage=probe',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',src.as_uri())
   for depth in (1024,512,256):
    runner=base/f'runner{depth}';runner.mkdir();fake=base/f'fake{depth}';fake.mkdir();sent=base/f'sent{depth}'
    for n in ('xcrun','xcodebuild','age','curl','codesign'):
     q=fake/n;q.write_text('#!/bin/sh\ntouch '+str(sent)+'\nexit 97\n');q.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    x=sp.run(['bash','-c',guard.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=180);self.assertEqual(x.returncode==0,depth==1024,x.stdout+x.stderr);self.assertFalse(sent.exists())
   sp.run([sys.executable,'-B',str(src/g.SOURCE/'test_classifier.py'),str(src),'-q'],cwd=src,check=True)
if __name__=='__main__':unittest.main()
