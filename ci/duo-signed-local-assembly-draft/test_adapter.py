from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from adapter import render,_status_sdk_alias
class Tests(unittest.TestCase):
 def test_source(self):
    p=Path("builder.txt"); raw=p.read_bytes()
    run=render(raw); compile(run,"<offline-source>","exec")
    self.assertIn(b'_status_sdk_alias(DEV,dev,sdk)',run)
    with self.assertRaises(ValueError): render(raw+b' ')
    self.assertEqual(p.read_bytes(),raw)
 def test_alias(self):
    with TemporaryDirectory() as temp:
        t=Path(temp); physical=t/'physical'; lexical=t/'alias'; lexical.symlink_to(physical)
        sdk=physical/'Platforms/iPhoneSimulator.platform/Developer/SDKs'
        exact=sdk/'iPhoneSimulator27.3.sdk'; exact.mkdir(parents=True)
        alias=sdk/'iPhoneSimulator.sdk'; alias.symlink_to(exact.name)
        self.assertTrue(_status_sdk_alias(lexical,physical,str(alias)))
        self.assertTrue(_status_sdk_alias(lexical,physical,str(lexical/alias.relative_to(physical))))
        self.assertTrue(_status_sdk_alias(lexical,physical,str(exact)))
        wrong=sdk/'other.sdk'; wrong.symlink_to(exact)
        self.assertFalse(_status_sdk_alias(lexical,physical,str(wrong)))
        alias.unlink(); alias.symlink_to(wrong)
        self.assertFalse(_status_sdk_alias(lexical,physical,str(alias)))
        foreign=t/'foreign'; foreign.mkdir()
        alias.unlink(); alias.symlink_to(foreign)
        self.assertFalse(_status_sdk_alias(lexical,physical,str(alias)))
if __name__=='__main__': unittest.main()
