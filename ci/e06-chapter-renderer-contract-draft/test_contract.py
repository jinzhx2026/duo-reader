"""Exact actual E06 source facts and independent separator counterexample."""
import hashlib,importlib.util,os,subprocess as sp,sys,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1)).resolve()
RUN='ci/e06-chapter-37-compile-draft/run.py'
ACT='592a42b1e43df7a76d8719ca80c83fb01a46afed';TREE='15765318c43ee7e649f429164eea6f748da28b3a'
PRODUCT={
 'DuoReader/PersonalShelf.swift':'07e4a1a14886eef10530fd3a55aa1d1faba287a242fdf038b7f57200bab4b2f8',
 'DuoReader/ChapterSnapshotProvenance.swift':'8726f42a9b9b771f98666673e3a1638a0979a214f9efb880967deb5ad9220983',
 'DuoReader/ShelfView.swift':'1c8fb9ea5d63ea7a702bafbbd38866579618d8de9e4b6c0d3a384ff5717b9cb8',
 'DuoReader/HingeBookWindow.swift':'8770c001807f378f4c3aa0506c2f7a612a46d8e9a63dde2e637dbda2ea7d301b',
 'DuoReader/ContinuousReader.swift':'b457289f3fe1c0f7e5afcbaac1e07c77eab3c0512ba16db127d4952dd72c6757',
 'DuoReader/ChapterLab.swift':'c388769e61358a501456d453834b46059b061091bc3476ee16262a89d761be6d',
 'DuoReader/ChapterPagination.swift':'f82f59bf496d5a72b4cf2913f09fc04c2b684fa4a9342ac1a9dd378a7b7e42bc',
 'DuoReader/SpreadReader.swift':'14046b24fbcd0c716b7aa4d2153794264bc651f52a9d88bce7163b3f40c33cde'}
HELP='ci/e06-chapter-exact-identity-draft/ChapterSuggestions.swift'
PRESENT='ci/chapter-suggestions-utf16-boundaries-draft/ChapterSuggestionPresentation.swift'
PINS={RUN:'baa3ff10ca47b8f828773287efc5c8559be0c5065e8f87fe7330fd387ba3024c',HELP:'c49ed4d936732165563b6626e86f25c4b23e0f68139a5d2213753316b17be054',PRESENT:'555f32e4ee340c90933e6146c8f86c7acd7f596667a041bdd1a33f4b8e860db8'}
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(REPO),*a],timeout=120)
class Tests(unittest.TestCase):
 def test_exact_actual_reader_evidence_gap(self):
  ref=git('rev-parse','HEAD').decode().strip();self.assertEqual(git('rev-parse',ACT+'^{tree}').decode().strip(),TREE);git('merge-base','--is-ancestor',ACT,ref)
  for p,h in PINS.items():
   raw=(REPO/p).read_bytes();self.assertEqual(sha(raw),h);self.assertEqual(raw,git('show',ref+':'+p));self.assertEqual(raw,git('show',ACT+':'+p))
  spec=importlib.util.spec_from_file_location('e06_actual',REPO/RUN);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  cwd=Path.cwd();os.chdir(REPO)
  try:
   _,_,_,o,_,fm,_,_,_,_=m.load(REPO,ref);_,final=o.reconstruct(REPO,ref)
  finally:os.chdir(cwd)
  self.assertEqual(m.mapsha(fm),'c0bf450514700006fe9cddfbcd65bfe47892ad376084c9fa8196b51a14e40d66')
  data={}
  for p,h in PRODUCT.items():
   b=final[p] if p in final else git('show',ref+':'+p);self.assertEqual(sha(b),h);data[p]=b.decode()
  shelf=data['DuoReader/PersonalShelf.swift'];body=shelf.split('struct VolumeText: View {')[1].split('private struct JacketThumbnail')[0]
  for anchor in ('Text(paragraphs[i])','GeometryReader { proxy in','ParagraphFrames.self','readerScene == .active','isStill, closing || annotation != nil || lamp != nil || showReadingSettings || settingsAnchor != nil','source.paragraphs[i].prefix(240)','Task.sleep(for: .milliseconds(1400))','if phase == .interacting { requestedParagraph = nil }','requestedParagraph = target','PaperMargin(id: "owned-tools"','position = anchor'):
   self.assertIn(anchor,body)
  self.assertIn('shown.height >= min(em, rect.height)',shelf)
  self.assertEqual(shelf.count('chapterAvailability('),1);self.assertNotIn('chapterAvailability(',body)
  self.assertNotIn('Text.LayoutKey',body);self.assertNotIn('ChapterSuggestionPresentation',body)
  bridge=data['DuoReader/ChapterSnapshotProvenance.swift'];self.assertIn('case needsVerifiedDisplay(Chapter)',bridge);self.assertNotIn('case ready',bridge)
  parent=data['DuoReader/ShelfView.swift'];self.assertIn('VolumeText(close:',parent);self.assertIn('ClosingJacket(book: book)',parent);self.assertIn('opening ?? opened',parent)
  lab=data['DuoReader/ChapterLab.swift'];self.assertTrue(lab.startswith('#if targetEnvironment(simulator)'));self.assertIn('.onChange(of: visible, initial: true)',lab)
  present=(REPO/PRESENT).read_text();self.assertIn('final.lowerBound <= oldLast + 1',present);self.assertIn('work.arrival == .forwardLanding',present)
  helper=(REPO/HELP).read_text();self.assertIn('if c.isNewline',helper)
 def test_structural_separator_is_not_observed_source(self):
  # Independent illustrative coordinate projection only; no renderer inference.
  a='灯塔。';b='e\u0301。'
  units=lambda s:len(s.encode('utf-16-le'))//2
  left=set(range(units(a)));separator=units(a);right=set(range(separator+1,separator+1+units(b)))
  self.assertEqual((len(left),len(right)),(3,3))
  self.assertFalse(separator in left|right)
  self.assertFalse(min(right)<=max(left)+1) # existing pure adjacency rejects
  # Future structural adjacency can explicitly recognize separator alone;
  # this is a design vector, not an implementation/positive reading claim.
  gap=set(range(max(left)+1,min(right)))
  self.assertEqual(gap,{separator})
  self.assertNotEqual(set(range(max(left)-1,min(right))),{separator})
  self.assertEqual((left|right)&{separator},set())
if __name__=='__main__':unittest.main()
