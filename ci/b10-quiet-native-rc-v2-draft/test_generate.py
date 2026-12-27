import hashlib,os,re,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import generate as g
REPO=Path(sys.argv.pop(1)).resolve()
def git(repo,*args):return g.git(repo,*args).decode().strip()
class Tests(unittest.TestCase):
 def test_exact_child_and_shallow(self):
  parent=git(REPO,'rev-parse','HEAD');old,oldpins,counts=g.prior(REPO,parent)
  text,pins,ancestry=g.source(REPO,parent);new=g.transform(text,pins,ancestry)
  self.assertEqual(text,old);self.assertEqual(len(pins),177);self.assertEqual(len(counts),25);self.assertTrue(set(oldpins.items())<=set(pins.items()))
  self.assertIn('adapter.py invoke --repo',new);self.assertIn('test_adapter.py "$PWD" -q',new)
  self.assertEqual(new.split('          phase=SEAL\n',1)[1],old.split('          phase=SEAL\n',1)[1].replace('d09-b10-phone-cover-quiet-diagnostic-','d09-b10-phone-cover-quiet-rc-v2-diagnostic-'))
  run=new.split('        run: |\n',1)[1].split('\n      - name:',1)[0];script='\n'.join(row[10:] for row in run.splitlines())
  sp.run(['bash','-n'],input=script,text=True,check=True)
  with tempfile.TemporaryDirectory() as tmp:
   top=Path(tmp);clone=top/'repo';sp.run(['git','clone','-q','--shared',str(REPO),str(clone)],check=True);git(clone,'checkout','-q','--detach',parent)
   (clone/g.NEW).write_text(new);git(clone,'add',g.NEW);git(clone,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-q','-m',g.MESSAGE);head=git(clone,'rev-parse','HEAD')
   g.verify(clone,parent,head)
   with self.assertRaises(ValueError):g.render(clone,head)
   git(clone,'branch','offline-b10-v2',head)
   body=script.split('phase=ENCRYPTOR\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',clone.as_uri())
   for depth in (512,256):
    root=top/str(depth);root.mkdir();runner=root/'runner';runner.mkdir();fake=root/'fake';fake.mkdir();sentinel=root/'sentinel'
    for n in ('xcrun','xcodebuild','swiftc','simctl','age','curl','xcodegen'):
     path=fake/n;path.write_text("#!/bin/sh\ntouch '"+str(sentinel)+"'\nexit 97\n");path.chmod(0o700)
    env=dict(os.environ,RUNNER_TEMP=str(runner),GITHUB_SHA=head,GITHUB_RUN_ID='123',PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None)
    result=sp.run(['bash','-c',body.replace('--depth=512','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=420)
    self.assertEqual(result.returncode==0,depth==512,result.stdout);self.assertEqual('B10 COVER SOURCE REGRESSIONS OK' in result.stdout,depth==512);self.assertFalse(sentinel.exists())
   git(clone,'checkout','-q','--detach',parent);p=clone/g.FOLDER/'adapter.py';p.write_bytes(p.read_bytes()+b'\n# drift');git(clone,'add',str(p.relative_to(clone)));git(clone,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-q','-m','offline drift')
   with self.assertRaises(ValueError):g.render(clone,git(clone,'rev-parse','HEAD'))
if __name__=='__main__':unittest.main()
