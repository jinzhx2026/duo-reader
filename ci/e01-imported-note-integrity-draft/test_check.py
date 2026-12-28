"""Exact ordered source-only controls; no actual Swift/UI claim."""
import os,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));import check as c
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.cwd=Path.cwd();os.chdir(REPO);cls.before,cls.after,cls.host,cls.digest=c.reconstruct(REPO,REF)
 @classmethod
 def tearDownClass(cls):os.chdir(cls.cwd)
 def test_deterministic_preexisting_source_projection(self):
  shelf=self.before[c.SHELF].decode();record=self.before[c.RECORD].decode()
  self.assertIn('passage: paragraphs[i], lines: []',shelf)
  self.assertIn('let note = ReadingAnnotation(text: text, important: important, quote: quote, subject: terms.first)',shelf)
  self.assertIn('record.notes[index] == nil && exact && annotation.quote.utf8.elementsEqual(quote.utf8)',shelf)
  self.assertIn('$0.quote.utf8.elementsEqual(value.quote.utf8) ? $0.capturedRevision : nil',record)
  # Old fixture projection: stored old quote != the actual supplied paragraph,
  # ordinary save passed the latter and old captured revision cannot carry over.
  old='旧原句。';current='当前完整段落。';self.assertNotEqual(old.encode(),current.encode())
 def test_exact_personal_only_scope(self):
  shelf=self.after[c.SHELF].decode();record=self.after[c.RECORD].decode();note=self.after[c.NOTE].decode()
  self.assertIn('sourceUnavailable: source.sourceUnavailable',shelf)
  self.assertIn('source.preservePersonal, let old',shelf)
  self.assertIn('quote.utf8.elementsEqual(old.quote.utf8)',shelf)
  self.assertIn('preservePersonal = true',shelf)
  self.assertIn('sourceUnavailable = !CuratedNoteQuote.isLiteral(prior.quote, in: current)',shelf)
  a=record.split('    mutating func editImportedPersonalNote',1)[1].split('    mutating func toggleBookmark',1)[0]
  for value in ('quote: prior.quote, subject: prior.subject','updated.evidenceTerms = prior.evidenceTerms','updated.capturedRevision = prior.capturedRevision'):
   self.assertIn(value,a)
  for value in ('prior.important == expected.important','prior.text.utf8.elementsEqual(expected.text.utf8)','prior.quote.utf8.elementsEqual(expected.quote.utf8)','sameOptional(prior.subject, expected.subject)','sameTerms(prior.evidenceTerms, expected.evidenceTerms)','sameOptional(prior.capturedRevision, expected.capturedRevision)','left.count == right.count && zip(left, right).allSatisfy'):
   self.assertIn(value,a)
  self.assertNotIn('prior == expected',a)
  for value in ('remember(','visit(','save(','record.page','extracts ='):
   self.assertNotIn(value,a)
  self.assertIn('lines.isEmpty ? "原句已无法核验。保存会保留原记录。"',note)
  old=self.before[c.SHELF].decode();self.assertEqual(old.count('snapshot?.capture(i, key: volume.storageKey, quote: quote'),shelf.count('snapshot?.capture(i, key: volume.storageKey, quote: quote'))
  self.assertEqual(set(self.host),{'ReadingRecord.swift','CuratedNoteQuote.swift','ImportedNoteSource.swift','ImportedNoteIntegrityChecks.swift','ReadingWindow.swift','ReaderLayout.swift','LibraryTexts.swift'})
 def test_exact_drift_negatives(self):
  patch=(c.HERE/'imported-note-integrity.patch').read_bytes();helper=(c.HERE/'ImportedNoteSource.swift').read_bytes()
  for b,p,h in ((dict(self.before,**{c.SHELF:self.before[c.SHELF]+b'\n'}),patch,helper),(self.before,patch+b'\n',helper),(self.before,patch,helper+b'\n')):
   with self.assertRaises(ValueError):c.transform(b,p,h)
if __name__=='__main__':unittest.main()
