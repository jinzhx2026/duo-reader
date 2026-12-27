"""Exact source-only old stale input projection and reversible two-path guard."""
import json,re,sys,unittest
from pathlib import Path
import check as c
REPO=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
class Tests(unittest.TestCase):
 def test_exact_A08_postimage_guard_and_reversal(self):
  result,before,after=c.check(REPO,REF);self.assertEqual(result['newMap'],'6f8647cf4ad379b1f4bc4baecfbe1a7f763b82f8259e30781fc0c4e644aa990a')
  self.assertEqual(set(result['hostInputs']),{'DuoReader/LibraryTexts.swift','DuoReader/ReadingRecord.swift','DuoReader/ReadingWindow.swift','DuoReader/ReaderLayout.swift'})
  old=before[c.READER].decode();new=after[c.READER].decode()
  self.assertIn('let previous = passage?.annotation?.quote',old);self.assertIn('let selected = tappedQuote ?? previous ?? passage?.original ?? book.pages[index]',old)
  self.assertIn('let prior = record.notes[index]',new);self.assertIn('sourceUnavailable: source.sourceUnavailable',new)
  self.assertIn('quote = saved\n            sourceUnavailable = !Self.isLiteral(saved, in: page)',new)
  self.assertIn('result.evidenceTerms = prior.evidenceTerms',new)
  self.assertIn('prior?.quote.utf8.elementsEqual(quote.utf8) == true',new)
  self.assertIn('page[start...].utf8.starts(with: quote.utf8)',new)
  self.assertIn('end == page.endIndex || page.indices.contains(end)',new)
  self.assertEqual(old.split('private func returnToShelf()')[1],new.split('private func returnToShelf()')[1])
  n0=before[c.NOTE].decode();n1=after[c.NOTE].decode()
  self.assertIn('sourceUnavailable: Bool = false',n1)
  self.assertIn('if sourceUnavailable {\n                        Text("原句已无法核验。',n1)
  self.assertIn('Button(lines[index]) { passage = lines[index]; sourceUnavailable = false }',n1)
  # No changed save/cancel/deletion semantics, no other editor users change.
  self.assertEqual(n0.split('                    Button {\n                        withAnimation(reduced')[1],n1.split('                    Button {\n                        withAnimation(reduced')[1])
 def test_actual_curated_wrong_page_and_admitted_legacy_storage_projection(self):
  raw=c.git(REPO,'show',REF+':DuoReader/LibraryTexts.swift').decode()
  books=raw.split('static let harbor = LibraryText(',1)[1].split('static let ',1)[0]
  pages=re.findall(r'"([^"\n]+\\n\\n[^"\n]+)"',books)
  self.assertGreaterEqual(len(pages),3);pages=[p.replace('\\n','\n') for p in pages]
  foreign='雾港的最后一班渡船刚走，栈桥上只剩下替人看行李的老陈。'
  first='雾从港口漫进来的时候，灯塔的光一圈一圈扫过水面。'
  full='信封上是她自己的字。收信的地址却是一座早已停用的灯塔。'
  self.assertNotIn(foreign.encode(),pages[0].encode());self.assertIn(foreign.encode(),pages[1].encode())
  self.assertIn(first.encode(),pages[0].encode());self.assertIn(full.encode(),pages[0].encode())
  record=c.git(REPO,'show',REF+':DuoReader/ReadingRecord.swift').decode()
  self.assertIn('record.annotations = record.annotations?.filter { $0.key >= 0 && $0.key < count }',record)
  old_store={'page':0,'bookmarks':[],'annotations':{'0':{'text':'我的旧笔记','important':True,'quote':foreign,'subject':'渡船'}}}
  # This is synthetic projection of the admitted legacy record shape, not a
  # Swift execution or an actual user's defaults. The Swift fixture actually
  # exercises save/load/annotation using released source on a future host.
  admitted=json.loads(json.dumps(old_store));self.assertEqual(admitted['annotations']['0']['quote'],foreign)
  self.assertEqual(admitted['annotations']['0']['text'],'我的旧笔记')
  swift=(c.HERE/'StaleCuratedNoteTests.swift').read_text()
  for x in ('value.save(key: key, store: store)','ReadingRecord.load(key: key','source.sourceUnavailable','edited.notes[0]?.quote.utf8.elementsEqual(foreign.utf8)','relinked.notes[0]?.quote.utf8.elementsEqual(full.utf8)'):
   self.assertIn(x,swift)
if __name__=='__main__':unittest.main()
