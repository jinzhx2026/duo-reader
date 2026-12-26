import importlib.util, json, os, pathlib, plistlib, tempfile, unittest
from pathlib import Path
import harness as h

class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name).resolve()
        self.data=self.root/"data";self.data.mkdir()
        self.store=self.data/"Library/Application Support/Collection";self.store.mkdir(parents=True)
        self.prefs=self.data/"Library/Preferences";self.prefs.mkdir(parents=True)
        (self.data/"tmp").mkdir()
        (self.data/"tmp/provenance-selected").write_bytes(b"single-match")
        self.b,self.x=h.fixture()
        self.doc=self.store/(h.ORIGINAL+".docx");self.doc.write_bytes(self.b)
        self.row=dict(id=h.ORIGINAL,title="Harbor",file=self.doc.name,source=None)
        self.index=self.store/"index.json"
        self.index.write_text(json.dumps(dict(volumes=[self.row])))
        self.pref=self.prefs/(h.BUNDLE+".plist")
        self.key="owned."+h.ORIGINAL
        self.raw=json.dumps(dict(page=3,paragraphCount=11,visited=[0])).encode()
        self.pref.write_bytes(plistlib.dumps({self.key:self.raw,self.key+".paragraph":3}))
    def tearDown(self):self.tmp.cleanup()
    def test_valid_zip_same_length_changed_digest_and_restore(self):
        self.assertEqual(h.catalog(self.data),self.doc)
        self.assertEqual(h.record(self.data),(self.raw,3))
        h.replace(self.doc,self.data,self.b,self.x)
        self.assertEqual(self.doc.read_bytes(),self.x)
        self.assertEqual(h.record(self.data),(self.raw,3))
        h.replace(self.doc,self.data,self.x,self.b)
        self.assertEqual(self.doc.read_bytes(),self.b)
    def test_reject_wrong_bytes_before_replacement(self):
        with self.assertRaises(RuntimeError):h.replace(self.doc,self.data,self.x,self.b)
        self.assertEqual(self.doc.read_bytes(),self.b)
    def test_reject_symlink_target(self):
        self.doc.unlink();outside=self.root/"other";outside.write_bytes(self.b);self.doc.symlink_to(outside)
        with self.assertRaises(RuntimeError):h.replace(self.doc,self.data,self.b,self.x)
        self.assertEqual(outside.read_bytes(),self.b)
    def test_reject_extra_catalog_row(self):
        self.index.write_text(json.dumps(dict(volumes=[self.row,self.row])))
        with self.assertRaises(RuntimeError):h.catalog(self.data)
    def test_reject_wrong_callback(self):
        (self.data/"tmp/provenance-selected").write_bytes(b"other")
        with self.assertRaises(RuntimeError):h.catalog(self.data)
    def test_reject_unvisited_record(self):
        self.pref.write_bytes(plistlib.dumps({self.key:json.dumps(dict(page=3,paragraphCount=11,visited=[])).encode(),self.key+".paragraph":3}))
        with self.assertRaises(RuntimeError):h.record(self.data)
    def test_reject_inconsistent_anchor(self):
        self.pref.write_bytes(plistlib.dumps({self.key:self.raw,self.key+".paragraph":4}))
        with self.assertRaises(RuntimeError):h.record(self.data)

if __name__=="__main__":unittest.main()
