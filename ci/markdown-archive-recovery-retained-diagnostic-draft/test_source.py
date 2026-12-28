"""Fixed diagnostic categories only; fake direct command outputs, no actual Apple."""
import contextlib,io,sys,types,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1))
v=types.ModuleType('derive');exec(compile(Path(__file__).with_name('derive.py').read_bytes(),'derive.py','exec'),v.__dict__)
class FPath:
    def __init__(self,s):self.s=str(s)
    def __truediv__(self,p):return FPath(self.s+'/'+p)
    def __str__(self):return self.s
    def __eq__(self,o):return isinstance(o,FPath) and self.s==o.s
    @property
    def parent(self):return FPath(self.s.rsplit('/',1)[0])
    def exists(self):return False
    def mkdir(self,mode):pass
    def resolve(self,strict=True):return self
    def is_file(self):return True
    def is_symlink(self):return False
    def stat(self):return types.SimpleNamespace(st_nlink=1)
def module(raw):
    m=types.ModuleType('diagnostic');exec(compile(raw,'execute.py','exec'),m.__dict__);return m
def run(raw,fault=None):
    m=module(raw);calls=[];checks=[]
    m.platform=types.SimpleNamespace(system=lambda:'Darwin',machine=lambda:'arm64')
    m.time=types.SimpleNamespace(monotonic=lambda:0.0)
    m.Path=FPath
    def verify(_):
        checks.append(1)
        if fault=='source-after' and len(checks)==3:raise ValueError('do not print raw source')
    m.verify=verify
    def bounded(args,seconds,cwd,env):
        i=len(calls);calls.append((list(args),seconds,str(cwd),dict(env)))
        outputs=[b'Xcode 27.3\nBuild version 27C47\n', (m.DEVELOPER+m.SDK_SUFFIX+'\n').encode(),
                 b'27.3\n',b'Apple Swift version sample\nTarget: arm64-apple-macosx27.3\n',
                 b'',b'arm64\n',b'MARKDOWN_ARCHIVE_RECOVERY_ADMISSION_ONLY_OK\n']
        if fault=='sdk-path' and i==1:return types.SimpleNamespace(returncode=0,stdout=b'not actual SDK /private/raw',stderr=b'')
        if fault=='compile-result' and i==4:return types.SimpleNamespace(returncode=17,stdout=b'sensitive raw',stderr=b'sensitive raw')
        if fault=='compile-bounded' and i==4:raise TimeoutError('sensitive raw')
        if fault=='fixture-output' and i==6:return types.SimpleNamespace(returncode=0,stdout=b'wrong /private/raw',stderr=b'')
        return types.SimpleNamespace(returncode=0,stdout=outputs[i],stderr=b'')
    m.bounded=bounded;out=io.StringIO()
    with contextlib.redirect_stdout(out):
        try:m.host(FPath('/isolated/source'),FPath('/isolated/host'),600);passed=True
        except Exception:passed=False
    return passed,out.getvalue(),calls,checks
class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=v.source(REPO);cls.new=v.derive(cls.old)
    def test_exact_old_and_new_source(self):
        self.assertEqual(v.sha(self.new),'4fc0f76c5d0f8c0dc11d9febfc2cf60b6f57a58ae20e203286018b6e52e36be5')
        self.assertEqual(self.new.decode().replace(v.NEW_HOST,v.BASE_HOST,1).replace(v.NEW_MAIN,v.OLD_MAIN,1).encode(),self.old)
        self.assertIn(b"MARKDOWN RETAINED HOST ENTRY RESERVE BLOCKED",self.new)
        with self.assertRaises(ValueError):v.derive(self.old+b'\n')
    def test_exact_positive_command_sequence_and_output(self):
        a=run(self.old);b=run(self.new)
        self.assertEqual(a,b);self.assertTrue(b[0])
        self.assertEqual(b[1],'MARKDOWN ARCHIVE RECOVERY APPLE FIXTURE OBSERVED\n')
        self.assertEqual([x[1] for x in b[2]],[30,30,30,30,120,20,30])
        self.assertEqual(len(b[3]),3)
    def test_fixed_negative_category_no_raw_or_later_command(self):
        examples={'sdk-path':('SDK_PATH CHECK',2),
                  'compile-result':('COMPILE COMMAND_RESULT',5),
                  'compile-bounded':('COMPILE BOUNDED_COMMAND',5),
                  'fixture-output':('FIXTURE CHECK',7),
                  'source-after':('SOURCE_AFTER_FIXTURE CHECK',7)}
        for fault,(category,count) in examples.items():
            with self.subTest(fault=fault):
                a=run(self.old,fault);b=run(self.new,fault)
                self.assertFalse(a[0]);self.assertFalse(b[0])
                self.assertEqual(a[2:],b[2:]);self.assertEqual(len(b[2]),count)
                self.assertEqual(a[1],'')
                self.assertEqual(b[1],'MARKDOWN RETAINED HOST '+category+' BLOCKED\n')
                self.assertNotIn('raw',b[1])
if __name__=='__main__':unittest.main()
