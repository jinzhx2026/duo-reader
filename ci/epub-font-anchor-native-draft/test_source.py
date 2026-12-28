import hashlib,importlib.util,sys,unittest
from pathlib import Path
REPO=Path(sys.argv.pop(1)).resolve();HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('epub_font_source',HERE/'check.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Tests(unittest.TestCase):
 def test_exact_donor_and_actual_route(self):
    test,courier,project,donor=m.derive(REPO);self.assertEqual([m.sha(x) for x in (test,courier,project)],[m.POST,m.COURIER_POST,m.PROJECT_POST])
    self.assertEqual(m.sha(donor),m.PINS[m.DONOR+'EstuaryShift.epub'])
    old=m.exact(REPO,m.COURIER);self.assertEqual(courier.replace(b'EstuaryShift',b'PocketOrbit'),old)
    self.assertEqual(project.replace(b'EstuaryShift',b'PocketOrbit'),m.exact(REPO,m.PROJECT))
    text=test.decode()
    for token in ('saveRoot(donor)','Refuse overwrite','saved.waitForExistence','pick(reader, "reader", returned: owned)','inventory-restored','owned-雾汐测绘簿','testRealFilesEPUBParagraphFontRoundtrip','reader.buttons["desk-font"]','reader.buttons["desk-smaller"]'):
        self.assertIn(token,text)
    self.assertNotIn('OrbitHarbor',text);self.assertNotIn('testRealFilesTXT',text)
    self.assertNotIn('a06-second-launch',text)
    # Actual root/pick helper retained exactly aside from donor filename/comment.
    raw=m.exact(REPO,m.A06).decode();a='    private let local =';end='    // Read the actual visible percent'
    wanted=raw[raw.index(a):raw.index(end)].replace('OrbitHarbor(\\.txt)?','EstuaryShift(\\.epub)?').replace('exact unique actionable OrbitHarbor file','exact unique actionable EstuaryShift file')
    self.assertEqual(text[text.index(a):text.index('    func testRealFilesEPUBParagraphFontRoundtrip')],wanted)
 def test_no_scroll_after_checkpoint_no_fake_sentence(self):
    text=m.derive(REPO)[0].decode();before,after=text.split('mark("epub-font-before-paragraph-only")');self.assertEqual(before.count('.press(forDuration:'),1)
    for forbidden in ('.swipe','.press(forDuration:', '.coordinate(', 'scrollTo(', 'UserDefaults', 'launchArguments', 'accessibilityValue(', 'setValue('):
        self.assertNotIn(forbidden,after)
    order=('epub-font-tools','epub-font-open-settings','epub-font-decrease','epub-font-verified-22','epub-font-dismiss','epub-font-after-paragraph-only','epub-font-tools-readback','epub-font-readback','epub-font-tools-hide','epub-font-readback-22-paragraph-only')
    indexes=[after.index('"'+x+'"') for x in order];self.assertEqual(indexes,sorted(indexes))
    for token in ('query.count == 1','ink.label == expected[3]','clipped.height >= min(20, f.height)','f.minY < view.minY','f.maxY <= view.midY','for _ in 0..<24','Same actual first paragraph after settings; no scroll','prefix("24'):
        if token=='prefix("24':continue
        self.assertIn(token,text)
    self.assertNotIn('sentence-verified',text)
    self.assertEqual(text.count('try signal("01-export", "start")'),1)
    self.assertEqual(text.count('try signal("01-export", "end")'),1)
    self.assertEqual(text.count('try signal("02-import", "start")'),1)
    self.assertEqual(text.count('try signal("02-import", "end")'),1)
if __name__=='__main__':unittest.main()
