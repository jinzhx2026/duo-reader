"""One-path shallow checkout/real offline source checks only; no native or activation."""
import os,re,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import generate as g
ROOT=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
def cmd(repo,*a):return sp.check_output(['git','-C',str(repo),*a],timeout=120)
def commit(repo,message):
 cmd(repo,'-c','user.name=A03 local fixture','-c','user.email=local@example.invalid','commit','-q','-m',message)
 return cmd(repo,'rev-parse','HEAD').decode().strip()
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
 def test_exact_shallow_activation_and_source_only(self):
  with tempfile.TemporaryDirectory(prefix='a03-normal-boot-trace-local-outer-') as d:
   base=Path(d).resolve();src=base/'src'
   sp.run(['git','clone','-q','--shared','--no-checkout',str(ROOT),str(src)],check=True,timeout=120);cmd(src,'checkout','-q','--detach',REF)
   pkg=src/g.DIR
   if pkg.exists():
    self.assertTrue(pkg.is_dir() and not pkg.is_symlink())
    self.assertEqual({x.name for x in pkg.iterdir()},set(g.FILES))
    for n in g.FILES:
     p=pkg/n;self.assertTrue(p.is_file() and not p.is_symlink())
     want=(HERE/n).read_bytes();actual=p.read_bytes()
     if actual!=want:
      # Only the exact historic tracked test may be replaced in this
      # disposable clone to exercise the corrected fixture before freeze.
      self.assertEqual(n,'test_generate.py')
      self.assertEqual(g.sha(actual),'263712b89085a89d5197188f1991df73d95c5ed775779e87d0be6d8e767e94a8')
      shutil.copyfile(HERE/n,p)
    if cmd(src,'status','--porcelain','--untracked-files=all').strip():
     self.assertEqual(cmd(src,'diff','--name-only').decode().strip(),g.DIR+'/test_generate.py')
     cmd(src,'add','--',g.DIR+'/test_generate.py');parent=commit(src,'Local exact test-only fixture correction')
    else:parent=REF
   else:
    pkg.mkdir();[shutil.copyfile(HERE/n,pkg/n) for n in g.FILES]
    cmd(src,'add','--',g.DIR);parent=commit(src,'Local source fixture only')
   y,pins,counts=g.render(src,parent);self.assertEqual(len(pins),64);self.assertEqual(len(counts),11);self.assertLess(max(counts.values())+8,1024)
   self.assertEqual(y.count('ci/a03-normal-boot-trace-draft/run.py --repo'),1);self.assertEqual(y.count('actions/upload-artifact@'),1)
   self.assertIn('group: duo-f04-independent-host-273',y);self.assertIn('export TMPDIR="$temp"',y);self.assertIn('A03 NORMAL BOOT TRACE CIPHERTEXT SHA256',y);self.assertIn("VERSION='A03-NORMAL-BOOT-2'",y)
   self.assertNotIn('workflow_dispatch',y);self.assertNotIn('/run.py run 3>&-',y);self.assertNotIn('A03GeometryTests/testAsymmetric',y)
   s=scripts(y);self.assertEqual(len(s),3)
   for text in s:sp.run(['bash','-n'],input=text.encode(),check=True,timeout=30)
   target=src/g.NEW;target.write_text(y);cmd(src,'add','--',g.NEW);head=commit(src,g.MESSAGE);g.verify(src,parent,head)
   with self.assertRaises(ValueError):g.verify(src,parent,parent)
   shallow=base/'shallow'
   sp.run(['git','clone','-q','--no-local','--no-tags','--depth=1024',src.as_uri(),str(shallow)],check=True,timeout=180)
   self.assertEqual(cmd(shallow,'rev-parse','HEAD').decode().strip(),head)
   self.assertEqual(cmd(shallow,'rev-parse','--is-shallow-repository').strip(),b'true')
   env=dict(os.environ,GITHUB_SHA=head,GITHUB_RUN_ID='52000000001',RECIPIENT=g.RECIPIENT,TMPDIR=str(base));env.pop('PYTHONPATH',None)
   guard=s[0].split('# BEGIN LOCAL VERIFIED INPUTS\n',1)[1].split('# END LOCAL VERIFIED INPUTS',1)[0]
   sp.run(['bash','-euo','pipefail','-c',guard],cwd=shallow,env=env,stdout=sp.DEVNULL,check=True,timeout=120)
   # Exact shallow source tests actually run under owner-only filesystem umask;
   # no workflow, Swift compile, simulator, actual receipt or key access.
   for script in ('ci/a03-normal-launch-draft/test_source.py','ci/a03-normal-sender-draft/test_host.py','ci/a03-normal-boot-trace-draft/test_trace.py'):
    sp.run([sys.executable,'-B',script,str(shallow),head,'-q'],cwd=shallow,env=env,check=True,timeout=240)
   for n in (512,256,64):
    other=base/('old'+str(n));sp.run(['git','clone','-q','--no-local','--no-tags','--depth='+str(n),src.as_uri(),str(other)],check=True,timeout=180)
    p=sp.run(['bash','-euo','pipefail','-c',guard],cwd=other,env=env,stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=120)
    self.assertNotEqual(p.returncode,0,n)
   self.assertFalse(cmd(shallow,'status','--porcelain','--untracked-files=all').strip())
   # The actual changed-path and digest guard must reject extra scope rather
   # than the synthetic candidate being treated as an activation success.
   bad=shallow/'unexpected-file';bad.write_text('not allowed')
   r=sp.run(['bash','-euo','pipefail','-c',guard],cwd=shallow,env=env,stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=120)
   self.assertNotEqual(r.returncode,0)
if __name__=='__main__':unittest.main()
