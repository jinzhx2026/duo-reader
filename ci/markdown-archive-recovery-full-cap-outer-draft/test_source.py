"""New outer budget, exact generator/marker and local shallow-only preflight checks."""
import contextlib,io,json,re,subprocess as sp,sys,tempfile,types,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
g=types.ModuleType('generator');g.__file__=str(HERE/'generate.py');exec(compile((HERE/'generate.py').read_bytes(),'generate.py','exec'),g.__dict__)
RUNNER=(HERE/'runner.py').read_bytes()
r=types.ModuleType('runner');exec(compile(RUNNER,'runner.py','exec'),r.__dict__)
class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=g.configuration(REPO,g.FREEZE);cls.preview=g.preview(REPO,g.FREEZE,RUNNER)
    def test_exact_nominal_budget_and_full_cap(self):
        caps=[x[1] for x in self.c['plan']]+[g.RECONSTRUCT]
        self.assertEqual(len(self.c['plan']),48);self.assertEqual(sum(caps),610)
        self.assertEqual(g.OUTER-sum(caps)-g.INNER-g.REAP-g.LOCAL,95)
        self.assertEqual(r.OUTER,g.OUTER);self.assertEqual(r.INNER,g.INNER)
        self.assertEqual([x[1] for x in self.c['plan'][:3]],[10,90,30])
        self.assertEqual((r.SOURCE_WRAPPER,r.HOST_WRAPPER,r.STATUS),(75,365,10))
        r.time=types.SimpleNamespace(monotonic=lambda:0)
        for i,cap in enumerate(caps):
            threshold=sum(caps[i:])+g.INNER+g.REAP+g.LOCAL
            self.assertEqual(r.admit(threshold,caps[i:],g.INNER+g.LOCAL),cap)
            with self.assertRaises(ValueError):r.admit(threshold-.001,caps[i:],g.INNER+g.LOCAL)
    def test_preview_single_job_and_syntax(self):
        import yaml
        y=yaml.safe_load(self.preview)
        self.assertEqual(list(y['jobs']),['verify'])
        self.assertEqual(y['jobs']['verify']['runs-on'],'xcode-27')
        self.assertEqual(y['jobs']['verify']['timeout-minutes'],25)
        self.assertEqual(y['on']['push']['paths'],[g.NEW])
        self.assertIn(g.FREEZE,y['jobs']['verify']['if'])
        script=y['jobs']['verify']['steps'][0]['run']
        sp.run(['bash','-n'],input=script.encode(),check=True)
        body=script.split("<<'PY'\n",1)[1].rsplit('\nPY',1)[0]
        compile(body,'outer.py','exec')
        for token in ('upload-artifact','os.killpg','rm -rf','xcodebuild test','simctl'):
            self.assertNotIn(token,script)
        self.assertIn('depth=1024',script)
        self.assertIn(g.DERIVED,script)
        self.assertNotIn('subprocess',r.RECONSTRUCT)
        self.assertNotIn('git(',r.RECONSTRUCT)
    def test_fixed_marker_only_no_raw(self):
        self.assertEqual(r.marker_lines('SOURCE',0,r.STATIC+b'\n',b''),[r.STATIC.decode()])
        self.assertEqual(r.marker_lines('HOST',0,r.SUCCESS+b'\n',b''),[r.SUCCESS.decode()])
        allowed=b'MARKDOWN RETAINED HOST COMPILE COMMAND_RESULT BLOCKED\nMARKDOWN RETAINED BLOCKED\n'
        self.assertEqual(r.marker_lines('HOST',1,allowed,b'private raw'),allowed.decode().splitlines())
        for out in (b'private raw\n',allowed+b'private raw\n',b'MARKDOWN RETAINED HOST arbitrary CHECK BLOCKED\nMARKDOWN RETAINED BLOCKED\n'):
            with self.assertRaises(ValueError):r.marker_lines('HOST',1,out,b'')
        with self.assertRaises(ValueError):r.marker_lines('HOST',0,r.SUCCESS+b'\n',b'private')
    def test_child_environment_and_hosted_gate(self):
        exact={'GITHUB_ACTIONS':'true','GITHUB_REPOSITORY':'jinzhx2026/duo-reader',
               'GITHUB_REF':'refs/heads/codex/shelf-atlas-273','GITHUB_EVENT_NAME':'push',
               'GITHUB_RUN_ATTEMPT':'1','RUNNER_OS':'macOS','RUNNER_ARCH':'ARM64',
               'RUNNER_ENVIRONMENT':'github-hosted'}
        private={**exact,'PATH':'/usr/bin:/bin','HOME':'/real/home','TMPDIR':'/real/tmp',
                 'GITHUB_TOKEN':'secret','GH_TOKEN':'secret','ACTIONS_RUNTIME_TOKEN':'secret',
                 'ACTIONS_ID_TOKEN_REQUEST_TOKEN':'secret','GITHUB_OUTPUT':'/secret/out',
                 'GITHUB_ENV':'/secret/env','OTHER_PASSWORD':'secret'}
        r.platform=types.SimpleNamespace(system=lambda:'Darwin',machine=lambda:'arm64')
        r.hosted_identity(private)
        env=r.child_env(private,Path('/isolated/home'),Path('/isolated/tmp'))
        self.assertEqual(env,{'HOME':'/isolated/home','PATH':'/usr/bin:/bin','TMPDIR':'/isolated/tmp','LANG':'en_US.UTF-8',
                              'GIT_TERMINAL_PROMPT':'0','GIT_NO_REPLACE_OBJECTS':'1','PYTHONDONTWRITEBYTECODE':'1'})
        self.assertNotIn('secret',repr(env))
        self.assertIn(b'env=child_env(os.environ,home,temp)',RUNNER)
        self.assertNotIn(b'env=dict(os.environ)',RUNNER)
        for k in exact:
            with self.assertRaises(ValueError):r.hosted_identity({**private,k:'wrong'})
        with self.assertRaises(ValueError):r.hosted_identity({**private,'RUNNER_DEBUG':'1'})
        with self.assertRaises(ValueError):r.child_env({**private,'PATH':'relative:/usr/bin'},Path('/h'),Path('/t'))
        r.platform=types.SimpleNamespace(system=lambda:'Linux',machine=lambda:'arm64')
        with self.assertRaises(ValueError):r.hosted_identity(private)
    def test_historical_canonical_message_bytes(self):
        raw=g.rawgit(REPO,'cat-file','commit',g.ACT)
        message=raw.split(b'\n\n',1)[1]
        self.assertFalse(message.endswith(b'\n'))
        self.assertEqual(g.rawgit(REPO,'show','-s','--format=%B',g.ACT),message+b'\n')
        raw=g.rawgit(REPO,'cat-file','commit',g.FREEZE)
        message=raw.split(b'\n\n',1)[1]
        self.assertFalse(message.endswith(b'\n'))
        self.assertEqual(g.rawgit(REPO,'show','-s','--format=%B',g.FREEZE),message+b'\n')
        self.assertEqual(next(x[3] for x in self.c['plan'] if x[0]=='CHECK_MESSAGE'),g.MESSAGE+'\n')
        self.assertGreater(int(g.git(REPO,'rev-list','--count',g.FREEZE)),1024)
        self.assertLess(int(g.git(REPO,'rev-list','--count',g.BASE+'..'+g.FREEZE))+1+8,1024)
    def test_real_shallow_preflight_no_native(self):
        # A local synthetic one-child commit with exact preview only. No
        # network fetch, push, source/host child or actual workflow execution.
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);origin=root/'origin'
            sp.run(['git','clone','--quiet','--no-hardlinks',str(REPO),str(origin)],check=True)
            def o(*a):return sp.check_output(['git','-C',str(origin),*a],timeout=120,stderr=sp.DEVNULL)
            o('checkout','-q','--detach',g.FREEZE)
            path=origin/g.NEW;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(self.preview)
            o('add',g.NEW);tree=o('write-tree').decode().strip()
            # The actual GitHub API commits have no terminal LF in the raw
            # message. Construct precisely that canonical disposable object.
            raw=(f'tree {tree}\nparent {g.FREEZE}\nauthor Offline Test <offline@example.invalid> 1760000000 +0000\n'
                 f'committer Offline Test <offline@example.invalid> 1760000000 +0000\n\n'+g.MESSAGE).encode()
            head=sp.check_output(['git','-C',str(origin),'hash-object','-t','commit','-w','--stdin'],input=raw,timeout=120).decode().strip()
            self.assertEqual(o('cat-file','commit',head),raw)
            self.assertEqual(o('show','-s','--format=%B',head),(g.MESSAGE+'\n').encode())
            for depth,want in ((1024,True),(512,False)):
                shallow=root/str(depth)
                # A named local ref only inside the disposable fixture.
                o('branch','-f','offline-fixture',head)
                sp.run(['git','clone','-q','--depth='+str(depth),'--branch','offline-fixture',origin.as_uri(),str(shallow)],check=True)
                passed=True
                for label,cap,args,expected in self.c['plan'][3:]:
                    x=sp.run([head if a=='$GITHUB_SHA' else a for a in args],cwd=shallow,stdout=sp.PIPE,stderr=sp.PIPE,timeout=cap)
                    if expected=='@WORKFLOW_MODE':ok=re.fullmatch(rb'100644 blob [a-f0-9]{40}\t'+re.escape(g.NEW.encode())+rb'\n',x.stdout) is not None
                    else:ok=x.stdout==(head+'\n' if expected=='$GITHUB_SHA\n' else expected).encode()
                    if x.returncode!=0 or not ok or x.stderr:passed=False;break
                self.assertEqual(passed,want,depth)
if __name__=='__main__':unittest.main()
