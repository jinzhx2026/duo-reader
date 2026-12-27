"""Actual E06 source reconstruction/inverse and no-source-range diagnostic gates."""
import hashlib,os,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import prepare as p
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 def test_exact_source_and_no_product_semantic_change(self):
  ref=p.git(REPO,'rev-parse','HEAD').decode().strip()
  with tempfile.TemporaryDirectory() as t:
   out=Path(t)/'stage';m=p.prepare(REPO,ref,out)
   self.assertEqual({str(x.relative_to(out)) for x in out.rglob('*') if x.is_file()},{p.SHELF,p.HELP,'manifest.json'})
   self.assertEqual(p.sha((out/p.SHELF).read_bytes()),m['diagnostic'][p.SHELF]);self.assertEqual(p.sha((out/p.HELP).read_bytes()),p.PROBE_SHA)
   body=(out/p.SHELF).read_text()
   for anchor in p.AFTER:self.assertEqual(body.count(anchor),1)
   self.assertIn('source.capture(i, key: volume.storageKey',body)
   self.assertIn('Task.sleep(for: .milliseconds(1400))',body)
   self.assertIn('accessibilityIdentifier("owned-ink-\\(i)")',body)
   self.assertNotIn('ChapterSuggestionPresentation',body)
   self.assertIn('chapterAvailability(at paragraph:',body)
   with self.assertRaises(ValueError):p.prepare(REPO,ref,out)
  self.assertNotIn(p.HELP,p.git(REPO,'ls-tree','--name-only','-r',ref).decode().splitlines())
 def test_diagnostic_only_exact_fixture_and_observation(self):
  s=(p.HERE/'E06R1LayoutProbe.swift').read_text()
  self.assertTrue(s.startswith('#if targetEnvironment(simulator)'))
  self.assertIn(p.FIXTURE,s);self.assertIn('count == 7',s);self.assertIn('u.uuidString.lowercased() == value',s)
  self.assertIn('Text(value)',s);self.assertIn('original.customAttribute',s)
  self.assertIn('Text.LayoutKey.self',s);self.assertIn('proxy[anchored.origin]',s);self.assertIn('layout.isTruncated',s)
  self.assertIn('line.typographicBounds.rect',s);self.assertIn('run.typographicBounds.rect',s)
  self.assertIn('run[E06R1ParagraphTag.self]',s);self.assertIn('seen.insert(id).inserted',s)
  self.assertIn('.allowsHitTesting(false)',s);self.assertIn('.accessibilityHidden(true)',s)
  self.assertIn('onChange(of: value, initial: true)',s);self.assertIn('onDisappear',s)
  self.assertEqual(s.count('data.write(to: file'),1);self.assertIn('.withoutOverwriting',s)
  for blocked in ('characterIndices','NSRange(','sourceRange','ChapterSuggestion','UserDefaults','ReadingRecord','FoundationModels','URLSession','TextRenderer','scrollTo(','print('):
   self.assertNotIn(blocked,s)
  self.assertIn('maxEvents = 96',s);self.assertIn('maxReportBytes = 2 << 20',s)
 def test_source_rejects_wrong_preimage(self):
  with self.assertRaises(ValueError):p.transform(b'not exact')
if __name__=='__main__':unittest.main()
