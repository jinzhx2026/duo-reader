import sys,unittest,tempfile,subprocess as sp
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'ci/docx-nonzero-anchor-draft'))
import prepare as base
import picker as p
class Picker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path.cwd();cls.before=base.outputs(cls.root)[p.TEST];cls.after=p.transform(cls.before,cls.root)
    def test_exact_source_and_unchanged_donor_and_tail(self):
        self.assertEqual(p.sha(self.after),p.POST)
        old=self.before.decode();new=self.after.decode()
        head='    // The remote Files sheet can draw white before'
        self.assertEqual(old.split(head)[0],new.split('    private let browseLabels')[0])
        route='    func testExportDOCXAndReopen() throws {'
        self.assertEqual(old.split(route)[1],new.split(route)[1])
        doc='    private func document('
        self.assertEqual(old.split(doc)[1].split('    private func pick(')[0],new.split(doc)[1].split('    private func pick(')[0])
        self.assertNotIn('swipeUp',new.split('tap(owned, "docx-reopen")')[1])
        for marker in ('reader-select','docx-anchor-target-','docx-anchor-reopened-'):
            self.assertEqual(old.count(marker),new.count(marker))
        self.assertNotIn('if atRoot(host, timeout: 0)',new)
        for raw in (self.before+b'\n',self.after):
            with self.assertRaises(RuntimeError):p.transform(raw,self.root)
    def test_reader_checks_and_native_action(self):
        new=self.after.decode();a=new.index('private func readerRoot(');b=new.index('private func document(',a);s=new[a:b]
        self.assertIn('let localTitle = !foreignNav && !locationHere && (localNav || localStatic)',s)
        self.assertIn('if localTitle && fileExists',s)
        self.assertIn('guard items.count == 1',s)
        self.assertIn('if actionable(item) && withinDeadline()',s)
        self.assertLess(s.index('if localTitle && fileExists'),s.index('location.tap()'))
        self.assertIn('else if otherNav && !browseNav && !localNav && !locationHere',s)
        self.assertIn('while withinDeadline()',s)
        pick=new[b:new.index('func testExportDOCXAndReopen()',b)]
        self.assertLess(pick.index('guard readerRoot(host, stage)'),pick.index('ready(item, stage + "-document", timeout: 60)'))
        self.assertLess(pick.index('XCTAssertFalse(hasLocationOffer(host))'),pick.index('item.tap()'))
        self.assertIn('XCTAssertTrue(returned.waitForExistence(timeout: 45)',pick)
        self.assertIn('XCTAssertTrue(item.waitForNonExistence(timeout: 10)',pick)
    def test_real_disposable_exact_only_test_change(self):
        with tempfile.TemporaryDirectory() as t:
            dest=Path(t)/'repo';sp.run(['git','clone','--shared','--no-checkout',str(self.root),str(dest)],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            ref=sp.check_output(['git','rev-parse','HEAD'],text=True).strip()
            sp.run(['git','-C',str(dest),'checkout','--detach',ref],check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            base.prepare(dest)
            before={k:p.sha((dest/k).read_bytes()) for k in base.OUT}
            p.prepare(dest)
            after={k:p.sha((dest/k).read_bytes()) for k in base.OUT}
            self.assertEqual({k for k in before if before[k]!=after[k]},{p.TEST})
            self.assertEqual(after[p.TEST],p.POST)
            with self.assertRaises(RuntimeError):p.prepare(dest)
if __name__=='__main__':unittest.main()
