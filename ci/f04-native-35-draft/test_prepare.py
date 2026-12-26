import hashlib,importlib.util,io,json,os,sys,tempfile,unittest,uuid,zipfile
from pathlib import Path
import prepare as p
REPO=Path(sys.argv.pop(1)).resolve();os.chdir(REPO)
class Offline(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.tmp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.tmp.cleanup);cls.dest=Path(cls.tmp.name).resolve()/'prepared'
    cls.manifest=p.prepare(REPO,cls.dest)
 def test_exact_combined35_and_diagnostic_delta(self):
    self.assertEqual(len(self.manifest['combined35']),35);self.assertEqual(self.manifest['diagnosticDelta'],p.POST)
    for n,h in self.manifest['sourceSHA256'].items():self.assertEqual(p.sha((self.dest/n).read_bytes()),h)
    for name,h in self.manifest['combined35'].items():
      if name not in p.POST:self.assertEqual(p.sha((self.dest/name).read_bytes()),h)
    self.assertEqual(set(self.manifest['cases']),set(p.CASES));self.assertEqual(len(self.manifest['sourceSHA256']),134)
 def test_actual_historical_seed_no_old_recover_or_fake_store(self):
    src=(self.dest/'DuoReader/F04AcceptanceFixture.swift').read_text()
    for x in ('VolumeSnapshot.open(source)','opened.capture(','collection.change','record.save','collection.index.bin.isEmpty','Data(contentsOf: collection.url(book))','collection.readCitationDecisions()','CitationReview.review(in: collection)','LibraryView(arriving: false'):
      self.assertIn(x,src)
    for x in ('store.recover','class CollectionStore','__LEFT__','__RIGHT__','__EXACT_SEED_FUNCTIONS__'):self.assertNotIn(x,src)
    self.assertEqual(tuple(self.manifest['fixtureOriginals']),p.ORIGINALS)
 def test_actual_epub_contents(self):
    for lines,digest in ((['番茄又称西红柿。','光合作用的英文是 photosynthesis。','苹果是一种水果。'],p.ORIGINALS[0]),(['西红柿又称番茄。','Photosynthesis means 光合作用。','苹果是一家科技公司。'],p.ORIGINALS[1])):
      raw=p.epub(lines);self.assertEqual(p.sha(raw),digest)
      with zipfile.ZipFile(io.BytesIO(raw)) as z:
        self.assertEqual(z.namelist()[0],'mimetype');self.assertEqual(z.read('mimetype'),b'application/epub+zip')
        text=z.read('page.xhtml').decode();self.assertTrue(all('<p>'+x+'</p>' in text for x in lines))
 def test_exact_negative_and_interrupted_route(self):
    src=(self.dest/'DuoReaderUITests/DecisionFailClosedTests.swift').read_text()
    for x in ('fixture-decision-malformed','fixture-decision-duplicate','group-undo','撤销分组','fixture-decision-restore','manual-group-0','citation-unchanged','testInterruptedSuggestionSheetReopen','library-atlas','isHittable'):
      self.assertIn(x,src)
    self.assertEqual(src.count('app.launchArguments = ["-f04AcceptanceFixture", "-f04After"]'),2)
    self.assertNotIn('coordinate(withNormalizedOffset',src);self.assertNotIn('-storeProbe',src)
 def test_one_native_case_command_plan_only(self):
    u=str(uuid.uuid4()).upper();result=self.dest.parent/'Phone.xcresult'
    for case in p.CASES:
      cmds=p.command_plan(self.dest,u,case,result);self.assertEqual(len(cmds),3);self.assertEqual([x for x in cmds[-1] if x.startswith('-only-testing:')],['-only-testing:'+case]);self.assertIn('NO',cmds[-1])
    with self.assertRaises(ValueError):p.command_plan(self.dest,u,'wrong',result)
 def test_nonfresh_destination_refused(self):
    with self.assertRaises(ValueError):p.prepare(REPO,self.dest)
if __name__=='__main__':unittest.main()
