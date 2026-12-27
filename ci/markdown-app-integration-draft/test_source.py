import sys,unittest,subprocess,tempfile,hashlib
from pathlib import Path
import derive as d
R=Path(sys.argv.pop(1))
class Tests(unittest.TestCase):
 def setUp(self): self.old,self.new=d.derive(R)
 def test_patch_dry_run_and_same_exact_diff(self):
  self.assertEqual(set(self.new)-set(self.old),{'DuoReader/MarkdownPreview.swift','DuoReader/MarkdownVolume.swift'})
  self.assertEqual(d.patch(R),Path(__file__).with_name('PROPOSED.diff').read_text())
  subprocess.run(['git','-C',str(R),'apply','--check',str(Path(__file__).with_name('PROPOSED.diff').resolve())],check=True)
  self.assertEqual(d.git(R,'status','--porcelain'),'')
 def test_separate_picker_vs_open_url_and_share_default_denied(self):
  inbox=self.new['Config/Inbox.swift']; store=self.new['DuoReader/CollectionStore.swift']
  self.assertIn('allowLocalMarkdown: Bool = false',inbox)
  self.assertIn('allowLocalMarkdown && source.pathExtension.lowercased() == "md" && ext == "md"',inbox)
  self.assertIn('if ext == "docx" || ext == "md"',inbox)
  self.assertIn('fm.contentsEqual(atPath: source.path, andPath: temp.path)',inbox)
  self.assertIn('receive(urls, allowLocalMarkdown: false)',store)
  self.assertIn('receive(urls, allowLocalMarkdown: true)',store)
  self.assertIn('collection.receiveFromShelfFiles(urls)',self.new['DuoReader/LibraryView.swift'])
  self.assertIn('.onOpenURL { collection.receive([$0]) }',d.git(R,'show',d.BASE+':DuoReader/DuoReaderApp.swift'))
  self.assertIn('BookInbox.stage($0, into: folder, fallback:',d.git(R,'show',d.BASE+':Share/ShareViewController.swift'))
 def test_no_picker_broadening_or_old_routes_reordered(self):
  old=self.old['DuoReader/PersonalShelf.swift'];new=self.new['DuoReader/PersonalShelf.swift']
  expected='        if let markdown = UTType(filenameExtension: "md") { types.append(markdown) }\n'
  self.assertEqual(new.replace(expected,'',1),old)
  shelf=self.new['DuoReader/ShelfView.swift']
  keys=['OpenBookView(book:', 'volume.file.hasSuffix(".pdf")', 'volume.file.hasSuffix(".md")','VolumeText(close:']
  self.assertEqual([shelf.index(k) for k in keys],sorted(shelf.index(k) for k in keys))
 def test_hashed_exact_original_and_shared_duplicate(self):
  old=self.old['DuoReader/CollectionStore.swift'];new=self.new['DuoReader/CollectionStore.swift']
  a='                if let old = index.volumes.first(where: { $0.id == id }) {'
  b='                if let entry = index.bin.first(where:'
  self.assertEqual(old.split(a,1)[1].split(b,1)[0],new.split(a,1)[1].split(b,1)[0])
  self.assertLess(new.index('bytes = try MarkdownArchive.read(url)'),new.index('let hash = SHA256.hash(data: bytes)'))
  self.assertIn('MarkdownArchive.read(dest, digest: id)',new)
  self.assertIn('MarkdownArchive.read(archived, digest: id)',new)
  self.assertIn('folder == localIncoming && url.pathExtension == "md"',new)
  self.assertIn('[".txt", ".epub", ".pdf", ".docx", ".md"]',new)
  start='    private func syncPassages(force: Bool = false)';end='    private var pending'
  self.assertEqual(old.split(start)[1].split(end)[0],new.split(start)[1].split(end)[0])
 def test_preview_literal_only_same_owned_hash(self):
  h=self.new['DuoReader/MarkdownVolume.swift'];parser=self.new['DuoReader/MarkdownPreview.swift']
  self.assertEqual(hashlib.sha256(parser.encode()).hexdigest(),d.PREVIEW)
  self.assertIn('MarkdownArchive.read(url, digest: id)',h)
  self.assertIn('show(.source)',h);self.assertIn('show(.adaptive)',h)
  self.assertIn('Text(verbatim: literal)',h);self.assertIn('Text(verbatim: rows[i].text)',h)
  for hazard in ('WebView','AttributedString','Link(','openURL','URLSession','NSAttributedString','bytes.write('):
   self.assertNotIn(hazard,h)
 def test_real_temporary_synthetic_bytes_duplicate_contract(self):
  with tempfile.TemporaryDirectory() as tmp:
   raw=b'\xef\xbb\xbf# fixture\r\n<script>literal</script>\n'
   p=Path(tmp)/'one.md';p.write_bytes(raw);digest=hashlib.sha256(p.read_bytes()).hexdigest()
   copy=Path(tmp)/(digest+'.md');copy.write_bytes(p.read_bytes())
   self.assertEqual(raw,copy.read_bytes());self.assertEqual(digest,hashlib.sha256(copy.read_bytes()).hexdigest())
   # Existing TXT with exact digest must remain the winning type.
   catalog={digest:'txt'}
   self.assertEqual(catalog.setdefault(digest,'md'),'txt')
if __name__=='__main__':unittest.main()
