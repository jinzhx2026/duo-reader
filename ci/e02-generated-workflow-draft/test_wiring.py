"""Actual bounded shallow pretoolchain and exact unique successor scope tests."""
import os,re,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
sys.path.insert(0,str(Path(__file__).resolve().parent));import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.tmp=tempfile.TemporaryDirectory();cls.top=Path(cls.tmp.name).resolve();cls.repo=cls.top/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True);cls.git('checkout','-q','--detach',PARENT);cls.git('config','user.name','Offline E02 V2 workflow');cls.git('config','user.email','offline@example.invalid');folder=cls.repo/g.FOLDER;folder.mkdir(parents=True,exist_ok=True)
    for n in ('README.md','generate.py','test_wiring.py'):shutil.copyfile(HERE/n,folder/n)
    if cls.git('status','--porcelain','--untracked-files=all','--',g.FOLDER):cls.git('add','--',g.FOLDER);cls.git('commit','-qm','offline E02 V2 source only')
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
    parent=parent or self.parent;data=g.render(self.repo,parent).encode() if raw is None else raw;return self.commit(parent,[(g.NEW,data,mode),*extra],message)
 def test_exact_native_section_toolchain_and_cipher(self):
    raw=g.render(self.repo,self.parent);head=self.activate();g.verify(self.repo,self.parent,head);old=g.old(self.repo,self.parent);base=old.render(self.repo,self.parent);section=lambda x:x.split('          phase=TOOLCHAIN\n',1)[1].split('          phase=NATIVE\n',1)[0];self.assertEqual(section(base),section(raw));y=yaml.safe_load(raw);job=y['jobs']['verify'];steps=job['steps'];run=steps[0]['run'];self.assertEqual(y['on'],{'push':{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]}});self.assertEqual(y['permissions'],{});self.assertEqual(y['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False});self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],120);self.assertIn(self.parent,job['if']);self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn(g.MESSAGE,job['if']);self.assertIn('--depth=512',run);self.assertIn('E02-GENERATED',run);self.assertIn('git rev-parse '+g.FREEZE+'^{tree}',run)
    self.assertIn('span.py shell run.sh',run);self.assertIn('span.py shell seal.sh',run);self.assertIn('E02-SPAN',run);self.assertIn('git rev-parse '+g.SPAN_FREEZE+'^{tree}',run);self.assertIn('bash "$temp/e02v2-run.sh" "$GITHUB_SHA" 3>&- || result=fail',run);self.assertIn('bash "$temp/e02v2-seal.sh" "$result" "$temp/age/age" "$transfer" 3>&-',run);self.assertIn('ci/archive-live-generated-v5-draft/cipher_sha.py',run);self.assertIn('exec >/dev/null 2>&1',run);self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/e02v2-transfer-${{ github.run_id }}/object.age');self.assertEqual(steps[1]['with']['name'],'e02-continuous-canvas-v2-${{ github.run_id }}');self.assertNotIn('workflow_dispatch',raw);self.assertNotIn('secrets.',raw);sp.run(['bash','-n'],input=run,text=True,check=True)
 def test_exact_negative_scope(self):
    raw=g.render(self.repo,self.parent)
    for kw in ({'message':'wrong trigger'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('E02 V2 CIPHERTEXT SHA256','wrong marker').encode()}):
     with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.activate(**kw))
    with self.assertRaises(ValueError):g.render(self.repo,self.activate())
    other=self.commit(self.parent,[('note.md',b'x','100644')],'other parent')
    with self.assertRaises(ValueError):g.verify(self.repo,other,self.activate())
    paths=[*(g.ADAPTER+'/'+n for n in g.PINS),g.ADAPTER+'/extra.py',*(g.SPAN+'/'+n for n in g.SPAN_PINS),g.SPAN+'/extra.py',*g.EXTRA,g.OLD,'ci/e02-continuous-host-draft/run.sh','ci/e02-continuous-host-draft/seal.sh','ci/e02-continuous-native-draft/E02ContinuousNoteTests.swift','DuoReader/ReadingRecord.swift']
    for path in paths:
     with self.subTest(path=path),self.assertRaises((ValueError,RuntimeError)):g.render(self.repo,self.commit(self.parent,[(path,b'drift','100644')],'drift'))
    old=g.old(self.repo,self.parent);prior=self.commit(self.parent,[(old.NEW,b'previous alias','100644')],'old alias')
    with self.assertRaises(ValueError):g.render(self.repo,prior)
 def test_actual_shallow_pretoolchain(self):
    parent=self.parent;formal=g.old(self.repo,parent).FORMAL
    distance=int(self.git('rev-list','--count',formal+'..'+parent));tree=self.git('rev-parse',parent+'^{tree}')
    # Add only synthetic same-tree history to prove bounded512 rather than unsafe old 256.
    for i in range(max(0,262-distance)):
     parent=self.git('commit-tree',tree,'-p',parent,'-m','offline same-tree history '+str(i))
    raw=g.render(self.repo,parent);head=self.activate(parent=parent);self.git('update-ref','refs/heads/offline-e02-v2',head);run=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];script=run.split('phase=TOOLCHAIN\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri());real=self.top/'real-default';real.mkdir(mode=0o700);alias=self.top/'alias-default';alias.symlink_to(real,target_is_directory=True)
    for bad in (False,True):
     with tempfile.TemporaryDirectory(dir=real) as folder:
      env=dict(os.environ,RUNNER_TEMP=folder,GITHUB_SHA=head,GITHUB_RUN_ID='123',TMPDIR=str(alias));env.pop('RUNNER_DEBUG',None);p=sp.run(['bash','-c',script.replace('--depth=512','--depth=256') if bad else script],env=env,text=True,capture_output=True,timeout=480)
      if bad:self.assertNotEqual(p.returncode,0);self.assertNotIn('E02 SOURCE REGRESSIONS OK',p.stdout)
      else:
       self.assertEqual(p.returncode,0,p.stdout+p.stderr);self.assertEqual(p.stderr,'');lines=p.stdout.splitlines();self.assertEqual(lines[-1],'E02 SOURCE REGRESSIONS OK');labels=(*g.old(self.repo,self.parent).LABELS,'E02-GENERATED','E02-SPAN');self.assertEqual(sum(x.startswith('E02 REGRESSION ') and ' BEGIN utc=' in x for x in lines),len(labels));self.assertEqual(sum(x.startswith('E02 REGRESSION ') and ' PASS exit=0' in x for x in lines),len(labels));
       for label in labels:self.assertTrue(any(re.match(r'^E02 REGRESSION '+label+r' script=[a-zA-Z0-9_./-]+ END utc=[0-9TZ:-]+ PASS exit=0$',line) for line in lines),label)
if __name__=='__main__':unittest.main()
