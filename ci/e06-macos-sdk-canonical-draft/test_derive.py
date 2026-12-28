import ast,unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from derive import derive,official_sdk_identity,ANCHOR
class Tests(unittest.TestCase):
 def layout(self,root,n):
    dev=root/'Approved'; sdk=dev/'Platforms/MacOSX.platform/Developer/SDKs'
    real=sdk/n;real.mkdir(parents=True)
    other=sdk/('MacOSX.sdk' if n=='MacOSX27.3.sdk' else 'MacOSX27.3.sdk')
    other.symlink_to(real.name)
    # Execute unchanged original sdk_valid and developer_valid definitions,
    # replacing only approved Developer constants in this synthetic filesystem.
    raw=(Path(__file__).resolve().parents[2]/'ci/f02-f03-host-execution-v2-draft/invoke.py').read_bytes()
    assert sha256(raw).hexdigest()=='e0733a86f1a8a7193b7414498ef437070516815c46db439960c95cefd739a03d'
    defs=[node for node in ast.parse(raw).body if isinstance(node,ast.FunctionDef) and node.name in ('developer_valid','sdk_valid')]
    assert len(defs)==2
    ns=dict(DEVELOPER=str(dev),DEVELOPER_RC=str(dev),SDK_SUFFIX='/Platforms/MacOSX.platform/Developer/SDKs/MacOSX27.3.sdk')
    exec(compile(ast.Module(body=defs,type_ignores=[]),'<pinned-predicates>','exec'),ns)
    return SimpleNamespace(**ns),dev,sdk,real,other
 def test_actual_old_literal_and_both_physical_modes(self):
    for n in ('MacOSX.sdk','MacOSX27.3.sdk'):
      with TemporaryDirectory() as d:
        v,dev,sdk,_,_=self.layout(Path(d).resolve(),n)
        self.assertTrue(official_sdk_identity(v,str(sdk/'MacOSX27.3.sdk'),str(dev)))
        self.assertFalse(official_sdk_identity(v,str(sdk/'MacOSX.sdk'),str(dev)))
 def test_reject_chain_wrong_sibling_and_escape(self):
    with TemporaryDirectory() as d:
        root=Path(d).resolve();v,dev,sdk,real,alias=self.layout(root,'MacOSX.sdk')
        cand=str(alias);alias.unlink()
        ind=sdk/'indirect';ind.symlink_to(real)
        alias.symlink_to(ind); self.assertFalse(official_sdk_identity(v,cand,str(dev)))
        wrong=sdk/'MacOSX27.2.sdk';wrong.mkdir()
        alias.unlink();alias.symlink_to(wrong);self.assertFalse(official_sdk_identity(v,cand,str(dev)))
        foreign=root/'MacOSX27.3.sdk';foreign.mkdir()
        alias.unlink();alias.symlink_to(foreign);self.assertFalse(official_sdk_identity(v,cand,str(dev)))
 def test_guard_and_commands_unchanged(self):
    old=(Path(__file__).resolve().parents[2]/'ci/e06-e01-retained-host-draft/run.py').read_bytes();new=derive(old)
    compile(new,'<exact-transformed-source>','exec')
    for line in old.decode().splitlines():
        if ANCHOR not in line:self.assertIn(line,new.decode().splitlines())
    with self.assertRaises(ValueError):derive(old+b' ')
if __name__=='__main__':unittest.main()
