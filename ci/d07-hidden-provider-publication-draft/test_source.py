"""D07 new download-only source regression, plus disposable POSIX catalog model."""
import hashlib,io,json,os,sys,tempfile,unittest,types,zipfile
from pathlib import Path
REPO=Path(sys.argv.pop(1))
m=types.ModuleType("verified_d07")
exec(compile(Path(__file__).with_name("verify.py").read_bytes(),"verify.py","exec"),m.__dict__)
class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=m.base(REPO);cls.new=m.transform(cls.old)
        cls.download=cls.new[cls.new.index('    func download(_ source:'):cls.new.index('    nonisolated private static func fetch')]
    def test_exact_source_and_only_download(self):
        self.assertEqual(m.sha(self.new),'44f935ea42dae7f4076f14d0bed0731ee40c9a457a7d1ef4e33a71ec1603f63d')
        self.assertIn('moveItem(at: staged, to: target)',self.old)
        self.assertNotIn('moveItem(at: staged, to: target)',self.download)
        self.assertNotIn('enqueue(target',self.download)
        self.assertIn('incoming.appendingPathComponent("." + name)',self.download)
        self.assertIn('options: .skipsHiddenFiles',self.new)
        self.assertIn('let (url, source, key) = pending.removeFirst()',self.new)
        self.assertIn('source: source, hints: hints',self.new)
    def test_permit_and_ownership_no_suspend(self):
        d=self.download
        i=d.index('cleanupStage = true');j=d.index('guard !locked',i);k=d.index('if let notice = eligibility().notice',j)
        l=d.index('guard let key = IncomingAdmissionKey(staged), active.insert(key).inserted',k)
        end=d.index('pending.append((staged, source, key))',l)
        self.assertNotIn('await',d[i:end]);self.assertIn('cleanupStage = false',d[end:])
        self.assertIn('var cleanupStage = false',d[:i])
        self.assertIn('if cleanupStage { try? FileManager.default.removeItem(at: staged) }',d[:i])
        self.assertEqual(d.count('try await Self.fetch(source, to: staged)'),2)
        self.assertIn('cleanupStage = false\n                    message =',d[l:end])
        self.assertIn('busy = false\n                drain()',d[:i])
    def test_actual_save_and_retry_precondition(self):
        s=self.new
        a=s.index('try JSONEncoder().encode(next).write(to: manifest, options: .atomic)')
        b=s.index('index = next',a)
        c=s.index('catch { message = "保存失败，请检查可用空间。"; return false }',b)
        self.assertLess(a,b);self.assertLess(b,c)
        i=s.index('let incoming = try ArchiveFileCheck.verifyIncoming(url, id: id, file: name)')
        j=s.index('original = try ArchiveFileCheck.verify(root: root, id: id, file: name)',i)
        k=s.index('try ArchiveFileCheck.refillMissing',j)
        l=s.index('if change({ $0.volumes.insert(volume, at: 0) })',k)
        z=s.index('try FileManager.default.removeItem(at: url)',l)
        self.assertLess(i,j);self.assertLess(j,k);self.assertLess(k,l);self.assertLess(l,z)
        self.assertIn('catch ArchiveFileCheck.Failure.missing',s[j:k])
        self.assertIn('ArchiveFileCheck.stillMatchesIncoming(url, proof: staged)',s[k:l])
        self.assertIn('defer { active.remove(key); busy = false; drain() }',s)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def epub(letter):
    raw=io.BytesIO()
    with zipfile.ZipFile(raw,'w',compression=zipfile.ZIP_STORED) as z:
        for name,body in [('mimetype','application/epub+zip'),('META-INF/container.xml','<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'),('book.opf','<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="id">fixture</dc:identifier><dc:title>Fixture</dc:title><dc:language>en</dc:language></metadata><manifest><item id="p" href="p.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="p"/></spine></package>'),('p.xhtml','<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Fixture</title></head><body><p>Self-authored '+letter+'</p></body></html>')]:
            z.writestr(zipfile.ZipInfo(name,(2026,1,1,0,0,0)),body)
    return raw.getvalue()
def visible(folder):return [p for p in folder.iterdir() if not p.name.startswith('.') and p.suffix=='.epub']
def atomic_model(root,manifest,rows,fail):
    temp=root/'.manifest-new'
    temp.write_text(json.dumps(rows,sort_keys=True))
    try:
        # Inject a missing temporary source into the real POSIX replace.
        # This models a failed publication, not Foundation or Swift behavior.
        os.replace(root/'.missing-temp' if fail else temp,manifest)
    finally:
        if temp.exists():temp.unlink()
def admission_model(root,stage,source,fail=False):
    b=stage.read_bytes();key=digest(b);dest=root/(key+'.epub');manifest=root/'catalog.json'
    if dest.exists():
        if digest(dest.read_bytes())!=key:return False
    else:
        # New original publication in this private test only, no overwrite.
        with dest.open('xb') as f:f.write(b)
    rows=json.loads(manifest.read_text())
    try:atomic_model(root,manifest,rows+[dict(id=key,source=source)],fail)
    except FileNotFoundError:return False
    stage.unlink()
    return True
class OwnedFilesystemTests(unittest.TestCase):
    def test_provider_manifest_failure_scan_then_explicit_refetch(self):
        # Isolated synthetic stages, never actual provider/catalog/Swift.
        for hidden in (False,True):
            with self.subTest(hidden=hidden),tempfile.TemporaryDirectory() as d:
                root=Path(d);inc=root/'Incoming';inc.mkdir()
                manifest=root/'catalog.json';old=[dict(id='unrelated',source='local')]
                manifest.write_text(json.dumps(old));original=manifest.read_bytes()
                data=epub('A');source='fixture-source'
                stage=inc/('.first-download.epub' if hidden else 'first-download.epub')
                stage.write_bytes(data);dest=root/(digest(data)+'.epub')
                self.assertFalse(admission_model(root,stage,source,fail=True))
                self.assertEqual(manifest.read_bytes(),original)
                self.assertTrue(stage.exists());self.assertEqual(dest.read_bytes(),data)
                if not hidden:
                    # Old generic collect would discard its BookSource.
                    self.assertEqual(visible(inc),[stage]);continue
                self.assertEqual(visible(inc),[])
                inode=dest.stat().st_ino
                retry=inc/'.second-download.epub';retry.write_bytes(data)
                self.assertTrue(admission_model(root,retry,source))
                self.assertEqual(dest.stat().st_ino,inode)
                self.assertEqual(json.loads(manifest.read_text()),old+[dict(id=digest(data),source=source)])
                self.assertTrue(stage.exists());self.assertFalse(retry.exists())
                self.assertEqual(visible(inc),[])
                local=inc/'ordinary.epub';local.write_bytes(b'local')
                self.assertEqual(visible(inc),[local])
    def test_same_length_tampered_orphan_is_not_replaced(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);inc=root/'Incoming';inc.mkdir()
            manifest=root/'catalog.json';manifest.write_text('[]')
            data=epub('A');changed=epub('B')
            for raw in (data,changed):
                with zipfile.ZipFile(io.BytesIO(raw)) as z:self.assertIsNone(z.testzip())
            a=inc/'.first.epub';a.write_bytes(data)
            self.assertFalse(admission_model(root,a,'fixture-source',fail=True))
            dest=root/(digest(data)+'.epub');dest.write_bytes(changed)
            b=inc/'.retry.epub';b.write_bytes(data)
            self.assertEqual(len(data),len(changed))
            self.assertFalse(admission_model(root,b,'fixture-source'))
            self.assertEqual(dest.read_bytes(),changed)
            self.assertEqual(a.read_bytes(),data);self.assertEqual(b.read_bytes(),data)
            self.assertEqual(manifest.read_text(),'[]');self.assertEqual(visible(inc),[])
if __name__=='__main__':unittest.main()
