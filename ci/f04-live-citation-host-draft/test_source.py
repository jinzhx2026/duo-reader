"""Exact source-only detached worker and fixture contract. No Swift execution."""
import sys,tempfile,unittest,subprocess as sp
from pathlib import Path
import prepare as p
REPO=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
 def test_exact_old_new_actual_worker_and_support(self):
  with tempfile.TemporaryDirectory() as t:
   out=Path(t).resolve()/'extract';self.assertEqual(p.stage(REPO,out),p.GENERATED)
   self.assertEqual({str(f.relative_to(out)) for f in out.rglob('*') if f.is_file()},set(p.GENERATED))
   old=(out/'old/CitationWorker.swift').read_text();new=(out/'new/CitationWorker.swift').read_text()
   self.assertEqual(old.split('    static func worker(')[0],new.split('    static func worker(')[0])
   for text in (old,new):
    self.assertIn('Task.detached(priority: .userInitiated)',text);self.assertIn('eligible(record, storedKey: source.key, current: current)',text)
    self.assertIn('await withTaskCancellationHandler(operation: { await work.value }, onCancel: { work.cancel() })',text)
    self.assertNotIn('CollectionStore',text);self.assertNotIn('UserDefaults',text);self.assertNotIn('@MainActor',text)
   self.assertNotIn('snapshot.matchesFile',old);self.assertEqual(new.count('snapshot.matchesFile(source.file)'),1)
   snap=(out/'common/VolumeSnapshot.swift').read_text()
   self.assertIn('let bytes = try Data(contentsOf: url)',snap);self.assertIn('guard digest == source.digest',snap);self.assertIn('ImportedBook.openSnapshot(bytes, named: url)',snap)
   self.assertIn('var hash = SHA256()',snap);self.assertIn('handle.read(upToCount: 262144)',snap)
   self.assertIn('!Task.isCancelled',snap);self.assertIn('hash.finalize()',snap)
   parser=(out/'common/SyntheticParser.swift').read_text();self.assertNotIn('Data(contentsOf:',parser)
   self.assertIn('try observe?(bytes, url)',parser);self.assertIn('String(data: bytes',parser)
   f=(out/'common/F04Checks.swift').read_text()
   for tok in ('late == healthy','late == [b]','requested == [a]','requested.isEmpty','restored == healthy','cancelled.isEmpty','withUnsafeCurrentTask','before-open corruption','changed.count == raw[0].count','trace.read() == sources.map','F04_EXACT_LEGACY_WORKER_STALE_CITATION_OBSERVED','F04_EXACT_WORKER_LATE_CITATION_RECHECK_OK'):
    self.assertIn(tok,f)
   self.assertNotIn('UserDefaults',f)
   with self.assertRaises(ValueError):p.stage(REPO,out)
 def test_exact_worker_body_no_rewrite(self):
  raw=p.exact(REPO,p.CIT,p.ACT,p.PRE).decode();out=p.extract(raw.encode()).decode()
  a='        let work = Task.detached';b='        let result = await withTaskCancellationHandler'
  self.assertEqual(raw.split(a)[1].split(b)[0],out.split(a)[1].split(b)[0])
  with self.assertRaises(ValueError):p.extract(raw.replace(a,'        let work = notDetached').encode())
if __name__=='__main__':unittest.main()
