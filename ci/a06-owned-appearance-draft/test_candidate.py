"""Exact isolated A06 patch/source checks, optional pure Swift policy fixture."""
import hashlib
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
import prepare_fixture

BASE="b8d13731ef26871b412385d8c021d0c816edcc21"
PINS={"PersonalShelf.swift":"baca26e759e09600fda623b4c6ac7d41976ed528695723255b6b11a047b4ce89",
      "LampSettings.swift":"40d65c4b16f638d66918c8cabcc26ad08195d2ab432cf8f7340187334ae742ab"}
DRAFT=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);d=cls.root/"DuoReader";d.mkdir()
        cls.old={}
        for name,sha in PINS.items():
            data=sp.check_output(["git","-C",str(REPO),"show",BASE+":DuoReader/"+name])
            assert hashlib.sha256(data).hexdigest()==sha,name
            cls.old[name]=data.decode();(d/name).write_bytes(data)
        patch=DRAFT/"owned-appearance.patch"
        sp.run(["git","apply","--check",str(patch)],cwd=cls.root,check=True)
        sp.run(["git","apply",str(patch)],cwd=cls.root,check=True)
        cls.new={p.name:p.read_text() for p in d.iterdir()}
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_actual_gap_and_scope_only(self):
        old=self.old["PersonalShelf.swift"].split("struct VolumeText: View {",1)[1].split("private struct JacketThumbnail:",1)[0]
        new=self.new["PersonalShelf.swift"].split("struct VolumeText: View {",1)[1].split("private struct JacketThumbnail:",1)[0]
        self.assertIn("BookPaper(tone: .white)",old)
        self.assertNotIn('desk.points',old)
        self.assertNotIn('ReaderServiceDesk(start:',old)
        for marker in ("struct VolumeText: View {","private struct JacketThumbnail:"):
            boundary=0 if marker.startswith("struct") else 1
            self.assertEqual(self.old["PersonalShelf.swift"].split(marker,1)[boundary],self.new["PersonalShelf.swift"].split(marker,1)[boundary])
        paths=re.findall(r"(?m)^diff --git a/DuoReader/(.+) b/DuoReader/\1$",(DRAFT/"owned-appearance.patch").read_text())
        self.assertEqual(set(paths),{"PersonalShelf.swift","LampSettings.swift","OwnedReadingAppearance.swift"})
        self.assertEqual(len(paths),3)
        self.assertIn('BookPaper(tone: deskPaper)',new)
        self.assertIn('appearance.scaled(heading == 1 ? headingEm : paragraphEm)',new)
        self.assertIn('Color.black.opacity(appearance.dim).allowsHitTesting(false)',new)
        self.assertIn('PaperTools(width: viewport.layout.size.width - 2 * abs(viewport.layout.controlsOffset)',new)
    def test_visible_scope_and_reset(self):
        desk=self.new["LampSettings.swift"]
        self.assertIn('ForEach(initial == .hall ? Drawer.allCases : [initial]',desk)
        self.assertIn('readingScope: ReaderAppearanceScope = .full',desk)
        self.assertIn('if readingScope.allowsLayout {\n                Section("排版")',desk)
        self.assertIn('if readingScope.allowsLayout { newFlow = false; flowPoints = 20 }',desk)
        self.assertIn('ReaderServiceDesk(start: .page, readingScope: .ownedText)',self.new["PersonalShelf.swift"])
        self.assertEqual(self.old["LampSettings.swift"].split("struct ReaderServiceDesk: View",1)[0],
                         desk.split("struct ReaderServiceDesk: View",1)[0])
    def test_anchor_and_dwell(self):
        text=self.new["PersonalShelf.swift"]
        self.assertIn('isStill, closing || annotation != nil || lamp != nil || showReadingSettings || settingsAnchor != nil',text)
        self.assertIn('!showReadingSettings, settingsAnchor == nil { keep(i) }',text)
        self.assertIn('settingsAnchor = anchor\n        showReadingSettings = true',text)
        self.assertIn('requestedParagraph = anchor\n            position = anchor',text)
        self.assertIn('settingsAnchor = nil\n        visibleTools = false',text)
        self.assertIn('VisibleReading.anchor(rowBounds, readingBounds, requestedParagraph, em: appearance.scaled(paragraphEm))',text)
        self.assertIn('source.capture(i, key: volume.storageKey',text)
    def test_real_entry_fixture_contract(self):
        raw=sp.check_output(["git","-C",str(REPO),"show",BASE+":ci/d09/FilesRootTests.swift"]).decode()
        before=(DRAFT/"home-before.swift.txt").read_text();after=(DRAFT/"owned-after.swift.txt").read_text()
        self.assertIn('ready(reader.buttons["volume-0"], "first-book", timeout: 60)',raw)
        self.assertIn('mark("listen-enabled")',raw)
        for fragment in ['library-settings','desk-阅读','desk-听读','desk-书馆','desk-stock-暖白','24']:
            self.assertIn(fragment,before)
        for fragment in ['owned-reading-appearance','阅读设置','XCTAssertFalse(reader.buttons["desk-听读"]','XCTAssertFalse(reader.buttons["desk-书馆"]','desk-default-flow','desk-current-flow','owned-ink-0','owned-close','a06-reverse-home','desk-stock-薄荷']:
            self.assertIn(fragment,after)
        self.assertNotIn("UserDefaults",before+after)
        self.assertNotIn("coordinate",before+after)
        fixture=(DRAFT/"OwnedReadingAppearanceTests.swift").read_text()
        self.assertEqual(fixture,prepare_fixture.render(REPO))
        self.assertIn('func testRealFilesTXTSharedAppearanceScope() throws',fixture)
        self.assertIn('guard readerRoot(host, stage)',fixture)
        self.assertIn('guard saveRoot(donor)',fixture)
        self.assertNotIn('private func atRoot(',fixture)
        self.assertLess(fixture.index('a06-home-done'),fixture.index('inventory-dismissed'))
        self.assertLess(fixture.index('a06-settings-roundtrip'),fixture.index('try signal("02-import", "end")'))
    @unittest.skipUnless(shutil.which("swiftc"),"Swift compiler unavailable; pure metric policy fixture not run")
    def test_actual_pure_swift_policy(self):
        binary=self.root/"appearance"
        sp.run(["swiftc",str(self.root/"DuoReader/OwnedReadingAppearance.swift"),str(DRAFT/"AppearanceCheck.swift"),"-o",str(binary)],check=True,timeout=90)
        sp.run([str(binary)],check=True,timeout=15)
if __name__=="__main__":
    REPO=Path(sys.argv.pop(1)).resolve();unittest.main()
