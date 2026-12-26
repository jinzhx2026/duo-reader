"""Offline exact one-time D04 COLLAPSE workflow wiring; never native or AGE."""
import os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml,generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class T(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.top=Path(cls.tmp.name).resolve();cls.repo=cls.top/'repo'
  sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True)
  cls.git('checkout','-q','--detach',PARENT);cls.git('config','user.name','Offline D04 COLLAPSE workflow');cls.git('config','user.email','offline@example.invalid')
  folder=cls.repo/g.FOLDER;folder.mkdir(parents=True,exist_ok=True)
  for n in ('README.md','generate.py','test_wiring.py'):shutil.copyfile(HERE/n,folder/n)
  if cls.git('status','--porcelain','--untracked-files=all','--',g.FOLDER):cls.git('add','--',g.FOLDER);cls.git('commit','-qm','offline D04 COLLAPSE workflow source only')
  cls.parent=cls.git('rev-parse','HEAD')
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @classmethod
 def git(cls,*a,data=None):return sp.check_output(['git','-C',str(cls.repo),*a],input=data,stderr=sp.DEVNULL).decode().strip()
 def commit(self,parent,files,message):
  self.git('read-tree',parent)
  for p,b,mode in files:
   oid=self.git('hash-object','-w','--stdin',data=b);self.git('update-index','--add','--cacheinfo',f'{mode},{oid},{p}')
  return self.git('commit-tree',self.git('write-tree'),'-p',parent,'-m',message)
 def activate(self,raw=None,extra=(),message=g.MESSAGE,mode='100644'):
  raw=g.render(self.repo,self.parent).encode() if raw is None else raw
  return self.commit(self.parent,[(g.PATH,raw,mode),*extra],message)
 def test_exact_one_case_and_private_tail(self):
  raw=g.render(self.repo,self.parent);g.verify(self.repo,self.parent,self.activate());y=yaml.safe_load(raw);j=y['jobs']['verify'];steps=j['steps'];run=steps[0]['run']
  self.assertEqual(y['on'],{'push':{'branches':['codex/shelf-atlas-273'],'paths':[g.PATH]}});self.assertEqual(y['permissions'],{});self.assertEqual(y['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False})
  self.assertIn(self.parent,j['if']);self.assertIn("github.run_attempt == '1'",j['if']);self.assertEqual(j['runs-on'],'xcode-27');self.assertEqual(j['timeout-minutes'],120)
  self.assertIn('exec >/dev/null 2>&1',run);self.assertIn('env -i HOME=',run);self.assertIn('python3 -B '+g.RECEIPT+'/run.py',run);self.assertNotIn('python3 -I -B '+g.RECEIPT+'/run.py',run)
  self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/d04collapsev1-transfer-${{ github.run_id }}/object.age');self.assertEqual(steps[1]['with']['name'],'d04-last-a-collapse-native-v1-${{ github.run_id }}')
  old=g.git(self.repo,'show',g.OLD+':'+g.OLD_PATH).decode();oldtail=old.split('          phase=TOOLCHAIN\n',1)[1];newtail=raw.split('          phase=TOOLCHAIN\n',1)[1]
  expected=oldtail.replace('d10v5-transfer-','d04collapsev1-transfer-').replace('d10v5-failed-','d04collapsev1-failed-').replace('d10-archive-live-generated-v5-','d04-last-a-collapse-native-v1-').replace('D10 CIPHERTEXT','D04 COLLAPSE CIPHERTEXT').replace('python3 -I -B ci/archive-live-generated-v5-draft/run.py --repo','python3 -B '+g.RECEIPT+'/run.py --repo')
  self.assertEqual(newtail,expected)
  prefix=run.split('phase=TOOLCHAIN\n',1)[0];self.assertNotIn('run_pure.sh',prefix);self.assertNotIn('ci/d04-native-runner-draft/test_runner.py',prefix);self.assertNotIn('ci/d04-consumer-native-draft/test_candidate.py',prefix);self.assertNotIn('ci/d04-consumer-live-draft/test_native.py',prefix);self.assertNotIn('ci/d07-directory-entry-followup/run.py compile',prefix)
  self.assertEqual(raw.count('actions/upload-artifact@'),1);self.assertNotIn('workflow_dispatch',raw);self.assertNotIn('secrets.',raw);sp.run(['bash','-n'],input=run,text=True,check=True)
 def test_scope_and_support_mutation(self):
  raw=g.render(self.repo,self.parent)
  for kw in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('D04 COLLAPSE CIPHERTEXT SHA256','wrong').encode()}):
   with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.activate(**kw))
  with self.assertRaises(ValueError):g.render(self.repo,self.activate())
  for p in (g.ROUTE+'/host.py',g.ROUTE+'/prepare.py',g.ROUTE+'/D04LastACollapseTests.swift',g.RECEIPT+'/lifecycle.py',g.RECEIPT+'/receipt.py',g.RECEIPT+'/unexpected.py','ci/archive-live-generated-v5-draft/cipher_sha.py','ci/d04-consumer-purge-followup-draft/consumer-purge.patch','ci/f04-native-receipt-draft/receipt.py','ci/strict-swift-filelist-draft/filelist.py','DuoReader/LibraryView.swift','.github/workflows/duo-combined36-d04-purge-exact-filelist.yml'):
   with self.subTest(path=p),self.assertRaises(ValueError):g.render(self.repo,self.commit(self.parent,[(p,b'changed','100644')],'drift'))
 def test_actual_shallow_canonical_pretoolchain(self):
  raw=g.render(self.repo,self.parent);head=self.activate();self.git('update-ref','refs/heads/offline-d04-collapse',head)
  script=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'].split('phase=TOOLCHAIN\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
  real=self.top/'real';real.mkdir(mode=0o700);alias=self.top/'alias';alias.symlink_to(real,target_is_directory=True)
  for bad in (False,True):
   with tempfile.TemporaryDirectory(dir=real) as d:
    env=dict(os.environ,RUNNER_TEMP=d,GITHUB_SHA=head,GITHUB_RUN_ID='123',TMPDIR=str(alias));env.pop('RUNNER_DEBUG',None)
    r=sp.run(['bash','-c',script.replace('--depth=256','--depth=64') if bad else script],env=env,text=True,capture_output=True,timeout=360)
    if bad:self.assertNotEqual(r.returncode,0);self.assertNotIn('D04 COLLAPSE SOURCE REGRESSIONS OK',r.stdout)
    else:
     self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(r.stderr,'')
     self.assertEqual(r.stdout.splitlines(),['D04 COLLAPSE UI SOURCE REGRESSIONS PASS','D04 COLLAPSE NATIVE SOURCE REGRESSIONS PASS','D04 COLLAPSE SOURCE REGRESSIONS OK'])
if __name__=='__main__':unittest.main()
