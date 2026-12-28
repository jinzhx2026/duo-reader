from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,main
from adapter import _status_sdk_alias,render
class Tests(TestCase):
 def layout(self,root,physical_leaf):
    physical=root/'Selected_Release_Candidate'; lexical=root/'Selected'; lexical.symlink_to(physical)
    platform=Path("Platforms/iPhoneSimulator.platform/Developer/SDKs")
    sdk=physical/platform; leaf=sdk/physical_leaf;leaf.mkdir(parents=True)
    peer=sdk/("iPhoneSimulator27.3.sdk" if physical_leaf=="iPhoneSimulator.sdk" else "iPhoneSimulator.sdk")
    peer.symlink_to(leaf.name)
    return lexical,physical,sdk,leaf,peer,platform
 def test_both_official_physical_forms(self):
    for name in ("iPhoneSimulator.sdk","iPhoneSimulator27.3.sdk"):
        with self.subTest(name=name), TemporaryDirectory() as d:
            l,p,s,a,b,rel=self.layout(Path(d).resolve(),name)
            for chosen in (a,b,l/rel/a.name,l/rel/b.name):
                self.assertTrue(_status_sdk_alias(l,p,str(chosen)))
 def test_nonofficial_escape_and_chain(self):
    with TemporaryDirectory() as d:
        root=Path(d).resolve();l,p,s,a,b,_=self.layout(root,"iPhoneSimulator27.3.sdk")
        wrong=s/"iPhoneSimulator27.2.sdk"; wrong.mkdir()
        self.assertFalse(_status_sdk_alias(l,p,str(wrong)))
        self.assertFalse(_status_sdk_alias(l,p,str(s/".."/"SDKs"/a.name)))
        indirect=s/"indirect";indirect.symlink_to(a)
        b.unlink();b.symlink_to(indirect)
        self.assertFalse(_status_sdk_alias(l,p,str(a)))
        b.unlink();b.symlink_to(wrong)
        self.assertFalse(_status_sdk_alias(l,p,str(b)))
        foreign=root/"iPhoneSimulator.sdk";foreign.mkdir()
        b.unlink();b.symlink_to(foreign)
        self.assertFalse(_status_sdk_alias(l,p,str(b)))
 def test_sdk_platform_parent_must_be_physical(self):
    with TemporaryDirectory() as d:
        root=Path(d).resolve();l,p,s,a,b,_=self.layout(root,"iPhoneSimulator27.3.sdk")
        moved=root/"other-SDKs";s.rename(moved);s.symlink_to(moved)
        self.assertFalse(_status_sdk_alias(l,p,str(b)))
 def test_render_exact_preserves_xcode_version(self):
    raw=(Path(__file__).resolve().parents[2]/"ci/duo-cover-signed-build-draft/build.py").read_bytes()
    target=render(raw)
    compile(target,"<pinned-builder>","exec")
    for old in (b'Xcode 27.3\\nBuild version 27C47',b'call("sdk-version")[0].strip()==b"27.3"',b'_mark(_family(label))'):
        self.assertIn(old,target)
    with self.assertRaises(ValueError): render(raw+b' ')
if __name__=='__main__': main()
