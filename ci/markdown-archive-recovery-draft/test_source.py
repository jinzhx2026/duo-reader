import hashlib,sys,tempfile,unittest
from pathlib import Path
import check
REPO=Path(sys.argv.pop(1))
class Tests(unittest.TestCase):
 def test_actual_dormant_patch(self):
  m,source=check.audit(REPO)
  self.assertEqual(m['before'],'df860a7193aa1f0600af23b8c66232fa9e6ee1640a1c30cbaf936391fe84da50')
  self.assertEqual(m['after'],'ec02d3f23a3a4314a08a4af5296517461f83dfdc8fb8cbc084f3cddd174cdc13')
  self.assertEqual(m['extracts']['MarkdownPreview.swift'],'e6a23928eae7da1772e00381217f61f98760534fe173d3d3c5e3aeed4ac6fd20')
  old,new,_,_=check.derive(REPO)
  self.assertEqual(new.replace(check.HELPER,'',1).replace(check.INSERT,'',1),old[check.STORE])
  snippet=new.split('@discardableResult func recover(_ ids:',1)[1].split('func purge(',1)[0]
  self.assertLess(snippet.index('MarkdownRecoveryAdmission.check'),snippet.index('guard change({ $0.recover(ids) })'))
  self.assertIn('MarkdownArchive.read(url(book), digest: digest)',snippet)
  self.assertNotIn('removeItem',snippet);self.assertNotIn('copyItem',snippet)
  self.assertIn('guard file.lowercased().hasSuffix(".md") else { return }',source['MarkdownRecoveryAdmission.swift'].decode())
  self.assertIn('MarkdownPreview.prepare(bytes, mode: .source)',source['MarkdownRecoveryAdmission.swift'].decode())
 def test_concrete_old_branch_counterexample(self):
  old,new,_,_=check.derive(REPO)
  block=old[check.STORE].split('if let entry = index.bin.first(where: { $0.id == id }) {',1)[1].split('let fallback',1)[0]
  self.assertIn('else if url.pathExtension == "md"',block);self.assertNotIn('archived.pathExtension',block)
  old_restore=old[check.STORE].split('@discardableResult func recover(_ ids:',1)[1].split('func purge(',1)[0]
  self.assertIn('fileExists',old_restore);self.assertNotIn('MarkdownArchive.read',old_restore)
  # Real synthetic files reproduce contradictory digest; this is a projection
  # of the old gate, not execution of Swift/CollectionStore.
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);original=b'# Alpha\r\nliteral <script>\n';changed=b'# Omega\r\n.literal<script>\n';self.assertEqual(len(original),len(changed))
   digest=hashlib.sha256(original).hexdigest();archived=root/(digest+'.md');incoming=root/'incoming.txt'
   archived.write_bytes(changed);incoming.write_bytes(original)
   self.assertTrue(archived.exists());self.assertEqual(hashlib.sha256(incoming.read_bytes()).hexdigest(),digest)
   self.assertNotEqual(hashlib.sha256(archived.read_bytes()).hexdigest(),digest)
   self.assertNotEqual(incoming.suffix,'.md')
   self.assertEqual(archived.read_bytes(),changed);self.assertEqual(incoming.read_bytes(),original)
 def test_staged_ownership_and_matching_bad_bytes(self):
  old,new,_,_=check.derive(REPO)
  a='if let entry = index.bin.first(where: { $0.id == id }) {'
  z='let fallback'
  original=old[check.STORE].split(a,1)[1].split(z,1)[0]
  self.assertEqual(new.split(a,1)[1].split(z,1)[0],original)
  self.assertIn('if recover([id])',original)
  self.assertIn('try? FileManager.default.removeItem(at: url)',original.split('if recover([id])',1)[1])
  self.assertIn('if url.pathExtension == "md", error is MarkdownPreview.Failure || error is MarkdownArchive.Failure',new)
  for raw in (bytes([0xc0,0xaf]),bytes([65,0,66])):
   with tempfile.TemporaryDirectory() as d:
    digest=hashlib.sha256(raw).hexdigest();archive=Path(d)/(digest+'.md');archive.write_bytes(raw)
    same=archive.read_bytes();self.assertEqual(hashlib.sha256(same).hexdigest(),digest)
    try:decoded=same.decode('utf-8','strict')
    except UnicodeDecodeError:decoded=None
    self.assertTrue(decoded is None or chr(0) in decoded)
    self.assertEqual(archive.read_bytes(),raw)
 def test_no_existing_format_scope_change(self):
  old,new,_,_=check.derive(REPO);self.assertEqual(new.replace(check.HELPER,'',1).replace(check.INSERT,'',1),old[check.STORE])
  self.assertIn('collection.receiveFromShelfFiles(urls)',old['DuoReader/LibraryView.swift'])
  self.assertIn('allowLocalMarkdown: Bool = false',old['Config/Inbox.swift'])
  self.assertIn('item.file == item.id + ".txt" || item.file == item.id + ".epub"',new)
  self.assertIn('Text(verbatim: literal)',old[check.VOLUME]);self.assertIn('Text(verbatim: rows[i].text)',old[check.VOLUME])
if __name__=='__main__':unittest.main()
