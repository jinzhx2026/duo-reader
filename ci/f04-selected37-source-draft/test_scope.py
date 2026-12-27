"""Exact actual source composition and old native binding observation only."""
import importlib.util,sys,tempfile,unittest
from pathlib import Path
import scope as s
REPO=Path(sys.argv.pop(1)).resolve()
class T(unittest.TestCase):
 def test_exact_selected37_and_reversal(self):
  with tempfile.TemporaryDirectory() as t:
   out=Path(t).resolve()/'prepared';report=s.prepare(REPO,out)
   self.assertEqual(report['selected37Map'],s.NEW_MAP);self.assertEqual(report['fullMap'],s.NEW_FULL);self.assertEqual(len(report['sourceSHA256']),131)
   self.assertEqual(s.sha((out/s.CIT).read_bytes()),s.POST);self.assertEqual(report['extractedWorkerSHA256'],'0caaf96606627de7e4dd73e33fa9dd088a07b43d93c403172a7529a9e3aa15a4')
   self.assertEqual({str(p.relative_to(out)) for p in out.rglob('*') if p.is_file()},set(report['sourceSHA256']))
 def test_historical_native_decision_and_interruption_do_not_include_new_worker(self):
  path=REPO/'ci/f04-native-35-draft/prepare.py';self.assertEqual(s.sha(path.read_bytes()),'63c9a9816c3d9e5ed0533602d5c364b442b16f0b43061eb4e7ff485cf2ad8b19')
  spec=importlib.util.spec_from_file_location('old_f04_native',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  rows,manifest=m.render(REPO,s.git(REPO,'rev-parse','HEAD').decode().strip())
  self.assertEqual(len(rows),134);self.assertEqual(s.sha(rows[s.CIT]),s.PRE);self.assertNotIn(s.CIT,manifest['combined35']);self.assertNotIn(s.CIT,manifest['diagnosticDelta'])
  # Interrupted runner begins with exact same old source, only transforms XCTest.
  p=REPO/'ci/f04-interrupted-runner-draft/prepare.py';spec=importlib.util.spec_from_file_location('old_f04_interrupt',p);n=importlib.util.module_from_spec(spec);spec.loader.exec_module(n)
  self.assertEqual(n.SOURCE,'ci/f04-native-35-draft/prepare.py');self.assertEqual(n.SOURCE_SHA,s.sha(path.read_bytes()))
  self.assertEqual(s.sha(n.transform(rows[n.TEST])),n.POST);self.assertEqual(s.sha(rows[s.CIT]),s.PRE)
 def test_only_exact_reviewed_sources(self):
  m=s.module(REPO,s.SCOPE,s.SCOPE_SHA);raw=(REPO/s.CIT).read_bytes();patch=(REPO/s.PATCH).read_bytes()
  self.assertEqual(s.sha(raw),s.PRE);self.assertEqual(s.sha(m.apply(raw,patch,s.CIT)),s.POST)
  with self.assertRaises(ValueError):m.apply(raw.replace(b'let matches = proposals(books)',b'let matches = []'),patch,s.CIT)
if __name__=='__main__':unittest.main()
