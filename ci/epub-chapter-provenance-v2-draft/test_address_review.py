import os,pathlib,subprocess,tempfile,unittest,unicodedata,zipfile,xml.etree.ElementTree as ET
HERE=pathlib.Path(__file__).resolve().parent
REPO=pathlib.Path(os.environ.get('DUO_REPO',HERE.parents[1]))
DRAFT='d740073270f9617cd93fff17e08c9e8aa9b22ce6'
def canon(s): return unicodedata.normalize('NFC',s)
class Tests(unittest.TestCase):
    def test_actual_counterexample(self):
        old=subprocess.check_output(['git','-C',str(REPO),'show',DRAFT+':ci/epub-chapter-provenance-draft/EPUBChapterProvenance.swift'],text=True)
        self.assertIn('parts.first(where: { $0.path == path })',old)
        self.assertIn('Chapter(path: path, spineID: part.id',old)
        nfc='OPS/text/café.xhtml';nfd='OPS/text/cafe\u0301.xhtml'
        self.assertEqual(canon(nfc),canon(nfd));self.assertNotEqual(nfc.encode(),nfd.encode())
        new=(HERE/'EPUBChapterProvenance.swift').read_text()
        self.assertIn('parts.first(where: { $0.path.utf8.elementsEqual(path.utf8) })',new)
        self.assertIn('Chapter(path: part.path, spineID: part.id',new)
        self.assertIn('canonicalParts.insert(part.path).inserted',new)
    def test_actual_zip_address_fixtures(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['python',str(HERE/'make_address_fixtures.py'),tmp],check=True)
            files=sorted(pathlib.Path(tmp).glob('*.epub'));self.assertEqual(len(files),7)
            n={'o':'http://www.idpf.org/2007/opf','h':'http://www.w3.org/1999/xhtml'}
            for file in files:
                with zipfile.ZipFile(file) as z:
                    names=[i.filename for i in z.infolist()]
                    def old_read(path):return z.read(next(i for i in z.infolist() if canon(i.filename)==canon(path)))
                    opf=ET.fromstring(old_read('OPS/book.opf'))
                    manifest={i.get('id'):i.get('href') for i in opf.findall('o:manifest/o:item',n)}
                    # Independent old canonical address selection and new exact lookup model.
                    ids={canon(k):k for k in manifest}
                    ref=opf.findall('o:spine/o:itemref',n)[1].get('idref')
                    part='OPS/'+manifest[ids[canon(ref)]]
                    nav='OPS/'+manifest['nav']
                    toc=ET.fromstring(old_read(nav))
                    target=toc.findall('.//h:a',n)[0].get('href').split('/')[-1]
                    target='OPS/text/'+target
                    self.assertIn('灯塔。'.encode(),old_read(part),file.stem)
                    self.assertEqual(canon(target),canon(part),file.stem)
                    exact_unique=len({name.encode() for name in names})==len(names)
                    canonical_unique=len({canon(name) for name in names})==len(names)
                    exact=(exact_unique and canonical_unique and part in names and nav in names and ref in manifest and target.encode()==part.encode())
                    self.assertFalse(exact,file.stem)
                    if file.stem=='canonical-target-other':
                        self.assertIn('海港。'.encode(),z.read(target));self.assertNotEqual(z.read(target),old_read(part))
    def test_archive_guard_only_optional(self):
        patch=(HERE/'parser.patch').read_text()
        for anchor in ['exact.count < 8192','path.utf8.count <= (2 << 20) - bytes','canonical.insert(path).inserted','verifiedPaths.contains(Data(path.utf8))','exactPaths?.contains(Data(partPath.utf8)) == true','opf.items[itemIndex].key.utf8.elementsEqual(id.utf8)','lexical.utf8.elementsEqual(partPath.utf8)','let bytes = try read(partPath)']:
            self.assertIn(anchor,patch)
        self.assertNotIn('-        guard let entry = archive[path]',patch)
if __name__=='__main__':unittest.main(verbosity=2)
