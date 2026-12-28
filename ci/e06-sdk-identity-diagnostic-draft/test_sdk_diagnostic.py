"""Pure SDK classification; no Apple process or filesystem mutation."""
import hashlib,io,types,unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
import sdk_diagnostic as d

ROOT=Path.cwd().resolve()
def load_gate(raw):
    assert hashlib.sha256(raw).hexdigest()==d.SDK_SHA
    v=types.ModuleType('exact_sdk_gate')
    exec(compile(raw,d.SDK_GATE,'exec'),v.__dict__)
    return v

class Tests(unittest.TestCase):
    def test_actual_pinned_gate_classification(self):
        v=self.v
        for dev in (v.DEVELOPER,v.DEVELOPER_RC):
            p=Path(dev+v.SDK_SUFFIX)
            for target,isdir,category,ok in [
                (p,True,'EXPECTED_VERSIONED',True),
                (p.with_name('MacOSX.sdk'),True,'UNVERSIONED_SIBLING',False),
                (p.with_name('MacOSX27.2.sdk'),True,'OTHER_SDK_SIBLING',False),
                (Path('/other/SDKs/MacOSX27.3.sdk'),True,'OUTSIDE_EXPECTED_SDK_DIRECTORY',False),
                (p,False,'EXPECTED_VERSIONED',False),
            ]:
                with patch.object(Path,'resolve',return_value=target),patch.object(Path,'is_dir',return_value=isdir):
                    r=d.classify(v,str(p),dev)
                    self.assertEqual(r,dict(developer=True,literal=True,directory=isdir,canonical=category,old_gate=ok))
                    self.assertEqual(r['old_gate'],v.sdk_valid(str(p),dev) and target==p and isdir)
    def test_wrong_literal_never_inspected(self):
        v=self.v
        for sdk,dev in [(v.DEVELOPER+v.SDK_SUFFIX,v.DEVELOPER_RC),(v.DEVELOPER+'/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.2.sdk',v.DEVELOPER),('/other/sdk','/other/developer')]:
            with patch.object(Path,'resolve',side_effect=AssertionError('unexpected resolution')):
                r=d.classify(v,sdk,dev)
                self.assertFalse(r['literal']);self.assertIsNone(r['directory']);self.assertEqual(r['canonical'],'NOT_INSPECTED');self.assertFalse(r['old_gate'])
    def test_exception_and_fixed_markers(self):
        v=self.v;p=v.DEVELOPER+v.SDK_SUFFIX
        for exc in (OSError('PRIVATE'),RuntimeError('PRIVATE'),ValueError('PRIVATE')):
            with patch.object(Path,'resolve',side_effect=exc):
                r=d.classify(v,p,v.DEVELOPER)
                self.assertEqual(r['canonical'],'EXCEPTION');self.assertFalse(r['old_gate'])
                out=io.StringIO()
                with redirect_stdout(out):d.report(r)
                self.assertEqual(out.getvalue(),'SDK_IDENTITY DEVELOPER TRUE\nSDK_IDENTITY LITERAL TRUE\nSDK_IDENTITY DIRECTORY UNAVAILABLE\nSDK_IDENTITY OLD_GATE FALSE\nSDK_IDENTITY CANONICAL EXCEPTION\n')
if __name__=='__main__':
    Tests.v=load_gate((ROOT/d.SDK_GATE).read_bytes())
    unittest.main()
