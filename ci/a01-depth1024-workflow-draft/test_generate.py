"""Actual local shallow1024 A01 source gates and exact one-time child."""
import os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import yaml
import generate as g
SOURCE=Path(sys.argv.pop(1)).resolve();PARENT=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=Path.cwd();cls.tmp=tempfile.TemporaryDirectory();cls.repo=Path(cls.tmp.name)/'repo'
        sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.repo)],check=True);os.chdir(cls.repo);cls.git('checkout','-q','--detach',PARENT)
        cls.git('config','user.name','Offline A01 depth1024');cls.git('config','user.email','offline@example.invalid');folder=cls.repo/g.OWN;folder.mkdir(parents=True,exist_ok=True)
        for n in g.FILES:shutil.copyfile(HERE/n,folder/n)
        if cls.git('status','--porcelain','--untracked-files=all','--',g.OWN):cls.git('add','--',g.OWN);cls.git('commit','-qm','offline A01 depth1024 source only')
        cls.parent=cls.git('rev-parse','HEAD')
    @classmethod
    def tearDownClass(cls):os.chdir(cls.old);cls.tmp.cleanup()
    @classmethod
    def git(cls,*args,data=None):return sp.check_output(['git','-C',str(cls.repo),*args],input=data,stderr=sp.DEVNULL).decode().strip()
    def commit(self,parent,files,message):
        self.git('read-tree',parent)
        for path,raw,mode in files:
            if raw is None:self.git('update-index','--force-remove','--',path);continue
            oid=self.git('hash-object','-w','--stdin',data=raw);self.git('update-index','--add','--cacheinfo',f'{mode},{oid},{path}')
        return self.git('commit-tree',self.git('write-tree'),'-p',parent,'-m',message)
    def activate(self,raw=None,extra=(),message=g.MESSAGE,mode='100644',parent=None):
        parent=parent or self.parent;data=g.render(parent)[0].encode() if raw is None else raw
        return self.commit(parent,[(g.NEW,data,mode),*extra],message)
    def test_exact_scope_and_tail(self):
        raw,pins,anc=g.render(self.parent);g.verify(self.parent,self.activate());self.assertEqual(len(pins),42);self.assertGreater(max(anc.values()),512);self.assertLess(max(anc.values())+10,1024)
        old=g.old_module(self.parent).render(self.parent)[0];marker='\n          export DEVELOPER_DIR=';self.assertEqual(old.split(marker,1)[1],raw.split(marker,1)[1])
        obj=yaml.safe_load(raw);job=obj['jobs']['verify'];steps=job['steps'];run=steps[0]['run'];self.assertEqual(obj['on']['push'],{'branches':['codex/shelf-atlas-273'],'paths':[g.NEW]});self.assertIn("github.run_attempt == '1'",job['if']);self.assertIn(self.parent,job['if']);self.assertIn(g.MESSAGE,job['if']);self.assertEqual(obj['permissions'],{});self.assertEqual(obj['concurrency'],{'group':'duo-d09-root-273','cancel-in-progress':False});self.assertEqual(job['runs-on'],'xcode-27');self.assertEqual(job['timeout-minutes'],60)
        self.assertIn('--depth=1024',run);self.assertIn('A01_STANDARD_PAPER_SOURCE_REGRESSIONS OK',run);self.assertIn('capture.py prepare',run);self.assertIn('capture.py fixture',run);self.assertEqual(run.count('bash ci/a01-native-runner-draft/run.sh 3>&- || result=fail'),1);self.assertIn('seal.sh "$result"',run);self.assertIn('exec >/dev/null 2>&1',run);self.assertIn('test ! -e "$RUNNER_TEMP/a01-standard-paper-failed"',steps[2]['run']);self.assertEqual(steps[1]['with']['path'],'${{ runner.temp }}/a01-standard-paper-transfer/object.age');self.assertEqual(steps[1]['with']['retention-days'],1);self.assertEqual(raw.count('actions/upload-artifact@'),1);self.assertNotIn('workflow_dispatch',raw);self.assertNotIn('secrets.',raw);sp.run(['bash','-n'],input=run,text=True,check=True)
    def test_exact_child_deleted_path_and_drift(self):
        raw=g.render(self.parent)[0]
        for kw in ({'message':'wrong'},{'mode':'100755'},{'extra':[('extra.md',b'x','100644')]},{'raw':raw.replace('--depth=1024','--depth=512').encode()},{'raw':raw.replace('ci/a01-native-runner-draft/run.sh','ci/a01-native-runner-draft/other.sh').encode()}):
            with self.assertRaises(RuntimeError):g.verify(self.parent,self.activate(**kw))
        consumed=self.activate()
        with self.assertRaises(RuntimeError):g.render(consumed)
        deleted=self.commit(consumed,[(g.NEW,None,None)],'delete previous A01 trigger');self.assertFalse(g.entry(deleted,g.NEW))
        with self.assertRaises(RuntimeError):g.render(deleted)
        other=self.commit(self.parent,[('note.md',b'x','100644')],'other parent')
        with self.assertRaises(RuntimeError):g.verify(self.parent,self.activate(parent=other))
        for path in (g.OLD_GEN,g.OLD+'/README.md',g.OWN+'/generate.py',g.OWN+'/extra.py','ci/a01-standard-paper-draft/geometry-observer.patch','ci/a01-native-runner-draft/run.sh','ci/d09_original_gate.py','DuoReader/ReaderScreen.swift'):
            with self.subTest(path=path),self.assertRaises(RuntimeError):g.render(self.commit(self.parent,[(path,b'drift','100644')],'drift'))
        for n in g.FILES:
            path=g.OWN+'/'+n
            with self.assertRaises(RuntimeError):g.render(self.commit(self.parent,[(path,g.raw(self.parent,path),'100755')],'wrong support mode'))
        later=self.commit(self.parent,[('.github/workflows/duo-unrelated-offline-a01-example.yml',b'unrelated','100644')],'unrelated activation');self.assertIn(later,g.render(later)[0])
    def test_actual_shallow_pretoolchain(self):
        head=self.activate();self.git('update-ref','refs/heads/offline-a01-depth1024',head);run=yaml.safe_load(g.render(self.parent)[0])['jobs']['verify']['steps'][0]['run'];script=run.split('export DEVELOPER_DIR=',1)[0].replace('https://github.com/jinzhx2026/duo-reader.git',self.repo.as_uri());self.assertIn('--depth=1024',script)
        fake=Path(self.tmp.name)/'fake';fake.mkdir();sent=fake/'SENTINEL'
        for name in ('xcrun','xcodebuild','xcodegen','simctl','swift','swiftc','age'):
            p=fake/name;p.write_text("#!/bin/sh\ntouch '"+str(sent)+"'\nexit 97\n");p.chmod(0o700)
        for depth in (1024,512,256):
            with self.subTest(depth=depth),tempfile.TemporaryDirectory() as folder:
                env=dict(os.environ,RUNNER_TEMP=folder,GITHUB_SHA=head,PATH=str(fake)+':'+os.environ['PATH']);env.pop('RUNNER_DEBUG',None);result=sp.run(['bash','-c',script.replace('--depth=1024','--depth='+str(depth))],env=env,text=True,capture_output=True,timeout=360)
                if depth!=1024:self.assertNotEqual(result.returncode,0);self.assertNotIn('CANDIDATE OK',result.stdout)
                else:self.assertEqual(result.returncode,0,result.stdout+result.stderr);self.assertIn('A01_STANDARD_PAPER_SOURCE_REGRESSIONS OK',result.stdout);self.assertIn('CANDIDATE OK',result.stdout)
                self.assertFalse(sent.exists(),'no native/simulator/toolchain invocation in preflight')
if __name__=='__main__':unittest.main()
