"""Exact source integration, extraction and independently modelled negatives; not Swift/UI."""
import hashlib,importlib.util,json,re,subprocess as sp,sys,tempfile,unicodedata,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE=Path(sys.argv.pop(1)).resolve()
REF="78e94919ff2500b96f36e271248faf99b0763621"
SHELF="DuoReader/PersonalShelf.swift";HELPER="DuoReader/ChapterSnapshotProvenance.swift"
PRE="088dab4d780cef788362bfbc9e12480e4d0e6d4f4919b47258c79eeb8bb57059"
POST="07e4a1a14886eef10530fd3a55aa1d1faba287a242fdf038b7f57200bab4b2f8"
HELPER_SHA="8726f42a9b9b771f98666673e3a1638a0979a214f9efb880967deb5ad9220983"
PATCH="2d9fb7920f0474c911cf5b655b05f3ce8afc4ff4cb7d1210bec2be1dcdcee00d"
MANIFEST="0c0812a39a485ea7e118cf9a19c05710c9e89532547535857789db70eab0b27e"
MAP="c0bf450514700006fe9cddfbcd65bfe47892ad376084c9fa8196b51a14e40d66"
PRIOR_MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
PRIOR_WORKFLOW=".github/workflows/duo-combined36-d04-purge-exact-filelist.yml"
PRIOR_WORKFLOW_SHA="4740ee70065b1c15b3a093e7550fabae03469897daaa9f358c08867b1bad52a5"
EXTRACT="b62e594981c59bac254946b606ed421a0a6720bd238abd06e272a17b28c0e3e5"
FIXTURE="8367642f54900a73fa62e122916d7cebd54b77b5105c435235c49c4f202891f3"
def sha(b):return hashlib.sha256(b).hexdigest()
def git(root,*args):return sp.check_output(["git","--no-replace-objects","-C",str(root),*args],timeout=90)
def split(text):
    a="struct VolumeSnapshot: Sendable {";b="\n// Begin visible reading"
    assert text.count(a)==text.count(b)==1
    before,remaining=text.split(a,1);snapshot,after=remaining.split(b,1)
    return before,a+snapshot,b+after
def model(metadata,verified,expected,revision,count):
    # Independent model tests are not actual Swift execution.
    if (re.fullmatch(r"[0-9a-f]{64}",verified) is None or verified!=expected or
        revision!="import-1:"+expected or not metadata or len(metadata)>256 or count<=0):return None
    paths=set();ids=set();end=0
    for path,identity,label,lo,hi in metadata:
        p=unicodedata.normalize("NFC",path);i=unicodedata.normalize("NFC",identity)
        if not path or not identity or not label or p in paths or i in ids or not end<=lo<hi<=count:return None
        paths.add(p);ids.add(i);end=hi
    return metadata
def availability(rows,index,current):
    if not current:return "sourceUnavailable"
    return "needsVerifiedDisplay" if rows and any(lo<=index<hi for _,_,_,lo,hi in rows) else "noVerifiedChapter"
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix="e06-chapter-snapshot-");cls.repo=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.repo)],check=True,timeout=90)
        git(cls.repo,"checkout","-q","--detach",REF)
        raw=(cls.repo/"ci/combined36-d04-consumer-draft/manifest.json").read_bytes()
        assert sha(raw)==MANIFEST;cls.m=json.loads(raw)
        assert sha((cls.repo/PRIOR_WORKFLOW).read_bytes())==PRIOR_WORKFLOW_SHA
        cls.m["final"]["DuoReader/LibraryView.swift"]="dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc"
        assert sha(json.dumps(cls.m["final"],sort_keys=True,separators=(",",":")).encode())==PRIOR_MAP
        sp.run([sys.executable,"-I","-B","ci/combined36-purge-filelist-draft/run.py","prepare","--ref",REF],cwd=cls.repo,check=True,timeout=180)
        assert {n:sha((cls.repo/n).read_bytes()) for n in cls.m["final"]}==cls.m["final"]
        cls.before=(cls.repo/SHELF).read_text()
        assert sha(cls.before.encode())==PRE and not (cls.repo/HELPER).exists()
        assert sha((HERE/"chapter-snapshot.patch").read_bytes())==PATCH
        assert sha((HERE/"ChapterSnapshotProvenance.swift").read_bytes())==HELPER_SHA
        assert sha((HERE/"extract_host.py").read_bytes())==EXTRACT
        assert sha((HERE/"ChapterSnapshotChecks.swift").read_bytes())==FIXTURE
        paths={x.split(b"\t",2)[2].decode() for x in git(cls.repo,"apply","--numstat","-z",str(HERE/"chapter-snapshot.patch")).split(b"\0") if x}
        assert paths=={SHELF,HELPER}
        git(cls.repo,"apply","--check","--whitespace=error",str(HERE/"chapter-snapshot.patch"))
        git(cls.repo,"apply","--whitespace=error",str(HERE/"chapter-snapshot.patch"))
        cls.after=(cls.repo/SHELF).read_text()
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_exact_37_scope_and_reverse(self):
        self.assertEqual(len(self.m["final"]),36)
        after={**self.m["final"],SHELF:POST,HELPER:HELPER_SHA}
        self.assertEqual(len(after),37)
        self.assertEqual(sha(json.dumps(after,sort_keys=True,separators=(",",":")).encode()),MAP)
        self.assertEqual({n for n,h in self.m["final"].items() if after[n]!=h},{SHELF})
        for n,h in after.items():self.assertEqual(sha((self.repo/n).read_bytes()),h,n)
        self.assertEqual((self.repo/HELPER).read_bytes(),(HERE/"ChapterSnapshotProvenance.swift").read_bytes())
        git(self.repo,"apply","--reverse","--check",str(HERE/"chapter-snapshot.patch"))
        git(self.repo,"apply","--reverse",str(HERE/"chapter-snapshot.patch"))
        try:self.assertEqual(sha((self.repo/SHELF).read_bytes()),PRE);self.assertFalse((self.repo/HELPER).exists())
        finally:git(self.repo,"apply","--whitespace=error",str(HERE/"chapter-snapshot.patch"))
        git(self.repo,"diff","--check")
    def test_exact_source_digest_and_no_ui_or_record_change(self):
        pre,old,tail=split(self.before);after,new,next_tail=split(self.after)
        self.assertEqual(pre,after);self.assertEqual(tail,next_tail)
        self.assertEqual(old.split("    func capture(",1)[1].split("    func belongs(",1)[0],
                         new.split("    func capture(",1)[1].split("    /// Worker-only",1)[0])
        order=["let bytes = try Data(contentsOf: url)","guard digest == source.digest",
               "try Task.checkCancellation()","let parsed = try ImportedBook.openSnapshot(bytes, named: url)",
               "let chapterSource = ChapterSnapshotProvenance.bind(parsed.chapterProvenance",
               "verifiedDigest: digest, expectedDigest: source.digest, sourceRevision: source.revision",
               "paragraphCount: parsed.paragraphs.count","chapterSource: chapterSource"]
        cursor=-1
        for token in order:
            position=new.find(token,cursor+1);self.assertGreater(position,cursor,token);cursor=position
        method=new.split("func chapterAvailability(",1)[1].split("func belongs(",1)[0]
        self.assertIn("key.utf8.elementsEqual(source.key.utf8), currentURL == source.file",method)
        self.assertIn("guard let chapterSource else { return .noVerifiedChapter }",method)
        self.assertIn("let current = matchesFile(currentURL) && !Task.isCancelled",method)
        self.assertIn("chapterSource.availability(at: paragraph, currentSourceMatches: current)",method)
        for token in ("UserDefaults","record.","save(","FoundationModels","URLSession","generate","Network","download"):
            self.assertNotIn(token,method)
        helper=(HERE/"ChapterSnapshotProvenance.swift").read_text()
        self.assertEqual(re.findall(r"^        case (\w+)",helper,re.M),
                         ["sourceUnavailable","noVerifiedChapter","needsVerifiedDisplay"])
        self.assertIn("digest.elementsEqual(expectedDigest.utf8)",helper)
        self.assertIn("range.lowerBound >= previousEnd",helper)
        self.assertIn("range.upperBound <= paragraphCount",helper)
    def test_actual_extracted_source_and_fixture_scope(self):
        spec=importlib.util.spec_from_file_location("extract",HERE/"extract_host.py")
        m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);files=m.render(self.repo)
        self.assertEqual({n:sha(b) for n,b in files.items()},
          {"ChapterSnapshotProvenance.swift":HELPER_SHA,"CollectionPassagesSource.swift":"9631461b0d81fe468d13fb413dc21fa6fcc72a99f5f491f348219d42b04c62f0",
           "EPUBChapterProvenance.swift":"7039d013e44bb8f8a54ff85a496ddf409084911c79c4681b885dd88764e94f1b",
           "ImportedBook.swift":"160c170de3b04af29d4973af9b025677ac737a592aae5028678f635f21d44e03",
           "ReadingRecord.swift":"fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6",
           "ReadingWindow.swift":"a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff",
           "VolumeSnapshot.swift":"6e883c8fb3a6cd6aa85073f21b6227bb53d95edde573113293587bd7253b55e3"})
        self.assertIn(b"return Self(paragraphs: parsed.paragraphs",files["VolumeSnapshot.swift"])
        self.assertIn(b"func matchesFile",files["VolumeSnapshot.swift"])
        self.assertIn(b'var revision: String { "import-1:" + digest }',files["CollectionPassagesSource.swift"])
        self.assertNotIn(b"struct VolumeText",files["VolumeSnapshot.swift"])
        self.assertNotIn(b"UserDefaults",files["VolumeSnapshot.swift"])
        f=(HERE/"ChapterSnapshotChecks.swift").read_text()
        for token in ("VolumeSnapshot.open(source)","changed[changed.startIndex] ^= 1","== .sourceUnavailable","== .noVerifiedChapter","case .needsVerifiedDisplay","bind([first, repeatedSpan]) == nil","nfc.path.utf8.elementsEqual","try encoder.encode(record)"):
            self.assertIn(token,f)
    def test_independent_policy_negatives(self):
        h="a"*64;r="import-1:"+h
        one=("a.xhtml","a","甲",1,3);two=("b.xhtml","b","乙",4,6)
        good=model([one,two],h,h,r,6);self.assertIsNotNone(good)
        self.assertEqual([availability(good,i,True) for i in (-1,0,1,2,3,4,5,6)],
                         ["noVerifiedChapter","noVerifiedChapter","needsVerifiedDisplay","needsVerifiedDisplay","noVerifiedChapter","needsVerifiedDisplay","needsVerifiedDisplay","noVerifiedChapter"])
        self.assertEqual(availability(good,1,False),"sourceUnavailable")
        for rows in ([one,one],[two,one],[one,("c.xhtml","c","丙",2,4)],[one,("d.xhtml","d","丁",1,3)],
                     [one,("e.xhtml","e","戊",4,7)],[one,("f.xhtml","f","己",4,4)],
                     [("café.xhtml","x","甲",0,1),("cafe\u0301.xhtml","y","乙",1,2)],None):
            self.assertIsNone(model(rows,h,h,r,6),rows)
        self.assertIsNone(model([one],"0"*64,h,r,6));self.assertIsNone(model([one],h,h,"import-2:"+h,6))
if __name__=="__main__":unittest.main()
