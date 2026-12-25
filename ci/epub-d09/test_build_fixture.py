import io
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_STORED
import build_fixture as b
import epub_d09 as p


class EPUBFixtureTests(unittest.TestCase):
    def test_deterministic_spine_not_manifest_order(self):
        raw=b.build()
        self.assertEqual(raw,b.build())
        self.assertEqual(raw,p.fixture())
        with ZipFile(io.BytesIO(raw)) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(z.namelist()[0],"mimetype")
            self.assertEqual(z.getinfo("mimetype").compress_type, ZIP_STORED)
            self.assertEqual(z.read("mimetype"),b"application/epub+zip")
            ns={"opf":"http://www.idpf.org/2007/opf","dc":"http://purl.org/dc/elements/1.1/"}
            opf=ET.fromstring(z.read("OPS/book.opf"))
            self.assertEqual(opf.find("opf:metadata/dc:title",ns).text,b.TITLE)
            self.assertEqual(opf.find("opf:metadata/dc:creator",ns).text,b.AUTHOR)
            items=opf.findall("opf:manifest/opf:item",ns)
            self.assertEqual([r.attrib["id"] for r in items],["second","nav","first"])
            paths={r.attrib["id"]:r.attrib["href"] for r in items}
            spine=opf.findall("opf:spine/opf:itemref",ns)
            self.assertEqual([r.attrib["idref"] for r in spine if r.attrib.get("linear")!="no"],["first","second"])
            rows=[]
            for r in spine:
                if r.attrib.get("linear")=="no":
                    continue
                doc=ET.fromstring(z.read("OPS/"+paths[r.attrib["idref"]]))
                rows.extend(q.text for q in doc.findall(".//{http://www.w3.org/1999/xhtml}p"))
            self.assertEqual(rows,list(b.PARAGRAPHS))
            self.assertEqual(len(set(rows)),16)
            self.assertTrue(all(len(x)<350 for x in rows))
            self.assertNotIn("SKIP-NAV-D09"," ".join(rows))

    def test_input_contract_is_independent_of_swift(self):
        # Verify the literal expected format in the UI test matches fixture text.
        swift=Path("ci/epub-d09/EPUBRootTests.swift").read_text()
        template=b.PARAGRAPHS[0].replace("01",r"\(n)")
        self.assertIn(template,swift)
        self.assertIn('owned-'+b.TITLE,swift)


if __name__=="__main__":
    unittest.main()
