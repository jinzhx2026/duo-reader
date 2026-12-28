"""New no-clamp executor integration checks, mocked Apple/direct child only."""
import contextlib,io,sys,types,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1));HERE=Path(__file__).resolve().parent
v=types.ModuleType('successor');exec(compile((HERE/'derive.py').read_bytes(),'derive.py','exec'),v.__dict__)
ADMISSION=(HERE/'admission.py').read_bytes()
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
    m=types.ModuleType('runner');m.__file__='/isolated/execute.py'
    exec(compile(raw,'execute.py','exec'),m.__dict__);return m
def observe(f):
    o=io.StringIO()
    with contextlib.redirect_stdout(o):
        try:f();ok=True
        except Exception:ok=False
    return ok,o.getvalue()
def host_run(raw,use_caps=True,verify_delay=None):
    m=module(raw);clock=[0.0];calls=[];checks=[]
    m.platform=types.SimpleNamespace(system=lambda:'Darwin',machine=lambda:'arm64')
    m.time=types.SimpleNamespace(monotonic=lambda:clock[0]);m.Path=FPath
    def verify(_):
        checks.append(1)
        if verify_delay and len(checks)==verify_delay[0]:clock[0]+=verify_delay[1]
    m.verify=verify
    def bounded(args,seconds,cwd,env):
        i=len(calls);calls.append((list(args),seconds,str(cwd),dict(env)))
        outputs=[b'Xcode 27.3\nBuild version 27C47\n',(m.DEVELOPER+m.SDK_SUFFIX+'\n').encode(),b'27.3\n',
                 b'Apple Swift version test\nTarget: arm64-apple-macosx27.3\n',b'',b'arm64\n',
                 b'MARKDOWN_ARCHIVE_RECOVERY_ADMISSION_ONLY_OK\n']
        if use_caps:clock[0]+=seconds
        return types.SimpleNamespace(returncode=0,stdout=outputs[i],stderr=b'')
    m.bounded=bounded
    return (*observe(lambda:m.host(FPath('/isolated/source'),FPath('/isolated/host'),600)),calls,checks)
def source_run(raw,remaining,extra=0):
    m=module(raw);clock=[600-remaining];calls=[];checks=[]
    m.time=types.SimpleNamespace(monotonic=lambda:clock[0])
    def bounded(args,seconds,cwd,env):
        calls.append((list(args),seconds));clock[0]+=seconds
        return types.SimpleNamespace(returncode=0,stdout=b'',stderr=b'')
    def verify(_):checks.append(1);clock[0]+=extra
    m.bounded=bounded;m.verify=verify
    return (*observe(lambda:m.source_outer(FPath('/isolated/repo'),FPath('/isolated/source'),600)),calls,checks)
class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pre=v.initial(REPO);cls.new=v.transform(cls.pre,ADMISSION)
    def test_exact_derived_source_and_unchanged_collector(self):
        self.assertEqual(v.sha(self.new),'7a61e5a3a6f965fa708d9384ddd0189512590a45bc2cf385d6adae3830ba7b31')
        a=self.pre.decode();b=self.new.decode()
        self.assertEqual(a[a.index('def stop_direct('):a.index('def host(')],b[b.index('def stop_direct('):b.index('def host(')])
        self.assertNotIn('min(cap,remaining-5)',b)
        with self.assertRaises(ValueError):v.transform(self.pre,ADMISSION+b'\n')
    def test_exact_positive_commands_and_original_caps(self):
        a=host_run(self.pre,use_caps=False)
        b=host_run(self.new,use_caps=True)
        self.assertEqual(a,b);self.assertTrue(b[0])
        self.assertEqual([x[1] for x in b[2]],[30,30,30,30,120,20,30])
        self.assertEqual(b[1],'MARKDOWN ARCHIVE RECOVERY APPLE FIXTURE OBSERVED\n')
    def test_insufficient_remaining_blocks_before_fixture_no_clamp(self):
        result=host_run(self.new,verify_delay=(2,66))
        self.assertFalse(result[0]);self.assertEqual(len(result[2]),6)
        self.assertEqual(result[1],'MARKDOWN RETAINED HOST FIXTURE RESERVE BLOCKED\n')
    def test_final_post_verify_deadline_prevents_false_success(self):
        result=host_run(self.new,verify_delay=(3,71))
        self.assertFalse(result[0]);self.assertEqual(len(result[2]),7)
        self.assertEqual(result[1],'MARKDOWN RETAINED HOST FINAL_DEADLINE CHECK BLOCKED\n')
    def test_source_wrapper_full_cap_and_post_verify_host_admission(self):
        bad=source_run(self.new,434.9)
        self.assertFalse(bad[0]);self.assertEqual(bad[2],[])
        self.assertEqual(bad[1],'MARKDOWN RETAINED SOURCE ENTRY RESERVE BLOCKED\n')
        late=source_run(self.new,435,16)
        self.assertFalse(late[0]);self.assertEqual([x[1] for x in late[2]],[60])
        self.assertEqual(late[1],'MARKDOWN RETAINED EXACT SOURCE VERIFIED\nMARKDOWN RETAINED SOURCE HOST_ENTRY RESERVE BLOCKED\n')
        good=source_run(self.new,435,10)
        self.assertTrue(good[0]);self.assertEqual([x[1] for x in good[2]],[60])
        self.assertEqual(good[1],'MARKDOWN RETAINED EXACT SOURCE VERIFIED\n')
if __name__=='__main__':unittest.main()
