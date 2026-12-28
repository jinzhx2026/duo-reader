"""Actual source stage tests; no fabricated Swift execution."""
import sys,tempfile,unittest
from pathlib import Path
import prepare as p
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
class Tests(unittest.TestCase):
 def test_exact_full_index(self):
  a,b=p.source(REPO,REF)
  self.assertEqual((p.sha(a),p.sha(b)),(p.OLD,p.NEW))
  for raw in (a,b):
   self.assertEqual([line for line in raw.decode().splitlines() if line.startswith('import ')],['import Foundation','import SQLite3'])
 def test_disjoint_stage_and_hashes(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve();out=root/'source'
   self.assertEqual(p.prepare(REPO,REF,out),p.facts())
   self.assertEqual({x.name for x in out.iterdir()},{'SQLite3','legacy','candidate'})
   self.assertEqual(p.sha((out/'legacy/PassageIndex.swift').read_bytes()),p.OLD)
   self.assertEqual(p.sha((out/'candidate/PassageIndex.swift').read_bytes()),p.NEW)
   for n in ('legacy','candidate'):
    self.assertEqual(p.sha((out/n/'PositionDomainCheck.swift').read_bytes()),p.INPUTS['PositionDomainCheck.swift'])
   for n in ('module.modulemap','shim.h'):
    self.assertEqual(p.sha((out/'SQLite3'/n).read_bytes()),p.INPUTS[n])
   with self.assertRaises(ValueError):p.prepare(REPO,REF,out)
 def test_no_fixture_substitution(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t).resolve()
   for n in p.INPUTS:(root/n).write_bytes((p.HERE/n).read_bytes())
   (root/'shim.h').write_text('wrong')
   prev=p.HERE;p.HERE=root
   try:
    with self.assertRaises(ValueError):p.prepare(REPO,REF,root/'source')
    self.assertFalse((root/'source').exists())
   finally:p.HERE=prev
if __name__=='__main__':unittest.main()
