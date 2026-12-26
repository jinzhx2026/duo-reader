import json
from pathlib import Path
import plistlib
import tempfile
import unittest
import pdf_dual_d09 as d


class TwoBooks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.data = Path(temp.name)
        self.root = self.data / "Library/Application Support/Collection"
        self.root.mkdir(parents=True)
        self.marker = self.data / "tmp/d09-dual-selected"
        self.marker.parent.mkdir()
        self.marker.write_bytes(b"\x01\x02")
        self.expected = d.fixtures()
        self.rows = []
        for digest, title, raw in self.expected:
            file = digest + ".pdf"
            (self.root / file).write_bytes(raw)
            self.rows.append(dict(id=digest, title=title, file=file))
        self.index = self.root / "index.json"
        self.index.write_text(json.dumps({"volumes": self.rows}))
        self.prefs = self.data / "Library/Preferences/com.jin.duoreader.plist"
        self.prefs.parent.mkdir()
        self.a = dict(page=2, reflow=False, points=22)
        self.b = dict(page=1, reflow=True, points=26)
        self.write(self.a, self.b)

    def write(self, a, b):
        self.prefs.write_bytes(plistlib.dumps({
            "owned." + self.expected[0][0] + ".pdf-v1": json.dumps(a).encode(),
            "owned." + self.expected[1][0] + ".pdf-v1": json.dumps(b).encode()}))

    def checks(self):
        return d.library(self.data, self.expected)

    def test_distinct_exact_both(self):
        self.assertTrue(all(self.checks().values()))
        (self.root / (self.expected[1][0] + ".pdf")).write_bytes(self.expected[0][2])
        self.assertFalse(self.checks()["byte_match"])

    def test_state_leak_is_rejected(self):
        for a, b in [(self.a, self.a), (self.b,self.b), (self.b,self.a),
                      (self.a, dict(self.b, points=22)), (dict(self.a,reflow=True),self.b),
                      (self.a,dict(self.b,page=True))]:
            self.write(a,b)
            self.assertFalse(self.checks()["persisted_page_mode"])

    def test_wrong_sequence_and_duplicate_catalog(self):
        for v in (b"", b"\x01", b"\x02\x01", b"\x01\x02\x01"):
            self.marker.write_bytes(v)
            self.assertFalse(self.checks()["callback"])
        for rows in ([self.rows[0],self.rows[0]], [self.rows[1]], self.rows + [dict(self.rows[0])]):
            self.index.write_text(json.dumps({"volumes": rows}))
            self.assertFalse(self.checks()["catalog"])
