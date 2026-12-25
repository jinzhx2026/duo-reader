import base64
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
import build_fixtures as b

class FixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p=Path(__file__).resolve().parents[1]/"docx-sdk273/Harbor.b64"
        cls.source=base64.b64decode(b"".join(p.read_bytes().splitlines()),validate=True)
        cls.matrix=b.build(cls.source)

    def part(self,name):
        return zipfile.ZipFile(io.BytesIO(self.matrix[name][2]))

    def test_deterministic_and_two_valid_baselines(self):
        self.assertEqual(self.matrix,b.build(self.source))
        self.assertEqual(len(self.matrix),10)
        self.assertEqual(self.matrix["Harbor-original.docx"][2],self.source)
        self.assertEqual(b.sha(self.matrix["Harbor-stored.docx"][2]),
                         "0637e5fd3befe93d25cb52cb3f671e1bc37a69935e2ac69432fb04a4948a0707")
        with self.part("Harbor-original.docx") as a, self.part("Harbor-stored.docx") as z:
            self.assertIsNone(a.testzip())
            self.assertIsNone(z.testzip())
            self.assertEqual({n:a.read(n) for n in a.namelist()},
                             {n:z.read(n) for n in z.namelist()})
            self.assertTrue(all(i.compress_type==zipfile.ZIP_STORED for i in z.infolist()))

    def test_xml_and_path_mutations(self):
        with self.part("Reject-missing-footnote.docx") as z:
            self.assertNotIn(b.NOTES,z.namelist())
            self.assertIn(b"footnoteReference",z.read(b.DOCUMENT))
        with self.part("Reject-external-main.docx") as z:
            self.assertIn(b'TargetMode="External"',z.read(b.LINKS))
        with self.part("Reject-wrong-main-type.docx") as z:
            self.assertIn(b"macroEnabled.main+xml",z.read(b.TYPES))
        with self.part("Reject-malformed-xml.docx") as z:
            self.assertEqual(z.read(b.DOCUMENT),b"<w:document")
        with self.part("Reject-case-duplicate.docx") as z:
            self.assertLess(len(set(n.lower() for n in z.namelist())),len(z.namelist()))
        with self.part("Reject-parent-path.docx") as z:
            self.assertIn("word/../unexpected.txt",z.namelist())

    def test_invalid_checksum_and_encrypted_flag(self):
        with self.part("Reject-CRC.docx") as z:
            self.assertIsNotNone(z.testzip())
        with self.part("Reject-encrypted-flag.docx") as z:
            self.assertTrue(z.infolist()[0].flag_bits&1)
            with self.assertRaises(RuntimeError):
                z.read(z.infolist()[0])

    def test_changed_source_refused_and_no_output(self):
        with tempfile.TemporaryDirectory() as t:
            src=Path(t)/"bad.docx"
            src.write_bytes(self.source+b"bad")
            out=Path(t)/"out"
            with self.assertRaisesRegex(ValueError,"digest mismatch"):
                b.write_fixtures(src,out)
            self.assertFalse(out.exists())

    def test_manifest_exact_and_existing_output_refused(self):
        with tempfile.TemporaryDirectory() as t:
            src=Path(t)/"base.docx"
            src.write_bytes(self.source)
            out=Path(t)/"out"
            m=b.write_fixtures(src,out)
            self.assertEqual(json.loads((out/"manifest.json").read_text()),m)
            for n,info in m.items():
                self.assertEqual(b.sha((out/n).read_bytes()),info["sha256"])
                self.assertEqual((out/n).stat().st_size,info["bytes"])
            with self.assertRaises(FileExistsError):
                b.write_fixtures(src,out)
            self.assertEqual(b.sha((out/"Harbor-original.docx").read_bytes()),b.SOURCE_SHA)

if __name__=="__main__":
    unittest.main()
