import ast
from pathlib import Path
import re
import unittest
from outward import report

class Tests(unittest.TestCase):
    def test_valid(self):
        for status in ('signed-build-complete', 'blocked'):
            for seconds, bucket in ((0,0),(59,0),(60,1),(3599,59),(3600,60)):
                self.assertEqual(report(status,seconds),
                    f'DUO_P0_SIGNED_LOCAL_ONLY {status} {bucket}m\n'.encode())
    def test_malformed_and_hostile_values(self):
        class Poison:
            def __str__(self): raise AssertionError('coercion')
            def __eq__(self,other): raise AssertionError('comparison')
        expected = b'DUO_P0_SIGNED_LOCAL_ONLY blocked unmeasured\n'
        for status, seconds in (
            (None,0), (False,0), (b'blocked',0), (Poison(),0),
            ('signed-build-complete\n::error::oops',0), ('x'*200_000,0),
            ('/bin/sh',1), ('$(touch /tmp/should-not-write)',1),
            ('::set-output name=x::secret',1), ('GITHUB_ENV',1),
            ('blocked', '/private/worker.log'), ('blocked', '\u0000'),
            ('blocked', True), ('blocked', 1.0), ('blocked', float('nan')),
            ('blocked', 3601), ('blocked', 10**100), ('blocked', -1),
            ('blocked', Poison()),
        ):
            self.assertEqual(report(status,seconds),expected)
    def test_pure_module_capabilities(self):
        tree = ast.parse(Path(__file__).with_name('outward.py').read_bytes())
        self.assertFalse(any(isinstance(n,(ast.Import,ast.ImportFrom,ast.With)) for n in ast.walk(tree)))
        calls = [ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)]
        self.assertLessEqual(set(calls), {'type','len','tuple','range','str','str(i).encode'})
        pattern = rb'DUO_P0_SIGNED_LOCAL_ONLY (?:signed-build-complete|blocked) (?:[0-9]+m|unmeasured)\n'
        self.assertTrue(re.fullmatch(pattern,report('blocked',0)))
        self.assertTrue(re.fullmatch(pattern,report('/etc/passwd','GITHUB_OUTPUT')))

if __name__ == '__main__':
    unittest.main()
