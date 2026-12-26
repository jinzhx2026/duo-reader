import hashlib, os, pathlib, subprocess, tempfile, unittest, zipfile, xml.etree.ElementTree as ET
HERE=pathlib.Path(__file__).resolve().parent
REPO=pathlib.Path(os.environ.get("DUO_REPO",HERE.parents[1]))
def original(path):
    return subprocess.check_output(['git','-C',str(REPO),'show','1cede001:'+path])
class Checks(unittest.TestCase):
    def test_exact_patch(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=pathlib.Path(tmp)/'DuoReader';d.mkdir()
            (d/'ImportedBook.swift').write_bytes(original('DuoReader/ImportedBook.swift'))
            subprocess.run(['git','apply','--check',str(HERE/'parser.patch')],cwd=tmp,check=True)
            subprocess.run(['git','apply',str(HERE/'parser.patch')],cwd=tmp,check=True)
            self.assertEqual(sorted(p.name for p in d.iterdir()),['EPUBChapterProvenance.swift','ImportedBook.swift'])
            self.assertEqual((d/'EPUBChapterProvenance.swift').read_bytes(),(HERE/'EPUBChapterProvenance.swift').read_bytes())
            old=original('DuoReader/ImportedBook.swift').decode()
            new=(d/'ImportedBook.swift').read_text()
            # Exact normalization body, existing digest/file logic, XML text flush and DOCX parser retained.
            def between(s,a,b): return s[s.index(a):s.index(b,s.index(a))]
            self.assertEqual(between(old,'            let trimmed = block','        guard !paragraphs.isEmpty'),between(new,'            let trimmed = block','        guard !paragraphs.isEmpty'))
            self.assertEqual(between(old,'    private func flush()','    func parser(_ parser:'),between(new,'    private func flush()','    func parser(_ parser:'))
            self.assertEqual(old[old.index('// DOCX subset:'):],new[new.index('// DOCX subset:'):])
            self.assertIn('if snapshot != nil, !opf.duplicateItemID, opf.navItems.count == 1',new)
            self.assertIn('var navBudget = 1 << 20',new)
            self.assertIn('var chapterScanBudget = 4 << 20',new)
            self.assertIn('let bytes = try read(partPath)',new)
    def test_metadata_policy(self):
        s=(HERE/'EPUBChapterProvenance.swift').read_text()
        for anchor in ['part.explicitlyChapter','seenParts.insert(Data(part.path.utf8)).inserted','canonicalParts.insert(part.path).inserted','used.insert(Data(path.utf8)).inserted','path.utf8.elementsEqual(path.utf8)','part.paragraphs.lowerBound >= lastEnd','scan.tocCount == 1','scan.chapterMarkers == 1','types == ["chapter"]','!value.contains("#")','parser.shouldResolveExternalEntities = false','case "..":','a["xml:base"]']:
            self.assertIn(anchor,s)
        for forbidden in ['UserDefaults','ReadingRecord','URLSession','FileManager','SHA256']:
            self.assertNotIn(forbidden,s)
    def test_synthetic_archive_parity(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['python',str(HERE/'make_fixtures.py'),tmp],check=True)
            paths=list(pathlib.Path(tmp).glob('*.epub'));self.assertEqual(len(paths),12)
            def rows(path):
                # Independent narrow fixture model: all body direct p/h1, same original normalized block order.
                with zipfile.ZipFile(path) as z:
                    ns={'o':'http://www.idpf.org/2007/opf','h':'http://www.w3.org/1999/xhtml'}
                    opf=ET.fromstring(z.read('OPS/book.opf'))
                    ids={i.get('id'):i.get('href') for i in opf.findall('o:manifest/o:item',ns)}
                    out=[]
                    for ref in opf.findall('o:spine/o:itemref',ns):
                        doc=ET.fromstring(z.read('OPS/'+ids[ref.get('idref')]))
                        body=doc.find('h:body',ns)
                        for el in body.iter():
                            if el.tag.split('}')[-1] not in ('h1','p'):continue
                            text=' '.join(''.join(el.itertext()).split())
                            while text:
                                prefix=text[:350]
                                end=len(prefix)
                                if len(prefix)<len(text):
                                    for i in range(len(prefix)-1,max(-1,len(prefix)-231),-1):
                                        if prefix[i].isspace() or prefix[i] in '。！？.?!،，；।':
                                            end=i+1;break
                                out.append(text[:end].strip());text=text[end:].strip()
                    return out
            expected=['封面说明。','第一章','灯塔。 潮汐。','甲'*350,'甲'*10+'。','第二章','海风。']
            for p in paths:
                self.assertEqual(rows(p),expected + expected[1:5] if p.stem=='duplicate-spine' else expected,p.stem)
                with zipfile.ZipFile(p) as z:self.assertIsNone(z.testzip())
    def test_fixture_navigation_semantics_independent(self):
        import posixpath
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['python',str(HERE/'make_fixtures.py'),tmp],check=True)
            def map_fixture(path):
                with zipfile.ZipFile(path) as z:
                    n={'o':'http://www.idpf.org/2007/opf','h':'http://www.w3.org/1999/xhtml'}
                    typ='{http://www.idpf.org/2007/ops}type'
                    opf=ET.fromstring(z.read('OPS/book.opf'))
                    items=opf.findall('o:manifest/o:item',n)
                    ids=[i.get('id') for i in items]
                    if len(ids)!=len(set(ids)):return None
                    paths={i.get('id'):i.get('href') for i in items}
                    navs=[i.get('href') for i in items if 'nav' in i.get('properties','').split()]
                    if len(navs)!=1:return None
                    spine=[paths[i.get('idref')] for i in opf.findall('o:spine/o:itemref',n)]
                    if len(spine)!=len(set(spine)):return None
                    chapters=[]
                    for rel in spine:
                        page=ET.fromstring(z.read('OPS/'+rel));body=page.find('h:body',n)
                        markers=[x for x in page.iter() if 'chapter' in x.get(typ,'').split()]
                        if markers:
                            if markers!=[body] or body.get(typ)!='chapter':return None
                            chapters.append('OPS/'+rel)
                    navpath='OPS/'+navs[0]; nav=ET.fromstring(z.read(navpath))
                    tocs=[x for x in nav.iter() if x.tag.endswith('}nav') and 'toc' in x.get(typ,'').split()]
                    if len(tocs)!=1:return None
                    lists=tocs[0].findall('h:ol',n)
                    if len(lists)!=1 or len(list(tocs[0].iter('{'+n['h']+'}ol')))!=1:return None
                    targets=[]
                    for li in lists[0].findall('h:li',n):
                        a=li.findall('h:a',n)
                        if len(a)!=1:return None
                        link=a[0].get('href','')
                        if not link or any(x in link for x in '#%?:\\') or link.startswith('/'):return None
                        target=posixpath.normpath(posixpath.join(posixpath.dirname(navpath),link))
                        targets.append(target)
                    return targets if targets==chapters and targets else None
            for p in pathlib.Path(tmp).glob('*.epub'):
                self.assertEqual(map_fixture(p),['OPS/text/a.xhtml','OPS/text/b.xhtml'] if p.stem=='valid' else None,p.stem)
    def test_digest_boundary_existing(self):
        s=original('DuoReader/PersonalShelf.swift').decode()
        self.assertIn('struct VolumeSnapshot: Sendable',s)
        self.assertIn('source.matchesFile(url)',s)
        # No metadata persistence/reading record change in patch scope.
        patch=(HERE/'parser.patch').read_text()
        self.assertNotIn('--- a/DuoReader/ReadingRecord.swift',patch)
        self.assertNotIn('--- a/DuoReader/CollectionStore.swift',patch)
if __name__=='__main__':unittest.main(verbosity=2)
