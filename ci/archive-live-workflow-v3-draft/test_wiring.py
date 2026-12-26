import hashlib,io,os,shutil,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
from unittest.mock import patch
import generate as g
import run as r
REPO=Path(sys.argv.pop(1)).resolve()
HERE=Path(__file__).resolve().parent
STRUCT=Path(os.environ.get('D10_STRUCT',str(REPO/g.STRUCT))).resolve()
class Generator(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.temp.cleanup);cls.repo=Path(cls.temp.name)/'repo'
  sp.run(['git','clone','-q','--shared',str(REPO),str(cls.repo)],check=True)
  cls.baseline=g.git(REPO,'rev-parse','HEAD').decode().strip()
  g.git(cls.repo,'checkout','-q','--detach',cls.baseline)
  dest=cls.repo/g.FOLDER;dest.mkdir(parents=True,exist_ok=True)
  for n in ('generate.py','run.py','test_wiring.py','README.md'):shutil.copyfile(HERE/n,dest/n)
  if g.git(cls.repo,'status','--porcelain','--untracked-files=all','--',g.FOLDER):cls.commit('Dormant v3 workflow generator',[g.FOLDER])
  cls.parent=g.git(cls.repo,'rev-parse','HEAD').decode().strip()
 @classmethod
 def commit(cls,msg,paths):
  sp.run(['git','-C',str(cls.repo),'add','--',*paths],check=True);sp.run(['git','-C',str(cls.repo),'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-q','-m',msg],check=True)
 def test_actual_generation_activation_and_shallow(self):
  text=g.render(self.repo,self.parent);old=g.load_template(self.repo,self.parent)
  for x in (g.PATH,g.MESSAGE,'runs-on: xcode-27','group: duo-d09-root-273',"github.run_attempt == '1'","--depth=256","timeout-minutes: 120",g.WRAPPER,g.STRUCT+'/test_review.py',g.RECIPIENT,'d10-archive-live-structural-v3-','VISUAL REVIEW PENDING'):
   self.assertIn(x,text)
  self.assertNotIn('python3 -I -B '+old.WRAPPER,text);self.assertNotIn('workflow_dispatch',text)
  run=text.split('        run: |\n',1)[1].split('      - name: Transfer ciphertext only',1)[0]
  script='\n'.join(x[10:] for x in run.splitlines())
  sp.run(['bash','-n'],input=script,text=True,check=True)
  dest=self.repo/g.PATH;dest.write_text(text);self.commit(g.MESSAGE,[g.PATH]);head=g.git(self.repo,'rev-parse','HEAD').decode().strip();g.verify_activation(self.repo,self.parent,head)
  with self.assertRaises(ValueError):g.render(self.repo,head)
  g.git(self.repo,'branch','offline-v3',head)
  shallow=Path(self.temp.name)/'shallow'
  sp.run(['git','clone','-q','--depth=256','--no-tags','--branch','offline-v3','file://'+str(self.repo),str(shallow)],check=True)
  self.assertEqual(g.git(shallow,'rev-parse','HEAD').decode().strip(),head)
  self.assertEqual(g.git(shallow,'rev-parse','--is-shallow-repository').strip(),b'true')
  for ancestor in (*old.ANCESTORS,g.BASE,g.REVIEW):g.git(shallow,'merge-base','--is-ancestor',ancestor,'HEAD')
  pins=script.split("cat > ../inputs <<'INPUTS'\n",1)[1].split('\nINPUTS',1)[0].splitlines()
  self.assertEqual(len(pins),len({p.split('  ')[1] for p in pins}))
  for line in pins:
   digest,p=line.split('  ');self.assertEqual(hashlib.sha256((shallow/p).read_bytes()).hexdigest(),digest,p)
  sp.run([sys.executable,'-B',str(shallow/g.STRUCT/'test_structural.py'),str(shallow)],check=True)
  sp.run([sys.executable,'-B',str(shallow/g.STRUCT/'test_review.py')],env=dict(os.environ,D10_REPO=str(shallow)),check=True)
 def test_old_parent_and_wrong_review_rejected(self):
  with self.assertRaises(ValueError):g.render(self.repo,g.BASE)
  g.git(self.repo,'checkout','-q','--detach',self.parent)
  p=self.repo/g.STRUCT/'structural.py';p.write_bytes(p.read_bytes()+b'\n# tampered')
  self.commit('tampered v3',[g.STRUCT+'/structural.py']);bad=g.git(self.repo,'rev-parse','HEAD').decode().strip()
  with self.assertRaises(ValueError):g.render(self.repo,bad)
  g.git(self.repo,'checkout','-q','--detach',self.parent)
 def test_wrong_activation_scope_and_old_path(self):
  g.git(self.repo,'checkout','-q','--detach',self.parent)
  text=g.render(self.repo,self.parent);p=self.repo/g.PATH;p.write_text(text)
  extra=self.repo/'unexpected-test';extra.write_text('no');self.commit(g.MESSAGE,[g.PATH,'unexpected-test'])
  bad=g.git(self.repo,'rev-parse','HEAD').decode().strip()
  with self.assertRaises(ValueError):g.verify_activation(self.repo,self.parent,bad)
  g.git(self.repo,'checkout','-q','--detach',self.parent)
  old=g.load_template(self.repo,self.parent);p=self.repo/old.PATH;p.write_text('old activation')
  self.commit('old path',[old.PATH]);bad=g.git(self.repo,'rev-parse','HEAD').decode().strip()
  with self.assertRaises(ValueError):g.render(self.repo,bad)
  g.git(self.repo,'checkout','-q','--detach',self.parent)
class Wrapper(unittest.TestCase):
 def test_wrapper_pin(self):
  self.assertEqual(hashlib.sha256((HERE/'run.py').read_bytes()).hexdigest(),g.FIXED[g.WRAPPER])
  self.assertIn(g.STRUCT+'/structural.py',r.PINS);self.assertNotIn('ci/archive-live-structural-draft/structural.py',r.PINS)
 def invoke(self,failed,result,header=True,version=r.VERSION,raise_after=False):
  with tempfile.TemporaryDirectory() as d:
   top=Path(d).resolve();repo=top/'repo';repo.mkdir();scratch=top/'scratch';scratch.mkdir(mode=0o700);transfer=top/'transfer';transfer.mkdir(mode=0o700);age=top/'age';age.write_text('mock');cipher=transfer/'object.age'
   called=[]
   def diagnostic(repo,build,out):
    called.append('native');out.mkdir(mode=0o700)
    if failed:raise ValueError('synthetic failure')
   def seal(repo,out,cipher,run,commit,**kw):
    called.append('seal');self.assertEqual(kw['native_failed'],failed)
    cipher.write_bytes(b'age-encryption.org/v1\n-> X25519synthetic' if header else b'bad');cipher.chmod(0o600)
    if raise_after:raise ValueError('partial')
    return result
   sender=types.SimpleNamespace(seal=seal,VERSION=version,KIND=r.KIND,CASE=r.CASE,RECIPIENT=r.RECIPIENT,FAIL_ONLY=r.FAIL_ONLY,ALLOW={})
   with patch.object(r.subprocess,'check_output',return_value='a'*40+'\n'),patch.object(r,'load',side_effect=[types.SimpleNamespace(diagnostic=diagnostic),sender]):
    if version!=r.VERSION:
     with self.assertRaises(ValueError):r.run(repo,scratch,cipher,age,'1','a'*40)
     self.assertEqual(called,[]);self.assertFalse(cipher.exists());return
    status=r.run(repo,scratch,cipher,age,'1','a'*40)
   expected=2 if raise_after or not header or result not in ('native-pass','fail') or (failed and result!='fail') else (0 if result=='native-pass' else 1)
   self.assertEqual(status,expected);self.assertEqual(cipher.exists(),expected in (0,1))
 def test_status_and_no_old_relabel(self):
  for case in ((False,'native-pass',True,r.VERSION,False),(False,'fail',True,r.VERSION,False),(True,'fail',True,r.VERSION,False),(True,'native-pass',True,r.VERSION,False),(False,'fake',True,r.VERSION,False),(False,'fail',False,r.VERSION,False),(False,'fail',True,r.VERSION,True),(False,'native-pass',True,'D10-ARCHIVE-2',False)):
   with self.subTest(case=case):self.invoke(*case)
 def test_setup_no_evidence_no_transfer(self):
  with tempfile.TemporaryDirectory() as d:
   top=Path(d).resolve();repo=top/'repo';repo.mkdir();scratch=top/'scratch';scratch.mkdir(mode=0o700);transfer=top/'transfer';transfer.mkdir(mode=0o700);age=top/'age';age.write_text('mock');cipher=transfer/'object.age'
   def fail(*a):raise ValueError('before evidence')
   def forbidden(*a,**kw):raise AssertionError('must not seal absent evidence')
   sender=types.SimpleNamespace(seal=forbidden,VERSION=r.VERSION,KIND=r.KIND,CASE=r.CASE,RECIPIENT=r.RECIPIENT,FAIL_ONLY=r.FAIL_ONLY,ALLOW={})
   with patch.object(r.subprocess,'check_output',return_value='a'*40+'\n'),patch.object(r,'load',side_effect=[types.SimpleNamespace(diagnostic=fail),sender]):
    self.assertEqual(r.run(repo,scratch,cipher,age,'1','a'*40),2);self.assertFalse(cipher.exists())
 def test_receiver_versions_cannot_relabel(self):
  v3=r.load(REPO,g.STRUCT+'/structural.py')
  raw=g.git(REPO,'show',g.REVIEW+':ci/archive-live-structural-draft/structural.py')
  old=types.ModuleType('old_receiver');old.__file__='old_receiver.py';exec(compile(raw,old.__file__,'exec'),old.__dict__)
  self.assertEqual(old.VERSION,'D10-ARCHIVE-2');self.assertEqual(v3.VERSION,'D10-ARCHIVE-3')
  with tempfile.TemporaryDirectory() as d:
   out=Path(d).resolve();(out/'lifecycle.json').write_bytes(b'{"synthetic":true}')
   for sender,other in ((old,v3),(v3,old)):
    stream=io.BytesIO();sender.pack_stream(out,stream,'1','a'*40,report=None,reason='native-lifecycle-incomplete')
    stream.seek(0);self.assertEqual(sender.check_tar(stream,'1','a'*40)['result'],'fail')
    stream.seek(0)
    with self.assertRaises(ValueError):other.check_tar(stream,'1','a'*40)
if __name__=='__main__':unittest.main()
