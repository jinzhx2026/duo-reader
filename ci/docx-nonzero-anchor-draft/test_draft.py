import io,zipfile,unittest,xml.etree.ElementTree as ET
from pathlib import Path
import fixture as f
import source as s
class Draft(unittest.TestCase):
    def test_exact_distinct_original_payload(self):
        raw=f.original();derived=f.build(raw)
        self.assertEqual(f.sha(derived),f.DIGEST)
        self.assertEqual(derived,f.build(raw)); self.assertNotEqual(f.sha(raw),f.DIGEST)
        with zipfile.ZipFile(io.BytesIO(raw)) as a,zipfile.ZipFile(io.BytesIO(derived)) as b:
            self.assertEqual(a.namelist(),b.namelist());self.assertIsNone(b.testzip())
            for name in a.namelist():
                if name!=f.DOC:self.assertEqual(a.read(name),b.read(name))
            ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
            root=ET.fromstring(b.read(f.DOC));body=root.find('w:body',ns)
            inserted=list(body)[-19:-1]
            self.assertEqual(tuple(''.join(t.text or '' for t in p.findall('.//w:t',ns)) for p in inserted),f.ROWS)
            self.assertEqual(len(set(f.ROWS)),18);self.assertEqual(len(f.EXPECTED),29)
        with self.assertRaises(ValueError):f.build(raw+b'x')
    def test_normal_real_route_and_no_reopen_scroll(self):
        rows=s.sources(Path.cwd());ui=rows['DOCXRootTests.swift']
        self.assertIn('pick(reader, "reader", returned: owned)',ui)
        self.assertIn('tap(reader.buttons["personal-shelf"], "docx-reopen-inventory")',ui)
        self.assertIn('tap(reader.buttons["owned-close"], "docx-close")',ui)
        self.assertNotIn('swipeUp',ui.split('tap(owned, "docx-reopen")',1)[1])
        self.assertIn('HarborAnchor.docx',rows['Courier.swift'])
        self.assertIn('HarborAnchor.docx',rows['project.yml'])
        self.assertNotIn('launchArguments',ui)
    def test_observation_no_behavior_call(self):
        raw=Path('DuoReader/PersonalShelf.swift').read_bytes()
        result=s.observe(raw)
        self.assertEqual(result.count('keep('),raw.decode().count('keep('))
        self.assertEqual(result.count('scrollTo('),raw.decode().count('scrollTo('))
        self.assertIn('requestedParagraph == nil',result)
        self.assertIn('requestedParagraph == i',result)
        self.assertIn(f.DIGEST+'.docx',result)
        with self.assertRaises(ValueError):s.observe(raw+b'\n')
if __name__=='__main__':unittest.main()
