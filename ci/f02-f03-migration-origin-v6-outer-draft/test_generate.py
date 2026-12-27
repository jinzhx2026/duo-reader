import json,os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import generate as g
REPO=Path(sys.argv.pop(1)).resolve()
DEPTH_ONLY='--depth-only' in sys.argv
if DEPTH_ONLY:sys.argv.remove('--depth-only')
HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);cls.repo=cls.root/'repo'
  sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(cls.repo)],check=True)
  cls.git('checkout','-q','--detach',g.git(REPO,'rev-parse','HEAD').decode().strip())
  cls.git('config','user.email','source-test@example.invalid');cls.git('config','user.name','Source Test')
  dest=cls.repo/g.DIR;dest.mkdir(parents=True,exist_ok=True)
  prior=cls.git('rev-parse','HEAD')
  allowed={g.DIR+'/'+name for name in g.FILES}
  actual=set(cls.git('ls-tree','-r','--name-only',prior,'--',g.DIR).splitlines())
  g.need(actual in (set(),allowed),'exact existing outer inventory')
  for name in g.FILES:shutil.copyfile(HERE/name,dest/name)
  cls.git('add',g.DIR)
  changed=cls.git('diff','--cached','--no-renames','--name-status').splitlines()
  g.need(all(line.split('\t')[0] in ('A','M') and line.split('\t')[1] in allowed for line in changed),'only exact outer source staging')
  if changed:cls.git('commit','-qm','Synthetic V6 source-only outer test')
  cls.parent=cls.git('rev-parse','HEAD')
  g.need((cls.parent!=prior)==bool(changed) and not cls.git('status','--short','--untracked-files=all'),'exact tracked source checkout')
  g.need(set(cls.git('ls-tree','-r','--name-only',cls.parent,'--',g.DIR).splitlines())==allowed and all(g.blob(cls.repo,cls.parent,g.DIR+'/'+name)==(HERE/name).read_bytes() and g.row(cls.repo,cls.parent,g.DIR+'/'+name).startswith('100644 blob ') for name in g.FILES),'exact test outer bytes and modes')
  cls.text=g.render(cls.repo,cls.parent);p=cls.repo/g.NEW;p.write_text(cls.text);cls.git('add',g.NEW);cls.git('commit','-qm',g.MESSAGE);cls.head=cls.git('rev-parse','HEAD')
  cls.script='\n'.join(line[10:] for line in cls.text.split('        run: |\n',1)[1].split('      - name:',1)[0].splitlines())+'\n'
 @classmethod
 def git(cls,*a):return g.git(cls.repo,*a).decode().strip()
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @unittest.skipIf(DEPTH_ONLY,'split depth verification')
 def test_scope(self):
  g.verify(self.repo,self.parent,self.head)
  sp.run(['bash','-n'],input=self.script.encode(),check=True)
  self.assertEqual(self.text.count('diagnostic.diagnostic('),1)
  self.assertIn('timeout-minutes: 120',self.text);self.assertIn('cancel-in-progress: false',self.text)
  self.assertIn(g.MARKER,self.text);self.assertIn(g.VERSION,self.text)
  self.git('reset','--quiet','--hard',self.parent)
  p=self.repo/g.NEW;p.write_text(self.text+'\n');self.git('add',g.NEW);self.git('commit','-qm',g.MESSAGE)
  with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.git('rev-parse','HEAD'))
  self.git('reset','--quiet','--hard',self.head)
 @unittest.skipIf(DEPTH_ONLY,'split depth verification')
 def test_fallback_and_envelope(self):
  fallback=self.script.split("<<'MIGRATION_FALLBACK'\n",1)[1].split('\nMIGRATION_FALLBACK',1)[0]
  env=self.script.split("<<'MIGRATION_ENVELOPE'\n",1)[1].split('\nMIGRATION_ENVELOPE',1)[0]
  p=self.root/'fallback.json';args=[sys.executable,'-I','-B','-',str(p),'123',self.head]
  sp.run(args,input=fallback,text=True,check=True)
  data=json.loads(p.read_bytes());self.assertEqual(data['runnerFailureOriginVersion'],g.VERSION)
  def run(x):
   p.write_text(json.dumps(x,sort_keys=True,separators=(',',':')));return sp.run(args,input=env,text=True,capture_output=True)
  self.assertEqual(run(data).stdout.strip(),'blocked')
  for k,v in [('runnerFailureOriginVersion','bad'),('bootInventoryVersion','bad'),('diagnosticCompleted',True),('productEvidence',True)]:
   self.assertNotEqual(run(dict(data,**{k:v})).returncode,0)
  x=dict(data);x.pop('runnerFailureOriginVersion');self.assertNotEqual(run(x).returncode,0)
 def test_real_shallow(self):
  # Actual Git shallow history; execute inherited shell source/pre-toolchain gates.
  gate=self.script.split('phase=SOURCE_STATIC',1)[0]
  begin=gate.index('test "$(git rev-parse HEAD)"');gate='set -euo pipefail\n'+gate[begin:]
  for depth,ok in ((1024,True),(512,False)):
   dest=self.root/('shallow'+str(depth));dest.mkdir()
   sp.run(['git','init','-q',str(dest)],check=True)
   # Local file transport respects real shallow depth; no external native/source request.
   sp.run(['git','-C',str(dest),'fetch','-q','--no-tags','--depth='+str(depth),'file://'+str(self.repo),self.head],check=True)
   sp.run(['git','-C',str(dest),'checkout','-q','--detach','FETCH_HEAD'],check=True)
   self.assertEqual(g.git(dest,'rev-parse','--is-shallow-repository').strip(),b'true' if depth==512 else b'false' if int(g.git(self.repo,'rev-list','--count',self.head))<=1024 else b'true')
   r=sp.run(['bash','-c',gate],cwd=dest,env={**os.environ,'GITHUB_SHA':self.head},capture_output=True)
   self.assertEqual(r.returncode==0,ok,r.stderr.decode()[-1000:])
if __name__=='__main__':unittest.main()
