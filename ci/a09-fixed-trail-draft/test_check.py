"""Exact source-only reconstruction and actual Foundation host fixture."""
import hashlib,json,os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
import check as c
ROOT=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.m,cls.initial,cls.final,cls.fixture=c.load(ROOT,REF)
 def test_exact_actual_map_and_narrow_caption(self):
  m=self.m;n=m['product'];self.assertEqual(len(self.final),36);self.assertEqual({p:c.sha(b) for p,b in self.final.items()},m['newMap'])
  self.assertEqual({p for p in m['newMap'] if m['newMap'][p]!=m['previousMap'][p]},{n})
  source=self.final[n];self.assertIn(b'let marks = annotations.filter { $0.key >= 0 && $0.key <= page && $0.value.important }.count',source)
  self.assertIn(b'if sideBySide && !second && !compact {',source);self.assertIn(b'if available.size.height > 90 {',source)
  self.assertIn(b'CTFrameDraw(chapter.frame(i), cg)',source)
  self.assertNotIn(c.OLD_COUNT.encode(),source);self.assertNotIn(c.OLD_LABEL.encode(),source)
  self.assertIn(c.extract(source,m).rstrip('\n').encode(),self.fixture)
  self.assertIn(b'record == before && record.seen.isEmpty && record.page == 0',self.fixture)
 def test_old_counterexample_and_explicit_position_projection(self):
  # Exact extracted arithmetic/selection model only; actual Swift host
  # below remains an independent explicit gate, and native layout separate.
  note={-1:True,0:False,1:True,2:False,3:True,99:True}
  def old(page):return sum(i<=page for i in note)
  def current(page,total,marks):
   if total<=0 or not 0<=page<total:return ''
   return f'阅读位置 {100*(page+1)//total}%   ·   至此重点 {sum(0<=i<=page and x for i,x in marks.items())} 处'
  self.assertEqual(old(2),4)
  self.assertEqual(current(0,4,note),'阅读位置 25%   ·   至此重点 0 处')
  self.assertEqual(current(2,4,note),'阅读位置 75%   ·   至此重点 1 处')
  self.assertEqual(current(3,4,note),'阅读位置 100%   ·   至此重点 2 处')
  self.assertEqual(current(0,0,note),'')
  self.assertEqual(current(-1,4,note),'')
  self.assertEqual(current(4,4,note),'')
  # Valid old record with one ordinary note alone already contradicts
  # A09 important-note count; invalid keys are a separate robustness check.
  self.assertEqual(current(0,4,{0:False}),'阅读位置 25%   ·   至此重点 0 处')
 def test_wrong_source_and_layout_delta_rejected(self):
  m=self.m;source=self.final[m['product']];formal=c.git(ROOT,'show',REF+':'+m['product'])
  patch=c.reviewed(ROOT,REF,c.DIR+'/'+c.PATCH,m['patchSHA'])
  old=formal
  post=c.patch_image(old,patch,m['product'])
  with self.assertRaises(RuntimeError):c.extract(source.replace(b'$0.value.important',b'true',1),m)
  for bad in (post.replace(b'available.size.height > 90',b'available.size.height > 40',1),post.replace(b'CTFrameDraw(chapter.frame(i), cg)',b'/* changed */',1),post.replace(c.NEW_LABEL.encode(),c.OLD_LABEL.encode(),1)):
   with self.assertRaises(RuntimeError):c.transform_check(old,bad,m)
  with self.assertRaises(RuntimeError):c.load(ROOT,REF[:8])
 def test_actual_source_audit_and_cli_output(self):
  m=self.m
  a={p:c.reviewed(ROOT,REF,p,h) for p,h in m['formalAudit'].items()}
  src=self.final[m['product']]
  args=(src,self.final['DuoReader/ContinuousReader.swift'],self.final['DuoReader/PersonalShelf.swift'],a['DuoReader/ShelfView.swift'],a['DuoReader/PDFVolume.swift'])
  c.audit(*args)
  with self.assertRaises(RuntimeError):c.audit(src,args[1].replace(b'citation: nil, annotations: [:]',b'citation: nil, annotations: record.notes',1),*args[2:])
  with tempfile.TemporaryDirectory() as folder:
   out=Path(folder)/'generated'
   cp=sp.run([sys.executable,'-I','-B',str(ROOT/c.DIR/'check.py'),'--repo',str(ROOT),'--ref',REF,'--out',str(out)],check=True,text=True,capture_output=True,timeout=180)
   self.assertIn('A09_FIXED_TRAIL_SOURCE_ONLY_OK',cp.stdout);self.assertEqual((out/'A09FixedTrailProbe.swift').read_bytes(),self.fixture)
   for n in c.SUPPORT:self.assertEqual((out/Path(n).name).read_bytes(),self.final[n])
 @unittest.skipUnless(shutil.which('swiftc'),'actual Swift compiler unavailable on this host')
 def test_actual_pure_swift(self):
  with tempfile.TemporaryDirectory() as folder:
   out=Path(folder)/'generated';c.write_fixture(out,ROOT,self.final,self.fixture)
   binary=out/'a09'
   sp.run([shutil.which('swiftc'),'-swift-version','5','-parse-as-library',str(out/'ReadingRecord.swift'),str(out/'ReadingWindow.swift'),str(out/'A09FixedTrailProbe.swift'),'-o',str(binary)],check=True,timeout=120)
   run=sp.run([str(binary)],check=True,text=True,capture_output=True,timeout=30)
   self.assertEqual(run.stdout.strip(),'A09_FIXED_TRAIL_ACTUAL_CAPTION_OK')
if __name__=='__main__':unittest.main()
