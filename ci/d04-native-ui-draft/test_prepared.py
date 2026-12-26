"""Exact combined source and native-case wiring regressions only, no simulator."""
import pathlib,subprocess as sp,sys,tempfile,unittest
import prepare_native as p
P=pathlib.Path;REPO=P(sys.argv.pop(1)).resolve()
RUN='ci/combined35-compile-draft/run.py'
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.root=P(self.t.name)/'repo'
        sp.run(['git','clone','--shared','--no-checkout',str(REPO),str(self.root)],check=True,stdout=sp.DEVNULL)
        sp.run(['git','-C',str(self.root),'checkout','--detach',p.BASE],check=True,stdout=sp.DEVNULL)
        sp.run(['python3','-I','-B',RUN,'prepare','--ref',p.BASE],cwd=self.root,check=True)
    def test_producer_only_exact36(self):
        out=p.prepare(self.root,p.BASE,p.PRODUCER)
        self.assertEqual(out['sourcePaths'],36);self.assertEqual(set(out['extra']),{p.FIXTURE})
        self.assertEqual(p.sha((self.root/p.LIBRARY).read_bytes()),p.BASE_PINS[p.LIBRARY])
    def test_consumer_exact37(self):
        before=(self.root/p.LIBRARY).read_bytes();text=before.decode()
        self.assertIn('if let direction = collection.focus { visit(direction) }',text)
        self.assertIn('.onChange(of: collection.revision) { refreshShelf() }',text)
        self.assertIn('let current = section == zone',text)
        self.assertIn('if let section {\n            return collection.display.enumerated().filter',text)
        self.assertNotIn('beforePersonalRack',text)
        result=p.prepare(self.root,p.BASE,p.CONSUMERS[0]);self.assertEqual(result['sourcePaths'],37)
        after=(self.root/p.LIBRARY).read_text()
        self.assertIn('beforePersonalRack = selectedRackIdentity\n                holdingRacks = true',after)
        self.assertIn('else if section != nil && (beforePersonalRack == nil || selectedRackIdentity != beforePersonalRack)',after)
        self.assertIn('defer { beforePersonalRack = nil }',after)
        self.assertIn('groupID: collection.racks[index].groupID',after)
        # Reverse restores formal source and leaves frozen35 untouched.
        sp.run(['git','-C',str(self.root),'apply','--reverse',str(p.PATCH)],check=True)
        self.assertEqual((self.root/p.LIBRARY).read_bytes(),before)
    def test_duo_exact_case_and_no_second_prepare(self):
        out=p.prepare(self.root,p.BASE,p.CONSUMERS[1]);self.assertEqual(out['sourcePaths'],37)
        with self.assertRaises((ValueError,RuntimeError)):p.prepare(self.root,p.BASE,p.CONSUMERS[1])
    def test_wrong_case_and_changed_prepared_rejected(self):
        with self.assertRaises(ValueError):p.prepare(self.root,p.BASE,'DuoReaderUITests/DrawerTests/testDuoCycle')
        path=self.root/p.STORE;path.write_bytes(path.read_bytes()+b'\n')
        with self.assertRaises((ValueError,RuntimeError)):p.prepare(self.root,p.BASE,p.PRODUCER)
    def test_fixture_actual_source_contract(self):
        raw=p.UI.read_text();store=(self.root/p.STORE).read_text();drawer=(self.root/p.DRAWER).read_text();shelf=(self.root/p.SHELF).read_text()
        for marker in ('-twinProof','-fiveRackTest','-emptyRecents','batch-trash','batch-item-','archive(2)','archive(1)','没有匹配的书架','2-B01','2-A01','ground-unfiltered-four-racks','h.angle = 0'):
            self.assertIn(marker,raw)
        for marker in ('UserDefaults','CollectionStore(','.write(','FileManager','coordinate(withNormalizedOffset:','-orbitService','-collectionFixture'):
            self.assertNotIn(marker,raw)
        self.assertIn('contains("-twinProof")',store);self.assertIn('try item.hints.write(to: root.appendingPathComponent(item.file)',store)
        self.assertIn('index.groups.insert(contentsOf: pair, at: 0)',store)
        self.assertIn('index.volumes = [book(1, pair[0].id), book(2, pair[1].id)]',store)
        self.assertIn('func testDuoTwins()',drawer);self.assertIn('func testPhoneTwins()',drawer)
        self.assertIn('if store.archive(ids)',shelf)
if __name__=='__main__':unittest.main()
