import hashlib,re,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import generate as g
REPO=Path(sys.argv.pop(1)).resolve()
def git(repo,*args):return g.git(repo,*args).decode().strip()
class Test(unittest.TestCase):
 def test_scope_and_shallow(self):
  parent=git(REPO,'rev-parse','HEAD')
  old,oldpins,_=g.prior(REPO,parent)
  text,pins,ancestry=g.source(REPO,parent);actual=g.transform(text,pins,ancestry)
  self.assertEqual(text,old);self.assertEqual(len(pins),118);self.assertTrue(set(oldpins.items())<=set(pins.items()))
  self.assertEqual(actual.split('          phase=NATIVE\n',1)[1],old.split('          phase=NATIVE\n',1)[1].replace('d09-pdf-dual-deadline-inventory-v2-','d09-pdf-dual-deadline-rc-metal-'))
  self.assertIn('group: duo-f04-independent-host-273',actual);self.assertIn('cancel-in-progress: false',actual);self.assertIn('github.event.repository.private == false',actual)
  self.assertIn('setup.py toolchain 3>&-',actual);self.assertIn('setup.py runtime 3>&-',actual)
  self.assertNotIn('c.metal()',actual);self.assertNotIn('-downloadPlatform',actual)
  run=actual.split('        run: |\n',1)[1].split('      - name: Admit bounded ciphertext transfer',1)[0]
  sp.run(['bash','-n'],input='\n'.join(row[10:] for row in run.splitlines()),text=True,check=True)
  with tempfile.TemporaryDirectory() as tmp:
   clone=Path(tmp)/'repo';sp.run(['git','clone','-q','--shared',str(REPO),str(clone)],check=True)
   git(clone,'checkout','-q','--detach',parent)
   (clone/g.NEW).write_text(actual);git(clone,'add',g.NEW)
   git(clone,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-q','-m',g.MESSAGE)
   head=git(clone,'rev-parse','HEAD');g.verify(clone,parent,head)
   with self.assertRaises(ValueError):g.render(clone,head)
   git(clone,'branch','offline-pdf-rc-metal',head)
   shallow=Path(tmp)/'shallow';sp.run(['git','clone','-q','--depth=1024','--no-tags','--branch','offline-pdf-rc-metal',clone.as_uri(),str(shallow)],check=True)
   self.assertEqual(git(shallow,'rev-parse','--is-shallow-repository'),'true')
   refs=re.findall(r'git rev-list --count ([0-9a-f]{40})\.\.HEAD\)" = "([0-9]+)"',actual)
   self.assertEqual(len(refs),20)
   for ref,n in refs:
    git(shallow,'merge-base','--is-ancestor',ref,'HEAD');self.assertEqual(git(shallow,'rev-list','--count',ref+'..HEAD'),n)
   for path,h in pins.items():self.assertEqual(hashlib.sha256((shallow/path).read_bytes()).hexdigest(),h)
   for depth in (512,256,64):
    neg=Path(tmp)/('old'+str(depth))
    sp.run(['git','clone','-q', '--depth='+str(depth),'--no-tags','--branch','offline-pdf-rc-metal',clone.as_uri(),str(neg)],check=True)
    self.assertTrue(any(sp.run(['git','-C',str(neg),'merge-base','--is-ancestor',r,'HEAD'],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode!=0 for r,n in refs),depth)

   git(clone,'checkout','-q','--detach',parent)
   path=clone/g.FOLDER/'setup.py';path.write_bytes(path.read_bytes()+b'\n# drift')
   git(clone,'add',str(path.relative_to(clone)));git(clone,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-q','-m','offline pin drift')
   with self.assertRaises(ValueError):g.render(clone,git(clone,'rev-parse','HEAD'))
if __name__=='__main__':unittest.main()
