import hashlib,os,pathlib,subprocess as sp,tempfile,unittest
HERE=pathlib.Path(__file__).resolve().parent
REPO=pathlib.Path(os.environ.get('DUO_READER_REPO',str(pathlib.Path(__file__).resolve().parents[2])))
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
PRE='8770c001807f378f4c3aa0506c2f7a612a46d8e9a63dde2e637dbda2ea7d301b';POST='144173afa1a423c57e414d5edaaed24d69d2e4ccbfba0076eb5222b2d8fc6a3c'
def sha(b):return hashlib.sha256(b).hexdigest()
class Tests(unittest.TestCase):
    def test_exact_actual_fixture_scope_and_order(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=pathlib.Path(temporary);sp.run(['tar','-x','-C',temporary],input=sp.check_output(['git','-C',str(REPO),'archive',BASE]),check=True)
            for p in (REPO/'ci/reader-tools-draft/reader-tools.patch',REPO/'ci/reader-tools-rtl-followup/rtl-comparison.patch'):
                sp.run(['git','apply','--check','--whitespace=error',str(p)],cwd=root,check=True);sp.run(['git','apply','--whitespace=error',str(p)],cwd=root,check=True)
            path=root/'DuoReader/HingeBookWindow.swift';self.assertEqual(sha(path.read_bytes()),PRE)
            old=path.read_text();sp.run(['git','apply','--check','--whitespace=error',str(HERE/'fixture.patch')],cwd=root,check=True);sp.run(['git','apply','--whitespace=error',str(HERE/'fixture.patch')],cwd=root,check=True)
            new=path.read_text();self.assertEqual(sha(path.read_bytes()),POST)
            patch=(HERE/'fixture.patch').read_text();self.assertEqual(patch.count('diff --git '),1)
            self.assertIn('if ProcessInfo.processInfo.arguments.contains("-a03GeometryFixture")',new)
            fixture=new.split('private var a03GeometryFixture:',1)[1].split('// Explicitly labelled, scaled test viewport',1)[0]
            self.assertIn('content(sample, insets)',fixture);self.assertNotIn('scaleEffect',fixture);self.assertIn('host.size.height >= size.height + 20',fixture)
            self.assertIn('.environment(\\.layoutDirection, rtl ? .rightToLeft : .leftToRight)',fixture)
            self.assertIn('source: "a03Fixture"',fixture);self.assertIn('CGRect(x: 400, y: 0, width: 20',fixture)
            self.assertEqual(old.split('private var surface:',1)[1].split('// Explicitly labelled, scaled test viewport',1)[0],new.split('private var surface:',1)[1].split('// Disposable A03 UI test only',1)[0])
    def test_actual_axes_and_route_contract(self):
        s=(HERE/'A03GeometryTests.swift').read_text()
        for x in ('wait(for: \\.isHittable','rect.width,43.9','rect.height,43.9','rect.minX,view.minX+safe.lowerBound-1','rect.maxX,view.minX+safe.upperBound+1','centered(union,view,safe)','right.frame.midX-left.frame.midX','dot.tap()','tap(app,"compare-notes")','tap(app,"atlas-close")','tap(app,"flow-start")','tap(app,"flow-pins")','tap(app,"flow-focus")','flowAnchor(position),original','fixedAnchor(note,mode:"notes",pages:"1"),anchor'):
            self.assertIn(x,s)
        for x in ('coordinate(','.swipe','adjust(toNormalizedSliderPosition','XCUIScreen','import-fixture'):
            self.assertNotIn(x,s)
        self.assertIn('rtl ? 130...400 : 0...270',s);self.assertIn('rtl ? 100...400 : 0...400',s);self.assertIn('rtl ? 100...388 : 0...388',s)
        self.assertEqual(s.count('func testAsymmetric'),2)
    def test_independent_geometry_countermodel(self):
        for width,region in ((400,(130,400)),(700,(100,400)),(700,(100,388))):
            center=sum(region)/2;mirrored=width-center
            self.assertTrue(region[0]<=center-44 and center+44<=region[1])
            # At least the primary phone/fold margins fail mirrored offsets;
            # notes placement uses a single leaf and separate host origin.
            if region != (100,388):self.assertFalse(region[0]<=mirrored-44 and mirrored+44<=region[1])
if __name__=='__main__':unittest.main()
