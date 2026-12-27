"""Actual bounded shallow source-only pretoolchain and exact A08 one-path activation negatives."""
import os,re,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
sys.path.insert(0,str(Path(__file__).resolve().parent));import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.tmp=tempfile.TemporaryDirectory();cls.top=Path(cls.tmp.name).resolve();cls.repo=cls.top/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True);cls.git('checkout','-q','--detach',PARENT);cls.git('config','user.name','Offline A08 workflow');cls.git('config','user.email','offline@example.invalid');folder=cls.repo/g.FOLDER;folder.mkdir(parents=True,exist_ok=True)
    for n in ('README.md','generate.py','test_wiring.py'):shutil.copyfile(HERE/n,folder/n)
    if cls.git('status','--porcelain','--untracked-files=all','--',g.FOLDER):cls.git('add','--',g.FOLDER);cls.git('commit','-qm','offline A08 workflow source only')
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
 def test_exact_toolchain_single_native_and_cipher(self):
    raw=g.render(self.repo,self.parent);head=self.activate();g.verify(self.repo,self.parent,head);old=g.git(self.repo,'show',g.TEMPLATE_REF+':'+g.TEMPLATE).decode();section=lambda s:s.split('          phase=TOOLCHAIN\n',1)[1].split('          phase=NATIVE\n',1)[0];self.assertEqual(section(old),section(raw));y=yaml.safe_load(raw);job=y['jobs']['verify'];steps=job['steps'];run=steps[0]['run'];self.assertEqual(y['on'],{'push':{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]}});self.assertEqual(y['permissions'],{});self.assertEqual(y['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False});self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],120);self.assertIn(self.parent,job['if']);self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn(g.MESSAGE,job['if']);self.assertIn('bash ci/a08-direct-native-draft/run.sh 3>&- || result=fail',run);self.assertIn('bash ci/a08-direct-native-draft/seal.sh "$result" "$temp/age/age" "$transfer" 3>&-',run);self.assertIn('ci/archive-live-generated-v5-draft/cipher_sha.py',run);self.assertIn('exec >/dev/null 2>&1',run);self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/a08-transfer-${{ github.run_id }}/object.age');self.assertEqual(steps[1]['with']['name'],'a08-direct-comparison-${{ github.run_id }}');self.assertNotIn('workflow_dispatch',raw);self.assertNotIn('secrets.',raw);self.assertEqual([line.split()[1] for line in run.splitlines() if line.startswith('run_regression ')],list(g.LABELS));self.assertNotIn('archive-live-callback-v6-draft/run.py --repo',run);self.assertNotIn('combined36-purge-filelist-draft/run.py compile',run);_,pins,anc,depth,_,_=g.validate(self.repo,self.parent);self.assertGreaterEqual(len(pins),126+5+6+3);self.assertEqual(len(anc),24);self.assertIn(depth,(128,256,512));sp.run(['bash','-n'],input=run,text=True,check=True)
 def test_exact_negative_scope(self):
    raw=g.render(self.repo,self.parent)
    for kw in ({'message':'wrong trigger'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('A08 CIPHERTEXT SHA256','wrong marker').encode()}):
     with self.assertRaises(ValueError):g.verify(self.repo,self.parent,self.activate(**kw))
    with self.assertRaises(ValueError):g.render(self.repo,self.activate())
    other=self.commit(self.parent,[('note.md',b'x','100644')],'wrong parent')
    with self.assertRaises(ValueError):g.verify(self.repo,other,self.activate())
    paths=[*(g.HOST+'/'+n for n in g.HOST_PINS),g.HOST+'/extra.py',g.SOURCE+'/direct-note-entry.patch',g.SOURCE+'/A08DirectEntryUITests.swift',g.SOURCE+'/prepare.py',g.SOURCE+'/extra.py','ci/combined36-purge-filelist-draft/run.py','ci/combined36-purge-filelist-draft/extra.py','ci/third-batch-compile-draft/check.py','ci/d09_original_gate.py','ci/exact-uuid-cleanup-v2-draft/cleanup.py','ci/a03-geometry-receipt-draft/receipt.py','ci/archive-live-generated-v5-draft/cipher_sha.py','DuoReader/ReadingRecord.swift',g.COMPILED_WORKFLOW,g.TEMPLATE]
    for path in paths:
     with self.subTest(path=path),self.assertRaises((ValueError,RuntimeError)):g.render(self.repo,self.commit(self.parent,[(path,b'drift','100644')],'drift'))
 def test_actual_shallow_full_pretoolchain(self):
    parent=self.parent;_,_,anc,_,_,_=g.validate(self.repo,parent);tree=self.git('rev-parse',parent+'^{tree}')
    # Actual local shallow fetch; same-tree synthetic extra history only to force the former 256 cutoff.
    for i in range(max(0,262-max(anc.values()))):parent=self.git('commit-tree',tree,'-p',parent,'-m','offline same-tree extra history '+str(i))
    raw=g.render(self.repo,parent);head=self.activate(parent=parent);self.git('update-ref','refs/heads/offline-a08',head);run=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];script=run.split('phase=TOOLCHAIN\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri());self.assertIn('--depth=512',script);real=self.top/'real-default';real.mkdir(mode=0o700);alias=self.top/'alias-default';alias.symlink_to(real,target_is_directory=True)
    for bad in (False,True):
     with tempfile.TemporaryDirectory(dir=real) as folder:
      env=dict(os.environ,RUNNER_TEMP=folder,GITHUB_SHA=head,GITHUB_RUN_ID='123',TMPDIR=str(alias));env.pop('RUNNER_DEBUG',None);r=sp.run(['bash','-c',script.replace('--depth=512','--depth=256') if bad else script],env=env,text=True,capture_output=True,timeout=540)
      if bad:self.assertNotEqual(r.returncode,0);self.assertNotIn('A08 SOURCE REGRESSIONS OK',r.stdout)
      else:
       self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(r.stderr,'');lines=r.stdout.splitlines();self.assertEqual(lines[-1],'A08 SOURCE REGRESSIONS OK');self.assertEqual(sum(x.startswith('A08 REGRESSION ') and ' BEGIN utc=' in x for x in lines),len(g.LABELS));self.assertEqual(sum(x.startswith('A08 REGRESSION ') and ' PASS exit=0' in x for x in lines),len(g.LABELS))
       for label in g.LABELS:self.assertTrue(any(re.match(r'^A08 REGRESSION '+label+r' script=[a-zA-Z0-9_./-]+ END utc=[0-9TZ:-]+ PASS exit=0$',line) for line in lines),label)
if __name__=='__main__':unittest.main()
