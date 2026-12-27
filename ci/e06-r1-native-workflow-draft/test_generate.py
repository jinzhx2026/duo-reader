import os,re,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import generate as g,run as runner
ROOT=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
def cmd(repo,*a):return sp.check_output(['git','-C',str(repo),*a],timeout=120)
def commit(repo,message):cmd(repo,'-c','user.name=R1 local fixture','-c','user.email=local@example.invalid','commit','-q','-m',message);return cmd(repo,'rev-parse','HEAD').decode().strip()
def scripts(yaml):
 lines=yaml.splitlines();out=[]
 for i,line in enumerate(lines):
  if line=='        run: |':
   b=[]
   for row in lines[i+1:]:
    if not row.startswith('          '):break
    b.append(row[10:])
   out.append('\n'.join(b)+'\n')
 return out
class Tests(unittest.TestCase):
 def test_exact_shallow_and_source_only(self):
  with tempfile.TemporaryDirectory(prefix='e06-r1-local-outer-') as d:
   base=Path(d).resolve();src=base/'src';sp.run(['git','clone','-q','--shared','--no-checkout',str(ROOT),str(src)],check=True,timeout=120);cmd(src,'checkout','-q','--detach',REF)
   pkg=src/g.DIR
   if pkg.exists():
    for n in g.FILES:self.assertEqual((pkg/n).read_bytes(),(HERE/n).read_bytes())
    parent=REF
   else:
    pkg.mkdir();[shutil.copyfile(HERE/n,pkg/n) for n in g.FILES];cmd(src,'add','--',g.DIR);parent=commit(src,'Local source fixture only')
   y,pins,counts=g.render(src,parent);self.assertGreater(len(pins),190);self.assertGreater(max(counts.values()),512);self.assertLess(max(counts.values())+8,1024)
   self.assertEqual(y.count('ci/e06-r1-native-workflow-draft/run.py --repo'),1);self.assertEqual(y.count('actions/upload-artifact@'),1);self.assertIn('group: duo-f04-independent-host-273',y);self.assertIn('github.event.repository.private == false',y);self.assertIn('cancel-in-progress: false',y);self.assertIn('export TMPDIR="$temp"',y);self.assertNotIn('workflow_dispatch',y);self.assertNotIn('ci/e06-r1-compile-only-draft/invoke.py --repo',y)
   s=scripts(y);self.assertEqual(len(s),3)
   for text in s:sp.run(['bash','-n'],input=text.encode(),check=True,timeout=30)
   target=src/g.NEW;target.write_text(y);target.chmod(0o644);cmd(src,'add','--',g.NEW);head=commit(src,g.MESSAGE);g.verify(src,parent,head)
   with self.assertRaises(ValueError):g.verify(src,parent,parent)
   # Actual shorter shallow fetch must fail to contain the deepest exact
   # prior R1 ancestor; not just an assumed count threshold.
   deep=max(counts,key=counts.get);short=base/'shallow-too-short'
   sp.run(['git','clone','-q','--no-local','--no-tags','--depth=512',src.as_uri(),str(short)],check=True,timeout=180)
   self.assertNotEqual(sp.run(['git','-C',str(short),'cat-file','-e',deep+'^{commit}'],stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=30).returncode,0)
   print('R1 OUTER SOURCE PINS',len(pins),'ANCESTRY',len(counts),'DEEPEST',deep,counts[deep],flush=True)
   shallow=base/'shallow';sp.run(['git','clone','-q','--no-local','--no-tags','--depth=1024',src.as_uri(),str(shallow)],check=True,timeout=180);self.assertEqual(cmd(shallow,'rev-parse','HEAD').decode().strip(),head);self.assertEqual(cmd(shallow,'rev-parse','--is-shallow-repository').strip(),b'true')
   env=dict(os.environ,GITHUB_SHA=head,GITHUB_RUN_ID='52000000001',RECIPIENT=g.RECIPIENT,TMPDIR=str(base));env.pop('PYTHONPATH',None)
   guard=s[0].split('# BEGIN LOCAL VERIFIED INPUTS\n',1)[1].split('# END LOCAL VERIFIED INPUTS',1)[0]
   sp.run(['bash','-euo','pipefail','-c',guard],cwd=shallow,env=env,stdout=sp.DEVNULL,check=True,timeout=120)
   for script in ('ci/e06-r1-native-layout-draft/test_source.py','ci/e06-r1-native-sender-draft/test_sender.py','ci/e06-r1-native-receipt-draft/test_receipt.py'):
    sp.run([sys.executable,'-B',script,str(shallow),head,'-q'],cwd=shallow,env=env,check=True,timeout=240)
   self.assertFalse(cmd(shallow,'status','--porcelain','--untracked-files=all').strip())
   (shallow/'unexpected-file').write_text('not allowed')
   self.assertNotEqual(sp.run(['bash','-euo','pipefail','-c',guard],cwd=shallow,env=env,stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=120).returncode,0)
 def test_native_wrapper_failclosed(self):
  class R:
   def __init__(self,status):self.status=status
   @staticmethod
   def need(v,m):
    if not v:raise ValueError(m)
   @staticmethod
   def failure(out,phase,exc):(out/'failure.json').write_text(phase)
   def seal(self,repo,out,cipher,*a,**kw):cipher.write_bytes(b'synthetic');return self.status
  class L:
   def __init__(self,failed):self.failed=failed
   def run(self,repo,commit,build,out):
    out.mkdir()
    if self.failed:raise ValueError('synthetic native failure')
   def evaluate(self,*a):pass
  for bad,status,want in ((False,'native-pass',0),(True,'fail',1),(True,'native-pass',2),(False,'unknown',2)):
   with self.subTest(bad=bad,status=status),tempfile.TemporaryDirectory() as d:
    p=Path(d);cipher=p/'c.age';scratch=p/'scratch';scratch.mkdir();self.assertEqual(runner.execute(R(status),L(bad),p,scratch,cipher,p/'age','1','a'*40),want);self.assertEqual(cipher.exists(),want!=2)
if __name__=='__main__':os.umask(0o077);unittest.main()
