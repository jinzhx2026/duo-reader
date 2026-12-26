"""Exact dormant adapter delta and known grapheme endpoint checks; optional real Swift."""
import hashlib
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import unittest

BASE="95ec3533440d8fd68b6b02a990a85b24d90d3f36"
PINS={
 "ChapterSuggestionPresentation.swift":"f6a5b78709f8f4a60f96f20db51689c11772587636aef8315677a8f3b9e2b528",
 "ChapterSuggestions.swift":"6e72849c5d8dd0e43623c5fe0d159c261a73b3be10f1c7ac01e7678a64e19715",
 "Tests.swift":"eed27c045399a7f26cf6f7e5beb9df0cc1238b1f4dc963aa333a838c525b92a8",
}
DRAFT=Path(__file__).resolve().parent

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)
        for name,sha in PINS.items():
            data=sp.check_output(["git","-C",str(REPO),"show",BASE+":ci/chapter-suggestions-ui-draft/"+name])
            assert hashlib.sha256(data).hexdigest()==sha,name
            (cls.root/name).write_bytes(data)
        cls.old=(cls.root/"ChapterSuggestionPresentation.swift").read_text()
        cls.new=(DRAFT/"ChapterSuggestionPresentation.swift").read_text()
        cls.bound=(DRAFT/"BoundaryTests.swift").read_text()
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_only_coverage_delta(self):
        a="    private func coverage("
        b="    /// Begin a ticket"
        self.assertEqual(self.old.split(a,1)[0],self.new.split(a,1)[0])
        self.assertEqual(self.old.split(b,1)[1],self.new.split(b,1)[1])
        self.assertEqual(self.new.count("private func coverage("),1)
        self.assertNotIn("Range(range, in: text) != nil",self.new)
        self.assertIn("identity == other.identity && text.utf8.elementsEqual(other.text.utf8)",self.new)
        self.assertEqual(hashlib.sha256((self.root/"ChapterSuggestions.swift").read_bytes()).hexdigest(),PINS["ChapterSuggestions.swift"])
    def test_guard_order_and_exact_boundary_source(self):
        body=self.new.split("    private func coverage(",1)[1].split("    /// Begin a ticket",1)[0]
        for fragment in ["range.location >= 0, range.location <= count, range.length > 0",
                         "range.length <= count - range.location",
                         "let upper = range.location + range.length","endpoints.insert(range.location)",
                         "endpoints.insert(upper)","let units = text.utf16","let next = text.index(after: position)",
                         "units.distance(from: position, to: next)","width <= count - offset",
                         "endpoints.remove(offset)","return endpoints.isEmpty ? ranges : nil"]:
            self.assertIn(fragment,body)
        self.assertLess(body.index("range.length <= count - range.location"),body.index("let upper = range.location + range.length"))
        self.assertNotIn("NSMaxRange",body)
        self.assertNotIn("String(character)",body)
    def test_known_boundary_vectors(self):
        # Independent UTF-16 arithmetic for explicit known grapheme sequences;
        # not Swift Character segmentation execution.
        for char,units in [("🙂",2),("e\u0301",2),("👩‍💻",5),("🇨🇳",4),("👍🏽",4)]:
            self.assertEqual(len(char.encode("utf-16-le"))//2,units)
            bound={0,units,units+1}
            def valid(start,length):
                return 0<=start<=units+1 and 0<length<=units+1-start and start in bound and start+length in bound
            for i in range(1,units):
                self.assertFalse(valid(0,i));self.assertFalse(valid(i,units+1-i))
            self.assertTrue(valid(0,units));self.assertTrue(valid(units,1));self.assertTrue(valid(0,units+1))
            for x in [(-1,1),(0,-1),(0,0),(2**63-1,1),(1,2**63-1)]:
                self.assertFalse(valid(*x))
        self.assertNotEqual("é。".encode(),"e\u0301。".encode())
        for fragment in ["exercise(\"🙂\",2)","exercise(\"👩‍💻\",5)","exercise(\"🇨🇳\",4)",
                         "exercise(\"👍🏽\",4)","Int.max","Int.min","NSNotFound","state.commit",
                         "state.regenerate","old.text==new.text","old.text.utf8.elementsEqual"]:
            self.assertIn(fragment,self.bound)
    @unittest.skipUnless(shutil.which("swiftc"),"Swift compiler unavailable; actual old+new fixture execution pending")
    def test_actual_swift_fixtures(self):
        # Same frozen helper and old Mac-failing fixture; only candidate
        # presentation adapter replaced in separate test binary.
        for fixture in [self.root/"Tests.swift",DRAFT/"BoundaryTests.swift"]:
            binary=self.root/fixture.stem
            sp.run(["swiftc",str(self.root/"ChapterSuggestions.swift"),
                    str(DRAFT/"ChapterSuggestionPresentation.swift"),str(fixture),"-o",str(binary)],
                   check=True,timeout=90)
            sp.run([str(binary)],check=True,timeout=15)
if __name__=="__main__":
    REPO=Path(sys.argv.pop(1)).resolve();unittest.main()
