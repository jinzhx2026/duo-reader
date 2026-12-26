"""Actual exact combined36 source reconstruction, A08 apply/reverse and successor-contract regressions."""
import importlib.util,os,shutil,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
SOURCE=Path(sys.argv.pop(1)).resolve();REF=sys.argv.pop(1);HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name).resolve()/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(SOURCE),str(cls.root)],check=True);sp.run(['git','-C',str(cls.root),'checkout','-q','--detach',REF],check=True);folder=cls.root/'ci/a08-direct-entry-draft';folder.mkdir(exist_ok=True)
    for n in ('README.md','prepare.py','test_source.py','direct-note-entry.patch','A08DirectEntryUITests.swift'):shutil.copyfile(HERE/n,folder/n)
    if sp.check_output(['git','-C',str(cls.root),'status','--porcelain','--untracked-files=all','--',str(folder)]):sp.run(['git','-C',str(cls.root),'add','--',str(folder)],check=True);sp.run(['git','-C',str(cls.root),'-c','user.name=Offline','-c','user.email=offline@example.invalid','commit','-qm','offline A08 direct entry source only'],check=True)
    cls.ref=sp.check_output(['git','-C',str(cls.root),'rev-parse','HEAD']).decode().strip();cls.previous=Path.cwd();os.chdir(cls.root);sp.run(['python3','-I','-B','ci/combined36-purge-filelist-draft/run.py','prepare','--ref',cls.ref],check=True,stdout=sp.DEVNULL);s=importlib.util.spec_from_file_location('a08_test_prepare',folder/'prepare.py');cls.a=importlib.util.module_from_spec(s);s.loader.exec_module(cls.a);_,_,_,_,_,final,_=cls.a.reconstruct(cls.root,cls.ref);cls.original={n:bytes(raw) for n,raw in final.items()}
 @classmethod
 def tearDownClass(cls):os.chdir(cls.previous);cls.tmp.cleanup()
 def undo(self):
    a=self.a;dest=self.root/a.DEST
    if dest.exists():dest.unlink()
    product=self.root/a.PRODUCT
    if a.sha(product.read_bytes())==a.POST:a.git(self.root,'apply','--reverse',a.PATCH);product.chmod(0o644)
 def test_actual_prepare_full_scope_and_reverse(self):
    a=self.a;before=self.original[a.PRODUCT];self.assertEqual(a.sha(before),a.PRE)
    try:
     result=a.prepare(self.root,self.ref);self.assertEqual(result,a.verify_after(self.root,self.ref));self.assertEqual(result['sourcePaths'],36);self.assertEqual(result['changed'],{a.PRODUCT:a.POST});self.assertEqual(result['productMap'],a.NEW_MAP)
     for n,raw in self.original.items():
      if n!=a.PRODUCT:self.assertEqual((self.root/n).read_bytes(),raw)
     after=(self.root/a.PRODUCT).read_text();old=before.decode();self.assertIn('dockItem("note.text", "笔记") { enter(.notes) }',old);self.assertIn('dockItem("note.text", "笔记") { enterComparisonNotes() }',after);f=after.split('private func enterComparisonNotes() {',1)[1].split('    }',1)[0];self.assertIn('let anchor = PageAddress(book: book.storageKey, page: record.page)',f);self.assertLess(f.index('enter(.notes)'),f.index('writingPage = anchor'));self.assertNotIn('record.annotate',f);self.assertIn('writingPage == nil',f);self.assertIn('tappedQuote = nil',f);self.assertIn('dockItem("sparkles", "星图") { enter(.atlas) }',after)
     # Existing close/save/cancel, note overlay, E02 editQuote and Atlas tab code untouched.
     for begin,end in [('    private func editor(', '    private func returnToShelf()'),('    private func editQuote(', '    private func openLamp('),('        .onChange(of: writingPage)', '        .onChange(of: previewDisplay)')]:self.assertEqual(old.split(begin,1)[1].split(end,1)[0],after.split(begin,1)[1].split(end,1)[0])
    finally:self.undo()
    self.assertEqual((self.root/a.PRODUCT).read_bytes(),before);self.assertFalse((self.root/a.DEST).exists())
 def test_negative_source_scope_and_old_fixture(self):
    a=self.a
    for path in (a.PRODUCT,'DuoReader/StarAtlas.swift','DuoReaderUITests/FolioTests.swift',a.PATCH,a.FIXTURE):
     target=self.root/path;raw=target.read_bytes();target.write_bytes(raw+b'\n')
     try:
      with self.subTest(path=path),self.assertRaises((ValueError,RuntimeError,sp.CalledProcessError)):a.prepare(self.root,self.ref)
      self.assertFalse((self.root/a.DEST).exists())
     finally:target.write_bytes(raw)
    extra=self.root/'DuoReader/A08Unexpected.swift';extra.write_text('// unexpected\n')
    try:
     with self.assertRaises((ValueError,RuntimeError)):a.prepare(self.root,self.ref)
    finally:extra.unlink()
 def test_future_actual_case_contract_no_fake_actions(self):
    a=self.a;src=(self.root/a.FIXTURE).read_text();self.assertEqual(a.sha(src.encode()),a.TEST_SHA);self.assertIn('func testDirectNoteEditorAndAtlasInitialFocusReturn()',src);self.assertEqual(src.count('try tap(app, "compare-notes")'),2);self.assertEqual(src.count('try tap(app, "compare-atlas")'),1);self.assertIn('A08 discarded draft',src);self.assertIn('try editor(app, expected: "")',src);self.assertIn('try tap(app, "note-save")',src);self.assertIn('try tap(app, "atlas-我的笔记"); try panel',src);self.assertIn('XCTAssertFalse(app.textViews["note-text"].exists)',src);self.assertIn('anchor=2',src);self.assertIn('source=fixture',src);self.assertNotIn('simctl',src);self.assertNotIn('UserDefaults',src)
if __name__=='__main__':unittest.main()
