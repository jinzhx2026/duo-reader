"""Actual local shallow1024 old+new pretoolchain; no native or encryption."""
import os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
sys.path.insert(0,str(Path(__file__).resolve().parent));import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name).resolve()/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True);cls.git('checkout','-q','--detach',PARENT);cls.git('config','user.name','Offline Open span depth1024');cls.git('config','user.email','offline@example.invalid');folder=cls.repo/g.FOLDER;folder.mkdir(parents=True,exist_ok=True)
    for n in g.FILES:shutil.copyfile(HERE/n,folder/n)
    if cls.git('status','--porcelain','--untracked-files=all','--',g.FOLDER):cls.git('add','--',g.FOLDER);cls.git('commit','-qm','offline Open span depth1024 source only')
    cls.parent=cls.git('rev-parse','HEAD')
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @classmethod
 def git(cls,*args,data=None):return sp.check_output(['git','-C',str(cls.repo),*args],input=data,stderr=sp.DEVNULL).decode().strip()
 def commit(self,parent,files,message):
    self.git('read-tree',parent)
    for path,raw,mode in files:
     oid=self.git('hash-object','-w','--stdin',data=raw);self.git('update-index','--add','--cacheinfo',f'{mode},{oid},{path}')
    return self.git('commit-tree',self.git('write-tree'),'-p',parent,'-m',message)
 def activate(self,parent=None,raw=None,extra=(),message=g.MESSAGE,mode='100644'):
    parent=parent or self.parent;data=g.render(self.repo,parent).encode() if raw is None else raw;return self.commit(parent,[(g.WORKFLOW,data,mode),*extra],message)
 def test_exact_scope_and_unchanged_native_tail(self):
    raw=g.render(self.repo,self.parent);head=self.activate();g.verify(self.repo,self.parent,head);old=g.old_module(self.repo,self.parent).render(self.repo,self.parent);marker='\n          export DEVELOPER_DIR=';self.assertEqual(old.split(marker,1)[1],raw.split(marker,1)[1]);y=yaml.safe_load(raw);job=y['jobs']['verify'];steps=job['steps'];run=steps[0]['run'];self.assertEqual(y['on'],{'push':{'branches':['codex/shelf-atlas-273'],'paths':[g.WORKFLOW]}});self.assertEqual(y['permissions'],{});self.assertEqual(y['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False});self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],60);self.assertIn(self.parent,job['if']);self.assertIn(g.MESSAGE,job['if']);self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn('--depth=1024',run);self.assertNotIn('--depth=512',run);self.assertIn('OPEN_SPAN_REGRESSIONS OK',run);self.assertIn('run_open_span.sh 3>&- || result=fail',run);self.assertIn('capture=sr.bound',run);self.assertIn('gross=so.bound(proof)',run);self.assertIn('capture=capture,grossSpan=gross)',run);self.assertIn('8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5  ci/phone_decode.swift',run);self.assertNotIn('ci/d09_original_gate.py --case',run);self.assertEqual(run.count('age/age --encrypt'),1);self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/d09-transfer/object.age');self.assertEqual(steps[1]['with']['name'],g.ARTIFACT);self.assertIn('exec >/dev/null 2>&1',run);self.assertNotIn('workflow_dispatch',raw);self.assertNotIn('HOST_HELP_ADJUNCT',raw);sp.run(['bash','-n'],input=run,text=True,check=True)
 def test_exact_child_and_alias_pin_drift(self):
    raw=g.render(self.repo,self.parent)
    for kw in ({'message':'wrong trigger'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('--depth=1024','--depth=512').encode()},{'raw':raw.replace('grossSpan=gross','grossSpan=None').encode()}):
     with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.activate(**kw))
    with self.assertRaises(ValueError):g.render(self.repo,self.activate())
    other=self.commit(self.parent,[('note.md',b'x','100644')],'other parent')
    with self.assertRaises(ValueError):g.verify(self.repo,other,self.activate())
    span=g.old_module(self.repo,self.parent);old=span.old_module(self.repo,self.parent);base=old.pinned(self.repo);forbidden=(old.WORKFLOW,old.PRIOR_WORKFLOW,base.ROUTES['open'][1],base.base_generator(self.repo).ROUTES['open'][1]);
    for path in forbidden:
     with self.subTest(prior_path=path),self.assertRaises(ValueError):g.render(self.repo,self.commit(self.parent,[(path,b'drift','100644')],'previous alias'))
    used=self.commit(self.parent,[(g.WORKFLOW,b'consumed','100644')],'old route consumed')
    self.git('read-tree',used);self.git('update-index','--force-remove','--',g.WORKFLOW)
    removed=self.git('commit-tree',self.git('write-tree'),'-p',used,'-m','removed consumed route')
    with self.assertRaises(ValueError):g.render(self.repo,removed)
    for path in (g.OLD_GEN,g.OLD+'/README.md',g.FOLDER+'/generate.py',g.FOLDER+'/extra.py',g.FOLDER+'/nested/x',span.SPAN+'/span.py',span.OLD+'/run_open.sh','ci/share-persistence-draft/persistence.py','ci/d09_original_gate.py','DuoReader/ReadingRecord.swift'):
     with self.subTest(path=path),self.assertRaises((ValueError,RuntimeError)):g.render(self.repo,self.commit(self.parent,[(path,b'drift','100644')],'drift'))
    for n in g.FILES:
     path=g.FOLDER+'/'+n;contents=g.raw(self.repo,self.parent,path)
     with self.assertRaises(ValueError):g.render(self.repo,self.commit(self.parent,[(path,contents,'100755')],'wrong support mode'))
 def test_actual_shallow_full_pretoolchain(self):
    parent=self.parent;formal=g.old_module(self.repo,parent).old_module(self.repo,parent).pinned(self.repo).base_generator(self.repo).FORMAL;distance=int(self.git('rev-list','--count',formal+'..'+parent));self.assertGreater(distance,512);self.assertLess(distance+10,1024)
    raw=g.render(self.repo,parent);head=self.activate(parent=parent);self.git('update-ref','refs/heads/offline-open-span-1024',head);run=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];script=run.split('export DEVELOPER_DIR=',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
    fake=Path(self.tmp.name)/'fake';fake.mkdir();sent=fake/'SENTINEL'
    for name in ('xcrun','xcodebuild','xcodegen','simctl','swift','swiftc','age'):
     p=fake/name;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
    for depth in (1024,512,256):
     with self.subTest(depth=depth),tempfile.TemporaryDirectory() as folder:
      env=dict(os.environ,RUNNER_TEMP=folder,GITHUB_SHA=head,PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None);r=sp.run(['bash','-c',script.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=360)
      if depth!=1024:self.assertNotEqual(r.returncode,0);self.assertNotIn('CANDIDATE OK',r.stdout)
      else:self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('OPEN_RESILIENCE_REGRESSIONS OK',r.stdout);self.assertIn('OPEN_SPAN_REGRESSIONS OK',r.stdout);self.assertIn('CANDIDATE OK',r.stdout)
      self.assertFalse(sent.exists(),'no native/toolchain invocation in preflight')
if __name__=='__main__':unittest.main()
