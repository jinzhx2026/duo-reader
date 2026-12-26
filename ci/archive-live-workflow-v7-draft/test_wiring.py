import os,re,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
sys.path.insert(0,str(Path(__file__).resolve().parent))
import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.top=Path(cls.tmp.name).resolve();cls.repo=cls.top/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True)
        cls.git('checkout','-q','--detach',PARENT);cls.git('config','user.name','Offline V7 workflow');cls.git('config','user.email','offline@example.invalid')
        folder=cls.repo/g.FOLDER;folder.mkdir(parents=True,exist_ok=True)
        for name in ('README.md','generate.py','test_wiring.py'):shutil.copyfile(HERE/name,folder/name)
        if cls.git('status','--porcelain','--untracked-files=all','--',g.FOLDER):cls.git('add','--',g.FOLDER);cls.git('commit','-qm','offline V7 generator source only')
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
    def activate(self,raw=None,extra=(),message=g.MESSAGE,mode='100644'):
        data=g.render(self.repo,self.parent).encode() if raw is None else raw
        return self.commit(self.parent,[(g.PATH,data,mode),*extra],message)
    def test_exact_scope_and_old_regressions_native_tail_preservation(self):
        raw=g.render(self.repo,self.parent);head=self.activate();g.verify_activation(self.repo,self.parent,head)
        old=g.git(self.repo,'show',g.BASE+':'+g.OLD_PATH).decode();oldblock=old.split('          phase=REGRESSIONS\n',1)[1].split('          phase=TOOLCHAIN\n',1)[0]
        newblock=raw.split('          phase=REGRESSIONS\n',1)[1].split('          phase=TOOLCHAIN\n',1)[0]
        self.assertTrue(newblock.startswith(oldblock));self.assertTrue(set(g.here_rows(old,'TREE_PINS'))<=set(g.here_rows(raw,'TREE_PINS')));self.assertTrue(set(g.here_rows(old,'INPUTS'))<=set(g.here_rows(raw,'INPUTS')))
        y=yaml.safe_load(raw);job=y['jobs']['verify'];steps=job['steps'];run=steps[0]['run']
        self.assertEqual(y['on'],{'push':{'branches':['codex/shelf-atlas-273'],'paths':[g.PATH]}});self.assertEqual(y['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False});self.assertEqual(y['permissions'],{})
        self.assertIn(self.parent,job['if']);self.assertIn("github.run_attempt == '1'",job['if']);self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],120)
        oldtail=old.split('          phase=TOOLCHAIN\n',1)[1];newtail=raw.split('          phase=TOOLCHAIN\n',1)[1]
        expected=oldtail.replace('d10v6-transfer-','d10v7-transfer-').replace('d10v6-failed-','d10v7-failed-').replace('d10-archive-live-callback-v6-','d10-archive-live-callback-v7-').replace('ci/archive-live-callback-v6-draft/run.py --repo','ci/archive-live-callback-v7-draft/run.py --repo')
        self.assertEqual(newtail.rstrip('\n'),expected.rstrip('\n'))
        self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/d10v7-transfer-${{ github.run_id }}/object.age');self.assertEqual(steps[1]['with']['name'],'d10-archive-live-callback-v7-${{ github.run_id }}')
        self.assertNotIn('workflow_dispatch',raw);self.assertNotIn('secrets.',raw);self.assertIn('exec >/dev/null 2>&1',run);sp.run(['bash','-n'],input=run,text=True,check=True)
    def test_exact_scope_negatives(self):
        raw=g.render(self.repo,self.parent)
        for kw in ({'message':'wrong trigger'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('D10 CIPHERTEXT SHA256','wrong marker').encode()}):
            with self.assertRaises(ValueError):g.verify_activation(self.repo,self.parent,self.activate(**kw))
        with self.assertRaises(ValueError):g.render(self.repo,self.activate())
        other=self.commit(self.parent,[('note.md',b'x','100644')],'other parent')
        with self.assertRaises(ValueError):g.verify_activation(self.repo,other,self.activate())
        for path in (*(g.V7+'/'+x for x in g.V7_PINS),g.V7+'/extra.py','ci/archive-live-callback-v6-draft/callback_stream.py','ci/archive-live-workflow-v6-draft/generate.py','ci/archive-live-generated-v5-draft/cipher_sha.py','ci/archive-live-generated-v5-draft/generated.py','ci/modular-compile-final-audit-draft/audit.py','ci/modular-compile-gate-draft/gate.py',g.OLD_PATH,'ci/archive-live-integrated-v4-draft/lifecycle.py','ci/archive-live-lifecycle-draft/lifecycle.py','ci/archive-live-structural-v3-draft/structural.py','DuoReader/ReaderScreen.swift'):
            with self.subTest(path=path),self.assertRaises(ValueError):g.render(self.repo,self.commit(self.parent,[(path,b'drift','100644')],'drift'))
    def test_actual_shallow_full_pretoolchain_canonical_alias(self):
        raw=g.render(self.repo,self.parent);head=self.activate();self.git('update-ref','refs/heads/offline-d10v7',head)
        run=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];script=run.split('phase=TOOLCHAIN\n',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
        real=self.top/'real-default';real.mkdir(mode=0o700);alias=self.top/'alias-default';alias.symlink_to(real,target_is_directory=True)
        for bad in (False,True):
            with tempfile.TemporaryDirectory(dir=real) as folder:
                env=dict(os.environ,RUNNER_TEMP=folder,GITHUB_SHA=head,GITHUB_RUN_ID='123',TMPDIR=str(alias));env.pop('RUNNER_DEBUG',None)
                r=sp.run(['bash','-c',script.replace('--depth=256','--depth=64') if bad else script],env=env,text=True,capture_output=True,timeout=360)
                if bad:self.assertNotEqual(r.returncode,0);self.assertNotIn('D10 V7 SOURCE REGRESSIONS OK',r.stdout)
                else:
                    self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertEqual(r.stderr,'');lines=r.stdout.splitlines()
                    self.assertIn('D10 V3 SOURCE REGRESSIONS OK',lines);self.assertIn('D10 V4 SOURCE REGRESSIONS OK',lines);self.assertIn('D10 V5 SOURCE REGRESSIONS OK',lines);self.assertIn('D10 V6 SOURCE REGRESSIONS OK',lines);self.assertEqual(lines[-1],'D10 V7 SOURCE REGRESSIONS OK')
                    self.assertEqual(sum(x.startswith('D10 V3 REGRESSION ') and ' BEGIN utc=' in x for x in lines),9)
                    self.assertEqual(sum(x.startswith('D10 V4 REGRESSION ') and ' BEGIN utc=' in x for x in lines),7)
                    self.assertEqual(sum(x.startswith('D10 V3 REGRESSION ') and ' PASS exit=0' in x for x in lines),9)
                    self.assertEqual(sum(x.startswith('D10 V4 REGRESSION ') and ' PASS exit=0' in x for x in lines),7)
                    self.assertEqual(sum(x.startswith('D10 V5 REGRESSION ') and ' BEGIN utc=' in x for x in lines),4)
                    self.assertEqual(sum(x.startswith('D10 V5 REGRESSION ') and ' PASS exit=0' in x for x in lines),4)
                    self.assertEqual(sum(x.startswith('D10 V6 REGRESSION ') and ' BEGIN utc=' in x for x in lines),2)
                    self.assertEqual(sum(x.startswith('D10 V6 REGRESSION ') and ' PASS exit=0' in x for x in lines),2)
                    self.assertEqual(sum(x.startswith('D10 V7 REGRESSION ') and ' BEGIN utc=' in x for x in lines),2)
                    self.assertEqual(sum(x.startswith('D10 V7 REGRESSION ') and ' PASS exit=0' in x for x in lines),2)
                    for label in g.NEW_LABELS:
                        self.assertTrue(any(re.match(r'^D10 V7 REGRESSION '+label+r' script=[a-zA-Z0-9_./-]+ END utc=[0-9TZ:-]+ PASS exit=0$',line) for line in lines),label)
if __name__=='__main__':unittest.main()
