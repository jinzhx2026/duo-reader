"""Actual isolated five-path source audit plus fail-closed metadata negatives."""
import shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import check as c
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
class Tests(unittest.TestCase):
 def test_exact_five_path_reconstruction_and_reversal(self):
  m=c.check(REPO,REF)
  self.assertEqual(set(m['post']),c.PRODUCTS)
  self.assertEqual(m['patchSHA'],'6e2bc57ed97dde33e5692880201ea1a0f3a4096158eb39802e5d76eb54383ac3')
  self.assertFalse(m['formalMerge']);self.assertFalse(m['actualFoldBranchAccepted'])
 def test_manifest_and_patch_drift(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t);shutil.copyfile(c.HERE/'manifest.json',p/'manifest.json');shutil.copyfile(c.HERE/c.PATCH,p/c.PATCH)
   for name in ('manifest.json',c.PATCH):
    f=p/name;b=f.read_bytes();f.write_bytes(b+b'\n')
    with self.subTest(name=name),self.assertRaises(RuntimeError):c.read_manifest(p)
    f.write_bytes(b)
   # A four-path subset is deliberately rejected even if it happened to compile.
   raw=(p/c.PATCH).read_bytes();i=raw.index(b'diff --git a/DuoReader/LeafReveal.swift');j=raw.index(b'diff --git ',i+1)
   (p/c.PATCH).write_bytes(raw[:i]+raw[j:])
   with self.assertRaises(RuntimeError):c.read_manifest(p)
 def test_wrong_ref(self):
  with self.assertRaises((RuntimeError,sp.CalledProcessError)):c.check(REPO,'0'*40)
if __name__=='__main__':unittest.main()
