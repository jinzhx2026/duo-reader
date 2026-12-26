import os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate_open_resilience as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True)
        cls.git('config','user.name','Offline Open resilience');cls.git('config','user.email','offline@example.invalid')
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
    def test_scope_pins_and_negatives(self):
        raw=g.render(self.repo,PARENT);head=self.activate();g.verify(self.repo,PARENT,head)
        y=yaml.safe_load(raw);job=y['jobs']['verify'];run=job['steps'][0]['run']
        self.assertEqual(y['on'],{'push':{'branches':['codex/shelf-atlas-273'],'paths':[g.WORKFLOW]}})
        self.assertEqual(y['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False})
        self.assertEqual(y['permissions'],{});self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn(PARENT,job['if'])
        self.assertIn('run_open.sh 3>&- || result=fail',run);self.assertIn('capture=sr.bound',run);self.assertIn('capture=capture)',run)
        self.assertNotIn('HOST_HELP_ADJUNCT',run);self.assertNotIn('ci/d09_original_gate.py --case',run);self.assertIn('8f5b78022a338e8f4774bee75a1827bf6bdd85c53449036411cdab8720c30ae5  ci/phone_decode.swift',run)
        self.assertEqual(run.count('age/age --encrypt'),1);self.assertEqual(job['steps'][1]['with']['path'],'${{ runner.temp }}/d09-transfer/object.age')
        for kw in ({'raw':raw.replace('capture=capture','capture=None').encode()},{'message':'old trigger'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]}):
            with self.assertRaises(ValueError):g.verify(self.repo,PARENT,self.activate(**kw))
        with self.assertRaises(ValueError):g.render(self.repo,head)
        for old_path in (g.PRIOR_WORKFLOW,g.pinned(self.repo).ROUTES['open'][1]):
            with self.assertRaises(ValueError):g.render(self.repo,self.commit(PARENT,[(old_path,b'prior route sentinel','100644')],'prior route exists'))
        for path in g.REVIEWED:
            with self.assertRaises(ValueError):g.render(self.repo,self.commit(PARENT,[(path,b'drift','100644')],'drift'))
        for path in g.DRAFT_FILES:
            path=g.DRAFT+'/'+path;raw_bytes=g.git(self.repo,'show',PARENT+':'+path)
            for bad_mode in ('100755','120000'):
                with self.assertRaises(ValueError):g.render(self.repo,self.commit(PARENT,[(path,raw_bytes,bad_mode)],'wrong mode'))
            self.git('read-tree',PARENT);self.git('update-index','--force-remove',path)
            missing=self.git('commit-tree',self.git('write-tree'),'-p',PARENT,'-m','missing support')
            with self.assertRaises(ValueError):g.render(self.repo,missing)
        for extra in ('extra.py','nested/extra.py'):
            with self.assertRaises(ValueError):g.render(self.repo,self.commit(PARENT,[(g.DRAFT+'/'+extra,b'extra','100644')],'extra support'))
        sp.run(['bash','-n'],input=run,text=True,check=True)
    def test_real_shallow_pretoolchain(self):
        raw=g.render(self.repo,PARENT);head=self.activate();self.git('update-ref','refs/heads/offline-open-resilience',head)
        run=yaml.safe_load(raw)['jobs']['verify']['steps'][0]['run'];script=run.split('export DEVELOPER_DIR=',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri())
        p=g.pinned(self.repo);_,depth=p.validate_parent(self.repo,PARENT,'open')
        for bad in (False,True):
            with tempfile.TemporaryDirectory() as tmp:
                env=dict(os.environ,RUNNER_TEMP=tmp,GITHUB_SHA=head);env.pop('RUNNER_DEBUG',None)
                r=sp.run(['bash','-c',script.replace('--depth='+str(depth),'--depth=64') if bad else script],env=env,text=True,capture_output=True,timeout=240)
                if bad:self.assertNotEqual(r.returncode,0);self.assertNotIn('CANDIDATE OK',r.stdout)
                else:self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertIn('OPEN_RESILIENCE_REGRESSIONS OK',r.stdout);self.assertIn('CANDIDATE OK',r.stdout)
if __name__=='__main__':unittest.main()
