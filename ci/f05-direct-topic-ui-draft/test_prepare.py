"""Exact source-only diagnostic route tests; no native or recording."""
import io,json,subprocess as sp,tempfile,unittest,uuid,zipfile
from pathlib import Path
import prepare as p
REPO=Path.cwd().resolve();REF=p.git(REPO,'rev-parse','HEAD').decode().strip()
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rows,cls.manifest=p.render(REPO,REF)
    def test_actual_source_map_and_test_case(self):
        self.assertEqual(len(self.rows),134);self.assertEqual(self.manifest['case'],p.CASE);self.assertEqual(self.manifest['diagnosticDelta'],p.POST);self.assertEqual(len(self.manifest['productF05_37']),37);self.assertEqual(p.mapsha(self.manifest['productF05_37']),p.NEW_MAP)
        self.assertEqual(list(self.manifest['fixtureOriginals']),list(p.ORIGINALS));self.assertEqual(len(set(p.ORIGINALS)),3)
        self.assertIn(b'IsolatedF05TopicSource',self.rows[p.STORE]);self.assertIn(b'F05DirectTopicFixture().environmentObject(collection)',self.rows[p.APP]);self.assertIn(b'F05DirectTopicFault(store: citationStore)',self.rows[p.STAR])
        self.assertEqual(p.sha(self.rows[p.HELPER]),p.PINS[p.SOURCE+'/AtlasTopicSourceRoute.swift'])
        text=self.rows[p.TEST].decode();self.assertIn('func testDirectSourceChooser()',text)
        for digest in p.ORIGINALS[:2]:self.assertIn('atlas-topic-source-owned.'+digest+'-0',text)
        for token in ('atlas-topic-sources','atlas-topic-sources-close','topic-unavailable','f05-topic-fixture-restore','f05-direct-progress-verified','atlas-focus-back','航迹（同名藏书 1）','航迹（同名藏书 2）'):
            self.assertIn(token,text)
        self.assertNotIn('tap("atlas-next")',text);self.assertNotIn('tap("source-1")',text);self.assertNotIn('coordinate(',text)
        self.assertIn('precondition(current == old',self.rows[p.FIXTURE].decode());self.assertIn('Read-only direct topic chooser entered reader',self.rows[p.FIXTURE].decode())
        with tempfile.TemporaryDirectory() as d:
            build=Path(d).resolve()/'build';u=str(uuid.uuid4()).upper();cmd=p.command_plan(build,u,Path(d)/'native.xcresult')
            self.assertEqual(len(cmd),3);self.assertEqual([x for x in cmd[2] if x.startswith('-only-testing:')],['-only-testing:'+p.CASE])
    def test_exact_deterministic_epub_pair_and_targeted_replacement(self):
        e=p.module(REPO,REF,p.F04,'f05_test_exact_epub');a=e.epub(['灯塔与航线记录北岸。','夏日旧笺。']);b=e.epub(['灯塔与航线记录南岸。','夏日旧笺。']);c=e.epub(['灯塔与航线记录南岸。','冬日旧笺。'])
        self.assertEqual(tuple(p.sha(v) for v in (a,b,c)),p.ORIGINALS);self.assertEqual(len(b),len(c));self.assertNotEqual(b,c)
        with zipfile.ZipFile(io.BytesIO(b)) as z,zipfile.ZipFile(io.BytesIO(c)) as w:
            self.assertEqual(z.namelist(),w.namelist())
            self.assertEqual([n for n in z.namelist() if z.read(n)!=w.read(n)],['page.xhtml'])
            self.assertIn('灯塔与航线记录南岸。'.encode(),z.read('page.xhtml'));self.assertIn('灯塔与航线记录南岸。'.encode(),w.read('page.xhtml'))
        self.assertIn(b'paragraphs[0] == original[0]',self.rows[p.FIXTURE])
    def test_prepared_exact_files_and_replay_manifest_json(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d).resolve()/'build';m=p.prepare(REPO,dest)
            self.assertEqual(json.loads((dest/'source-manifest.json').read_text()),m)
            self.assertEqual({str(x.relative_to(dest)):p.sha(x.read_bytes()) for x in dest.rglob('*') if x.is_file() and x.name!='source-manifest.json'},m['sourceSHA256'])
            self.assertEqual(len(m['sourceSHA256']),134)
            with self.assertRaises(ValueError):p.prepare(REPO,dest)
if __name__=='__main__':unittest.main()
