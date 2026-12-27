"""Actual source-only E01 reconstruction and independent long-row admission checks."""
import importlib.util,os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
SOURCE=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name).resolve()/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.root)],check=True);sp.run(['git','-C',str(cls.root),'checkout','-q','--detach',REF],check=True);folder=cls.root/'ci/e01-imported-admission-draft';folder.mkdir(exist_ok=True)
    for n in ('README.md','prepare.py','test_source.py','imported-annotation-admission.patch','AnnotationAdmissionTests.swift'):shutil.copyfile(HERE/n,folder/n)
    if sp.check_output(['git','-C',str(cls.root),'status','--porcelain','--untracked-files=all','--',str(folder)]):sp.run(['git','-C',str(cls.root),'add','--',str(folder)],check=True);sp.run(['git','-C',str(cls.root),'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','offline E01 source only'],check=True)
    cls.ref=sp.check_output(['git','-C',str(cls.root),'rev-parse','HEAD']).decode().strip();cls.previous=Path.cwd();os.chdir(cls.root);sp.run(['python3','-I','-B','ci/combined36-purge-filelist-draft/run.py','prepare','--ref',cls.ref],check=True,stdout=sp.DEVNULL);s=importlib.util.spec_from_file_location('e01_test_prepare',folder/'prepare.py');cls.a=importlib.util.module_from_spec(s);s.loader.exec_module(cls.a);_,_,_,_,_,final,_=cls.a.reconstruct(cls.root,cls.ref);cls.original={n:bytes(raw) for n,raw in final.items()}
 @classmethod
 def tearDownClass(cls):os.chdir(cls.previous);cls.tmp.cleanup()
 def undo(self):
    a=self.a;target=self.root/a.PRODUCT
    if a.sha(target.read_bytes())==a.POST:a.git(self.root,'apply','--reverse',a.PATCH);target.chmod(0o644)
 def test_actual_scope_old_admission_and_source_reversal(self):
    a=self.a;before=self.original[a.PRODUCT].decode();old=before.split('.onTapGesture(count: 2) {',1)[1].split('}',1)[0].strip();self.assertEqual(old,'annotation = PageAddress(book: volume.storageKey, page: i)')
    try:
     result=a.prepare(self.root,self.ref);self.assertEqual(result,a.verify(self.root,self.ref));self.assertEqual(result['sourcePaths'],36);self.assertEqual(result['changed'],{a.PRODUCT:a.POST});self.assertEqual(result['productMap'],a.NEW_MAP)
     for n,raw in self.original.items():
      if n!=a.PRODUCT:self.assertEqual((self.root/n).read_bytes(),raw)
     after=(self.root/a.PRODUCT).read_text();self.assertEqual(after.count('.onTapGesture(count: 2) { openAnnotation(i) }'),1);f=after.split('private func openAnnotation(_ index: Int) {',1)[1].split('    }',1)[0];self.assertIn('paragraphs.indices.contains(index)',f);self.assertIn('VisibleReading.annotationTarget(index, rows: rowBounds, viewport: readingBounds,',f);self.assertIn('active: readerScene == .active, idle: isStill',f);self.assertIn('failed || closing || visibleTools || annotation != nil || lamp != nil',f);self.assertIn('showReadingSettings || settingsAnchor != nil, current: current',f);self.assertIn('snapshot?.belongs(to: volume.storageKey) == true',f);self.assertIn('reading.paragraphCount == paragraphs.count',f);self.assertIn('store.index.volumes.contains(where: { $0.id == volume.id && $0.file == volume.file })',f);self.assertIn('page: target',f);self.assertNotIn('readingAnchor',f);self.assertNotIn('requestedParagraph',f);self.assertNotIn('keep(',f)
     old_policy=before.split('// Begin visible reading\n',1)[1].split('// End visible reading',1)[0];new_policy=after.split('// Begin visible reading\n',1)[1].split('// End visible reading',1)[0];self.assertIn(old_policy.rstrip()[:-1],new_policy);self.assertIn('let visible = anchor(rows, viewport, tapped, em: em)',new_policy);self.assertIn('candidate(visible, active, idle, blocked, current)',new_policy);self.assertIn('target == tapped',new_policy)
     # The actual source keeps all scroll/progress/dwell/save/paper gestures byte-identical.
     for start,end in [('    private var readingAnchor:', '    let close:'),('    private func keep(', '    @State private var visibleTools'),('                    .scrollPosition(', '                    .safeAreaInset('),('            .paperPress { visibleTools.toggle() }','            if !closing {'),('        .task(id: dwell)', '        .task {')]:self.assertEqual(before.split(start,1)[1].split(end,1)[0],after.split(start,1)[1].split(end,1)[0])
     with tempfile.TemporaryDirectory() as t:
      out=Path(t)/'actual-extract';a.extract(self.root,self.ref,out);raw=(out/'VisibleReading.swift').read_bytes();self.assertEqual(a.sha(raw),a.EXTRACT_SHA);self.assertEqual(raw,a.extract_bytes((self.root/a.PRODUCT).read_bytes()))
    finally:self.undo()
    self.assertEqual((self.root/a.PRODUCT).read_bytes(),self.original[a.PRODUCT])
 def test_negative_stale_source_and_extra_formal_path(self):
    a=self.a
    for name in (a.PRODUCT,'DuoReader/SpreadReader.swift','DuoReader/ContinuousReader.swift',a.PATCH,a.FIXTURE):
     target=self.root/name;raw=target.read_bytes();target.write_bytes(raw+b'\n')
     try:
      with self.subTest(name=name),self.assertRaises((ValueError,RuntimeError,sp.CalledProcessError)):a.prepare(self.root,self.ref)
     finally:target.write_bytes(raw)
    extra=self.root/'DuoReader/E01Unexpected.swift';extra.write_text('// unexpected\n')
    try:
     with self.assertRaises((ValueError,RuntimeError)):a.prepare(self.root,self.ref)
    finally:extra.unlink()
 def test_independent_long_row_geometry_expectation(self):
    # Independent Python geometry expectation, not execution of Swift/gesture recognizers.
    # Actual Swift fixture below is extracted directly from the patched source.
    def visible(rect,viewport,em):
     x,y,w,h=rect;X,Y,W,H=viewport;dx=min(x+w,X+W)-max(x,X);dy=min(y+h,Y+H)-max(y,Y);return dx>0 and dy>0 and dy>=min(em,h)
    def target(i,rows,viewport,em=24,active=True,idle=True,blocked=False,current=True):
     return i if active and idle and not blocked and current and i in rows and visible(rows[i],viewport,em) else None
    v=(0,0,320,100);rows={2:(4,-800,312,850),3:(4,66,312,1000),4:(4,1082,312,80)}
    self.assertEqual(min(i for i,r in rows.items() if visible(r,v,24)),2);self.assertEqual(target(3,rows,v),3);self.assertIsNone(target(4,rows,v));self.assertIsNone(target(99,rows,v));self.assertEqual(target(3,{3:(4,-900,312,1000),4:(4,116,312,80)},v),3);self.assertIsNone(target(3,{2:rows[2],3:(4,95,312,1000)},v));
    for kw in ({'active':False},{'idle':False},{'blocked':True},{'current':False}):self.assertIsNone(target(3,rows,v,**kw))
 @unittest.skipUnless(shutil.which('swiftc'),'Swift compiler unavailable; actual extracted Swift host fixture not executed')
 def test_actual_extracted_swift_policy(self):
    a=self.a
    try:
     a.prepare(self.root,self.ref)
     with tempfile.TemporaryDirectory() as t:
      directory=Path(t).resolve();out=directory/'source';a.extract(self.root,self.ref,out);binary=directory/'e01';sp.run(['swiftc',str(out/'VisibleReading.swift'),str(self.root/a.FIXTURE),'-o',str(binary)],check=True,timeout=120);actual=sp.check_output([str(binary)],timeout=30).decode().strip();self.assertEqual(actual,'E01 exact tapped imported row admission OK')
    finally:self.undo()
if __name__=='__main__':unittest.main()
