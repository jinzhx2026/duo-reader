import json
import tempfile
import unittest
from pathlib import Path
import share_native as route


class NativeStorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.data = self.root / 'data'
        self.group = self.root / 'group'
        self.group.mkdir()
        self.stage = self.group / 'BookInbox'
        self.stage.mkdir()
        self.collection = self.data / 'Library/Application Support/Collection'
        self.collection.mkdir(parents=True)
        self.archive = self.collection / (route.DIGEST + '.txt')
        self.archive.write_bytes(route.EXPECTED)
        self.index = self.collection / 'index.json'
        self.index.write_text(json.dumps({'volumes': [
            {'id': route.DIGEST, 'title': route.SOURCE_TITLE,
             'file': self.archive.name, 'source': None}]}))
        self.before = {'one_staged': True, 'bytes_match': True}

    def test_real_staging_contract(self):
        item = self.stage / 'uuid-OrbitHarbor.txt'
        item.write_bytes(route.EXPECTED)
        self.assertEqual(route.pre_share(self.group), self.before)
        item.write_bytes(route.EXPECTED[:-1])
        with self.assertRaises(RuntimeError):
            route.pre_share(self.group)
        item.write_bytes(route.EXPECTED)
        (self.stage / 'extra.txt').write_bytes(route.EXPECTED)
        with self.assertRaises(RuntimeError):
            route.pre_share(self.group)

    def test_wrong_extension_link_and_directory(self):
        wrong = self.stage / 'uuid-OrbitHarbor.pdf'
        wrong.write_bytes(route.EXPECTED)
        with self.assertRaises(RuntimeError):
            route.pre_share(self.group)
        wrong.unlink()
        link = self.stage / 'uuid-OrbitHarbor.txt'
        link.symlink_to(self.archive)
        with self.assertRaises((RuntimeError,OSError)):
            route.pre_share(self.group)
        link.unlink()
        link.mkdir()
        with self.assertRaises(RuntimeError):
            route.pre_share(self.group)

    def test_final_share_contract(self):
        route.contract(route.flags('share', self.data, self.group, self.before))
        for bad in ({}, {'one_staged': True}, {'one_staged': False,'bytes_match': True}):
            with self.assertRaises(RuntimeError):
                route.contract(route.flags('share', self.data, self.group, bad))
        self.archive.write_bytes(b'not the original file')
        self.assertFalse(route.flags('share', self.data, self.group, self.before)['archive_bytes'])
        self.archive.write_bytes(route.EXPECTED)
        self.index.write_text('{"volumes":[{},{}]}')
        self.assertFalse(route.flags('share', self.data, self.group, self.before)['catalog'])

    def test_group_and_pending_rejected(self):
        (self.stage / 'left.txt').write_bytes(route.EXPECTED)
        (self.collection / 'Incoming').mkdir()
        (self.collection / 'Incoming/left.txt').touch()
        flags = route.flags('share',self.data,self.group,self.before)
        self.assertFalse(flags['group_drained'])
        self.assertFalse(flags['no_pending'])
        with self.assertRaises(RuntimeError):
            route.contract(flags)

    def test_open_requires_observer_and_empty_group(self):
        pre = {'group_initially_empty': True}
        self.assertFalse(route.flags('open', self.data, self.group, pre)['route_marker'])
        tmp = self.data / 'tmp'
        tmp.mkdir()
        marker = tmp / route.OPEN_MARKER
        marker.write_bytes(b'\x01')
        route.contract(route.flags('open',self.data,self.group,pre))
        self.assertFalse(route.flags('share',self.data,self.group,self.before)['route_marker'])
        marker.write_bytes(b'\xff')
        self.assertFalse(route.flags('open',self.data,self.group,pre)['route_marker'])

    def test_contract_requires_literal_true_and_exact_schema(self):
        flags = route.flags('share',self.data,self.group,self.before)
        route.contract(flags)
        for bad in [dict(flags, extra=True), dict(flags, catalog=1),
                    dict(flags, prelaunch=False)]:
            with self.assertRaises(RuntimeError):
                route.contract(bad)


if __name__ == '__main__':
    unittest.main()
