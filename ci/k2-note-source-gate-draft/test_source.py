"""Exact source/path replay and synthetic digest projection; no Swift/UI."""
import hashlib,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE='5508b603a82156958db140ddde0efa89d529bfd6';TREE='03299abe0e18d6fff28a16682e0c8ab70f306d09'
FORMAL='DuoReader/StarAtlas.swift';OLD='692f39746d0020579e37537b833c1c35ea4478bb5d2cd36cc0acb68368393d13';POST='7b954d87559ad970d74b08f39203c05996019b7226b0cddab10eb648120dacda'
PINS={'DuoReader/AtlasTopicCheck.swift':'e7775ca897a87beaea5c40e6de28a2de2b777fe6ba688fc69d1784f3dbb5ba06','DuoReader/AtlasBookDirectory.swift':'fe96957efa2f8a9d60bf0b54a40f4117357b1174b0b7c9ff7b431c523b7abefc','DuoReader/LibraryView.swift':'34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1','DuoReader/PersonalShelf.swift':'baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89','DuoReader/KnowledgeMap.swift':'ad7b7358975323ad6112708fa11fbe97949d771b8bdad82bba44912d4732dfa1','DuoReader/ReadingRecord.swift':'40c79d5555da9e434909d1d8bac2b9c154ac77b8a302c0487e07d2e133402061','DuoReader/CitationReview.swift':'11c9cfb6dff53c16a62981b03a648d1997d56fea3b4ffb11705efc0a861b918c'}
def sha(b):return hashlib.sha256(b).hexdigest()
def git(r,*a):return sp.check_output(['git','--no-replace-objects','-C',str(r),*a],timeout=120)
def source(p):return git(REPO,'show',BASE+':'+p).decode()
def section(s,a,b):return s.split(a,1)[1].split(b,1)[0]
def old_note(s):return section(s,'ForEach(graph.notes) { hit in','private var excerpts:')
class Tests(unittest.TestCase):
 def test_exact_single_path_reversible_and_guard_boundary(self):
  self.assertEqual(git(REPO,'rev-parse',BASE+'^{tree}').decode().strip(),TREE)
  for p,h in PINS.items(): self.assertEqual(sha(git(REPO,'show',BASE+':'+p)),h)
  before=source(FORMAL);self.assertEqual(sha(before.encode()),OLD)
  with tempfile.TemporaryDirectory() as t:
   repo=Path(t)/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(REPO),str(repo)],check=True);git(repo,'checkout','-q','--detach',BASE)
   patch=str(HERE/'notes-source.patch');git(repo,'apply','--check',patch);git(repo,'apply',patch)
   self.assertEqual(git(repo,'diff','--name-only').decode().splitlines(),[FORMAL]);after=(repo/FORMAL).read_text();self.assertEqual(sha(after.encode()),POST)
   self.assertNotIn('checkedTopic',old_note(before));self.assertIn('personal(hit, compact: false)\n                        Divider()\n                        checkedTopic(quote, [hit]) {',old_note(after))
   self.assertIn('checkedTopic(quote, [hit]) {\n                            sourceTitle(hit)\n                            Text(quote).font(.callout).foregroundStyle(palette.silver).lineLimit(3)\n                            actions(hit, quote)\n                        }',old_note(after))
   self.assertEqual(before.split('ForEach(graph.notes) { hit in')[0],after.split('ForEach(graph.notes) { hit in')[0]);self.assertEqual(before.split('private var excerpts:')[1],after.split('private var excerpts:')[1])
   git(repo,'apply','-R',patch);self.assertEqual(git(repo,'status','--porcelain'),b'')
 def test_exact_existing_guard_chain_and_fixed_companion_passthrough(self):
  s=source(FORMAL);g=section(s,'@ViewBuilder private func checkedTopic','private var header:')
  self.assertIn('if let citationStore, hits.contains(where: { $0.address.book.hasPrefix("owned.") })',g)
  self.assertIn('AtlasTopicCheck(store: citationStore, sources: sources, hits: hits, topic: name,',g);self.assertIn('} else {\n            content()\n        }',g)
  topic=source('DuoReader/AtlasTopicCheck.swift')
  for t in ('ProgressView("正在核对主题出处")','else if accepted {\n                content()','Text("此处暂无可核对的原文").accessibilityIdentifier("topic-unavailable")','let volume = request.volumes.first(where: { $0.storageKey == id.book })','let rows = await AtlasSourceCheck.load(volume, in: store)','row.sentence.utf8.elementsEqual(source.text.pages[slot].utf8)','note.capturedRevision == row.revision','note.quote.utf8.elementsEqual(row.sentence.utf8)','ReadingRecord.load(key: id.book, count: Int.max, store: .standard).notes[id.page] == note','store.index.volumes == request.volumes'):
   self.assertIn(t,topic)
  book=source('DuoReader/AtlasBookDirectory.swift')
  for t in ('store.index.volumes.contains(volume)','let opened = try? VolumeSnapshot.open(source)','CitationReview.eligible(record, storedKey: source.key, current: snapshot)','record.seen','excerpt.dwellRevision == source.revision','excerpt.capturedRevision == source.revision','UserDefaults.standard.data(forKey: source.key) == data'):self.assertIn(t,book)
  self.assertIn('guard digest == source.digest else { throw ImportedBook.Failure.invalid }',source('DuoReader/PersonalShelf.swift'))
  self.assertIn('current.paragraphs[i].utf8.elementsEqual(quote.utf8)',source('DuoReader/CitationReview.swift'))
 def test_deterministic_equal_length_replacement_removal_and_restore_projection(self):
  # Synthetic projection of above verified source guard chain, not Swift execution.
  original='木船绕过浅滩，驶向灯塔。'.encode();changed='木船绕过浅滩，驶向灯台。'.encode()
  self.assertEqual(len(original),len(changed));digest=sha(original);note='我自己的笔记';revision='import-1:'+digest
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/(digest+'.txt');p.write_bytes(original)
   def render(available=True,current_rev=revision,current_quote=original):
    old=dict(note=note,quote=original,source=True,edit=True)
    valid=available and p.exists() and sha(p.read_bytes())==digest and current_rev==revision and current_quote==original
    new=dict(note=note,quote=original if valid else None,source=valid,edit=valid)
    return old,new
   self.assertEqual(render()[0],render()[1])
   p.write_bytes(changed);old,new=render();self.assertNotEqual(old,new);self.assertEqual(new,dict(note=note,quote=None,source=False,edit=False));self.assertEqual(p.read_bytes(),changed)
   p.unlink();self.assertEqual(render()[1],new);p.write_bytes(original);self.assertEqual(render()[0],render()[1]);self.assertEqual(render(available=False)[1],new);self.assertEqual(render(current_rev='legacy')[1],new);self.assertEqual(render(current_quote=changed)[1],new)
if __name__=='__main__':unittest.main()
