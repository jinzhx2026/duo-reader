import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate_a03_phone_workflow as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True)
        cls.git('config','user.name','Offline A03 workflow');cls.git('config','user.email','offline@example.invalid')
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
        data=g.render(self.repo,PARENT).encode() if raw is None else raw
        return self.commit(PARENT,[(g.WORKFLOW,data,mode),*extra],message)
    def test_exact_phone_scope_and_private_workflow(self):
        raw=g.render(self.repo,PARENT);head=self.activate();g.verify(self.repo,PARENT,head)
        obj=yaml.safe_load(raw);job=obj['jobs']['verify'];steps=job['steps'];run=steps[0]['run']
        self.assertEqual(obj['on'],{'push':{'branches':['codex/shelf-atlas-273'],'paths':[g.WORKFLOW]}})
        self.assertEqual(obj['permissions'],{});self.assertEqual(obj['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False})
        self.assertIn(PARENT,job['if']);self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn(g.MESSAGE,job['if']);self.assertEqual(job['runs-on'],'xcode-27')
        self.assertEqual(steps[0]['env'],{'RECIPIENT':g.RECIPIENT});self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/a03-geo-transfer/object.age')
        self.assertEqual(steps[1]['with']['name'],'a03-geo-phone-${{ github.run_id }}');self.assertEqual(len([s for s in steps if 'upload-artifact' in s.get('uses','')]),1)
        self.assertIn('run.sh phone 3>&- || result=fail',run);self.assertIn('seal.sh phone "$result"',run);self.assertIn('USER="$runner_account" LOGNAME="$runner_account"',run)
        self.assertIn('GITHUB_RUN_ID="$GITHUB_RUN_ID" GITHUB_SHA="$GITHUB_SHA"',run);self.assertIn('age-v1.3.1-darwin-arm64.tar.gz',run)
        self.assertIn('01120ea2cbf0463d4c6bd767f99f3271bbed1cdc8a9aa718a76ba1fe4f01998b',run)
        self.assertNotIn('run.sh fold',run);self.assertNotIn('ci/d09/seal.py',run);self.assertNotIn('workflow_dispatch',raw);self.assertNotIn('secrets.',raw)
        self.assertIn('exec >/dev/null 2>&1',run);self.assertIn('test ! -e "$RUNNER_TEMP/a03-geo-failed"',steps[2]['run'])
        self.assertEqual(g.validate(self.repo,PARENT),256)
        sp.run(['bash','-n'],input=run,text=True,check=True)
    def test_wrong_trigger_scope_and_support_drift(self):
        raw=g.render(self.repo,PARENT)
        for kwargs in ({'message':'wrong trigger'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('run.sh phone','run.sh fold').encode()}):
            with self.assertRaises(ValueError):g.verify(self.repo,PARENT,self.activate(**kwargs))
        with self.assertRaises(ValueError):g.render(self.repo,self.activate())
        note=self.commit(PARENT,[('offline-note.md',b'x','100644')],'offline note')
        with self.assertRaises(ValueError):g.verify(self.repo,note,self.activate())
        for path in ('ci/a03-geometry-host-draft/capture.py','ci/a03-geometry-receipt-draft/receipt.py','ci/a03-geometry-native-draft/A03GeometryTests.swift','ci/reader-tools-draft/reader-tools.patch','ci/reader-tools-rtl-followup/rtl-comparison.patch','ci/exact-uuid-cleanup-v2-draft/cleanup.py','ci/d09_original_gate.py','ci/receipt/verify.py','ci/compile_inner_ticks.py','DuoReader/ReaderScreen.swift'):
            with self.subTest(path=path),self.assertRaises(ValueError):g.render(self.repo,self.commit(PARENT,[(path,b'drift','100644')],'drift'))
    def test_real_shallow_pretoolchain(self):
        head=self.activate();self.git('update-ref','refs/heads/offline-a03-phone',head)
        raw=g.render(self.repo,PARENT);run=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run']
        script=run.split('export DEVELOPER_DIR=',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
        depth=g.validate(self.repo,PARENT)
        for bad in (False,True):
            with tempfile.TemporaryDirectory() as folder:
                env=dict(os.environ,RUNNER_TEMP=folder,GITHUB_SHA=head);env.pop('RUNNER_DEBUG',None)
                r=sp.run(['bash','-c',script.replace('--depth='+str(depth),'--depth=64') if bad else script],env=env,text=True,capture_output=True,timeout=240)
                if bad:self.assertNotEqual(r.returncode,0);self.assertNotIn('CANDIDATE OK',r.stdout)
                else:self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('A03_REGRESSIONS OK',r.stdout);self.assertIn('CANDIDATE OK',r.stdout)
if __name__=='__main__':unittest.main()
