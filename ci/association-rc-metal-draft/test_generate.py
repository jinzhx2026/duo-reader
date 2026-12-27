import hashlib,re,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import generate as g
REPO=Path(sys.argv.pop(1)).resolve()
def git(repo,*args):return g.git(repo,*args).decode().strip()
class Test(unittest.TestCase):
 def test_routes(self):
  parent=git(REPO,'rev-parse','HEAD')
  for route,counts in [('share',(98,41,9)),('open',(109,42,11))]:
   with self.subTest(route=route):
    t,meta,refs,pins,trees,added=g.inputs(REPO,parent,route);block,n=g.ancestry(REPO,parent,t,refs);actual=g.transform(t,meta,route,pins,trees,added,block)
    self.assertEqual((len(pins),len(trees)+len(added),n),counts)
    self.assertEqual(actual.split('          phase=NATIVE\n',1)[1],t.split('          phase=NATIVE\n',1)[1].replace(meta[3],g.ROUTES[route][3]))
    self.assertEqual(actual,g.render(REPO,parent,route));self.assertIn('setup.py toolchain 3>&-',actual);self.assertIn('setup.py runtime 3>&-',actual)
    self.assertNotIn('c.metal()',actual);self.assertNotIn('-downloadPlatform',actual)
    run=actual.split('        run: |\n',1)[1].split('\n      - name:',1)[0];sp.run(['bash','-n'],input='\n'.join(line[10:] for line in run.splitlines()),text=True,check=True)
    _,path,msg,_=g.ROUTES[route]
    with tempfile.TemporaryDirectory() as tmp:
     clone=Path(tmp)/'repo';sp.run(['git','clone','-q','--shared',str(REPO),str(clone)],check=True);git(clone,'checkout','-q','--detach',parent)
     (clone/path).write_text(actual);git(clone,'add',path);git(clone,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-q','-m',msg)
     head=git(clone,'rev-parse','HEAD');g.verify(clone,parent,head,route)
     with self.assertRaises(ValueError):g.render(clone,head,route)
     git(clone,'branch','offline-association',head);shallow=Path(tmp)/'shallow'
     sp.run(['git','clone','-q','--depth=512','--no-tags','--branch','offline-association',clone.as_uri(),str(shallow)],check=True)
     self.assertEqual(git(shallow,'rev-parse','--is-shallow-repository'),'true')
     for ref,number in re.findall(r'git rev-list --count ([a-f0-9]{40})\.\.HEAD\)" = "([0-9]+)"',actual):
      git(shallow,'merge-base','--is-ancestor',ref,'HEAD');self.assertEqual(git(shallow,'rev-list','--count',ref+'..HEAD'),number)
     for p,h in pins.items():self.assertEqual(hashlib.sha256((shallow/p).read_bytes()).hexdigest(),h)
     for p,meta in {**trees,**added}.items():self.assertEqual(git(shallow,'ls-tree','HEAD','--',p),meta+'\t'+p)
     git(clone,'checkout','-q','--detach',parent);p=clone/g.FOLDER/'setup.py';p.write_bytes(p.read_bytes()+b'\n# drift')
     git(clone,'add',str(p.relative_to(clone)));git(clone,'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-q','-m','offline drift')
     with self.assertRaises(ValueError):g.render(clone,git(clone,'rev-parse','HEAD'),route)
if __name__=='__main__':unittest.main()
