"""Disposable metadata-only fixtures; no originals or private evidence."""
import os,sys,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from stable_timing import load_owner,inspect
ROOT=Path(sys.argv.pop(1)).resolve();sys.path[:0]=[str(ROOT/'ci'),str(ROOT/'ci/duo-files-d09')]
from test_sample_table import make_fixture
class Tests(unittest.TestCase):
 def test_actual_path_swap_between_native_parser_reads(self):
  owner=load_owner(ROOT);verify=owner.original.verify
  for wrapper in (False,True):
   with self.subTest(wrapper=wrapper),TemporaryDirectory() as d:
    p=Path(d)/'03-turn76.mp4';other=Path(d)/'replacement.mp4'
    make_fixture(p,[0,.25,.5],codec=b'avc1');make_fixture(other,[0,.25,.75],codec=b'avc1')
    first=owner.original.read(p);second=owner.original.read(other)
    self.assertEqual(tuple(first[k] for k in ('count','timescale','codec')),tuple(second[k] for k in ('count','timescale','codec')))
    self.assertNotEqual(first['compositionPTS'],second['compositionPTS'])
    def swap(path,*a,**kw):
     os.replace(other,path)
     return verify(path,*a,**kw)
    with patch.object(owner.original,'verify',side_effect=swap):
     result=inspect(owner,p,[0,.25,.75],True) if wrapper else owner.inspect(p,[0,.25,.75],True)
    self.assertEqual(result,'original-changed-or-unreadable' if wrapper else 'timing-match-only')
 def test_original_unchanged_categories(self):
  owner=load_owner(ROOT)
  for pts,decoded,stop,want in (([0,.25,.5],[0,.25,.5],True,'timing-match-only'),([0,.25,.25],[0,.25],True,'duplicate-original-presentation'),([0,.25,.5],[0,.5],True,'decoder-count-mismatch'),([0,.25,.5],[0,.25,.5],None,'capture-stop-unconfirmed')):
   with self.subTest(want=want),TemporaryDirectory() as d:
    p=Path(d)/'03-turn76.mp4';make_fixture(p,pts,codec=b'avc1');before=p.read_bytes(),p.stat().st_mtime_ns
    self.assertEqual(inspect(owner,p,decoded,stop),want);self.assertEqual((p.read_bytes(),p.stat().st_mtime_ns),before)
 def test_missing_symlink_and_wrong_name(self):
  owner=load_owner(ROOT)
  with TemporaryDirectory() as d:
   p=Path(d)/'03-turn76.mp4';self.assertEqual(inspect(owner,p,[],True),'original-unreadable');other=p.with_name('other.mp4');make_fixture(other,[0,.25],codec=b'avc1');p.symlink_to(other)
   self.assertEqual(inspect(owner,p,[0,.25],True),'original-unreadable');self.assertEqual(inspect(owner,other,[],True),'member-not-allowed')
if __name__=='__main__':unittest.main()
