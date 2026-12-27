"""Exact observer-only candidate and reversible source test; never runs UI."""
import hashlib,pathlib,subprocess as sp,sys,tempfile,unittest
R=pathlib.Path(sys.argv.pop(1)).resolve();H=pathlib.Path(__file__).resolve().parent;P='DuoReader/ClosingJacket.swift'
B='6c8e95807781a5d35fe876f9aede4f5ba95b4f781c62d817973162157c4960d7';POST='dfd7dda70406c6af86e1821cf5cf02f8284029be26197be8b4838a9dd7aa1d13';PATCH='a86eda9b455839051e8162c5559e325d57a64d57c776c2418c257d11acbf81c5'
def sha(x):return hashlib.sha256(x).hexdigest()
class Tests(unittest.TestCase):
 def test_exact_forward_reverse(self):
  prior=(R/'ci/b10-closing-quiet-draft/closing-quiet.patch').read_bytes();patch=(H/'cover-audit.patch').read_bytes()
  self.assertEqual(sha(prior),'aa2b43b2c666d03442f687854adddaecc07312e0398b50267bb38d82783875ad');self.assertEqual(sha(patch),PATCH)
  with tempfile.TemporaryDirectory() as t:
   root=pathlib.Path(t);path=root/P;path.parent.mkdir();raw=(R/P).read_bytes();path.write_bytes(raw)
   self.assertEqual(sha(raw),'9717458bb842db7ceaeb6740cf5224a173c7ce6a2925898149601793d2839abb')
   def apply(data,*args):sp.run(['git','apply',*args,'-'],cwd=root,input=data,check=True)
   apply(prior);base=path.read_bytes();self.assertEqual(sha(base),B);apply(patch,'--check');apply(patch)
   candidate=path.read_bytes();self.assertEqual(sha(candidate),POST);s=candidate.decode()
   self.assertEqual(s.count('guard ArchiveAudit.enabled, ProcessInfo.processInfo.arguments.contains("-b10CoverAudit")'),1)
   for phase in ('start','static','motion','blend','seated'):self.assertEqual(s.count(f'audit("{phase}")'),1)
   self.assertLess(s.index('audit("seated")'),s.index('onSeated()'))
   apply(patch,'--reverse');self.assertEqual(path.read_bytes(),base);apply(prior,'--reverse');self.assertEqual(path.read_bytes(),raw)
if __name__=='__main__':unittest.main()
