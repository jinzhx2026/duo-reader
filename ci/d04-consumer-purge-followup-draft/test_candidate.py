"""Exact 36-source reconstruction and deterministic D04 consumer route truth table."""
import argparse,hashlib,itertools,json,re,subprocess as sp,tempfile,unittest,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
REF="d72dc1d11caea608b84f4da52fc38a77b97fc023"
PRODUCT="DuoReader/LibraryView.swift"
PRE="1e1bf8f9d025257238b8bf4fc1aa8ca2083459dc7b5b9034b525d2ff0dc78826"
POST="dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc"
PATCH="832670915a381d88e2a4cbdc37c766addf4237c2e11d82023b611a76747e3a0d"
MANIFEST="0c0812a39a485ea7e118cf9a19c05710c9e89532547535857789db70eab0b27e"
SOURCE=Path(sys.argv.pop(1)).resolve()
def sha(b):return hashlib.sha256(b).hexdigest()
def git(root,*a):return sp.check_output(["git","--no-replace-objects","-C",str(root),*a],timeout=60)
def block(text,a,b):
    if text.count(a)!=1:raise RuntimeError("exact source anchor")
    return text.split(a,1)[1].split(b,1)[0]
def gate(text):
    sheet=block(text,'.sheet(isPresented: $personalOpen, onDismiss: {','PersonalShelfView(readPassage:')
    cond=re.search(r'else if (beforeEdit != collection.revision.*?) \{',sheet)
    if cond is None:raise RuntimeError("actual dismiss condition missing")
    return cond[1],sheet
def evaluate(condition,changed,cue,focus,stale):
    # Evaluate only the exact Swift boolean expression extracted from the
    # prepared source. No inferred SwiftUI behavior or duplicated action.
    expr=condition.replace("beforeEdit != collection.revision","changed").replace("!collection.cue.isEmpty","cue").replace("collection.focus == nil","not focus").replace("stalePersonalRack","stale").replace("&&"," and ").replace("||"," or ")
    if re.fullmatch(r"[a-z ()]+",expr) is None:raise RuntimeError("unexpected source expression")
    return bool(eval(expr,{"__builtins__":{}},{"changed":changed,"cue":cue,"focus":focus,"stale":stale}))
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory(prefix="d04-consumer-purge-source-");cls.root=Path(cls.tmp.name)/"repo"
        sp.run(["git","clone","-q","--shared","--no-checkout",str(SOURCE),str(cls.root)],check=True,timeout=90)
        git(cls.root,"checkout","-q","--detach",REF)
        p=cls.root/"ci/combined36-d04-consumer-draft/manifest.json"
        assert sha(p.read_bytes())==MANIFEST
        cls.m=json.loads(p.read_bytes())
        sp.run(["python3","-I","-B","ci/combined36-compile-draft/run.py","prepare","--ref",REF],cwd=cls.root,check=True,timeout=180)
        cls.before=(cls.root/PRODUCT).read_text();assert sha(cls.before.encode())==PRE
        cls.collection=(cls.root/"DuoReader/CollectionStore.swift").read_text()
        cls.personal=(cls.root/"DuoReader/PersonalShelf.swift").read_text()
        assert sha((HERE/"consumer-purge.patch").read_bytes())==PATCH
        git(cls.root,"apply","--check","--whitespace=error",str(HERE/"consumer-purge.patch"))
        git(cls.root,"apply","--whitespace=error",str(HERE/"consumer-purge.patch"))
        cls.after=(cls.root/PRODUCT).read_text()
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_exact36_preserved_scope_and_reversible(self):
        self.assertEqual(len(self.m["final"]),36);self.assertEqual(sha(self.after.encode()),POST)
        new={**self.m["final"],PRODUCT:POST}
        self.assertEqual({n for n,h in new.items() if h!=self.m["final"][n]},{PRODUCT})
        for n,h in new.items():self.assertEqual(sha((self.root/n).read_bytes()),h)
        git(self.root,"apply","--reverse","--check",str(HERE/"consumer-purge.patch"))
        git(self.root,"apply","--reverse",str(HERE/"consumer-purge.patch"))
        try:self.assertEqual(sha((self.root/PRODUCT).read_bytes()),PRE)
        finally:git(self.root,"apply","--whitespace=error",str(HERE/"consumer-purge.patch"))
        git(self.root,"diff","--check")
    def test_actual_reachable_archive_purge_clears_cue_before_outer_dismiss(self):
        archive=block(self.collection,"mutating func archive(_ ids: Set<String>) {","mutating func recover")
        self.assertIn("volumes.removeAll",archive);self.assertIn("removed = entries + bin",archive)
        arrange=block(self.collection,"private func arrange() {","@Published private(set) var focus")
        self.assertIn("revision += 1",arrange);self.assertIn("racks = HallRack.layout(index)",arrange)
        layout=block(self.collection,"static func layout(_ index: CollectionIndex)","// Physical coordinates")
        self.assertIn("Dictionary(grouping: index.volumes, by: \\.group)",layout)
        self.assertIn("let count = grouped[group.id]?.count ?? 0",layout)
        self.assertIn("to: count, by: 6",layout)
        change=block(self.collection,"func change(_ edit: (inout CollectionIndex) -> Void) -> Bool {","func url(_ volume")
        self.assertRegex(change,r'arrange\(\)\s+focus = nil\s+cue = ""')
        self.assertIn("previous.volumes.count > next.volumes.count",change)
        self.assertIn("priorDirectory.removalFocus",change)
        self.assertIn('cue = "移出 · "',change)
        self.assertNotIn("next.bin",change);self.assertNotIn("next.removed",change)
        purge=block(self.collection,"func purge(_ book: OwnedVolume) -> Bool {","func receive(_ urls")
        self.assertIn("change({ $0.removed = prior.filter { $0.id != book.id } })",purge)
        self.assertIn("!index.volumes.contains(where:",purge)
        self.assertIn("if store.archive(ids)",self.personal)
        self.assertIn('NavigationLink {\n                RecycleList',self.personal)
        self.assertIn('accessibilityIdentifier("collection-trash")',self.personal)
        self.assertIn("if store.purge(book) { forget(book) }",self.personal)
        self.assertIn('CollectionBack(title: "回收站")',self.personal)
        old,_=gate(self.before);new,_=gate(self.after)
        # Exact reachable sequence: B archive changes revision, B disappears,
        # subsequent bin-only purge changes revision and clears focus/cue.
        self.assertFalse(evaluate(old,True,False,False,True))
        self.assertTrue(evaluate(new,True,False,False,True))
    def test_truth_table_only_new_unfocused_stale_empty_cue_route(self):
        old,old_sheet=gate(self.before);new,sheet=gate(self.after)
        changed_rows=[]
        for changed,cue,focus,stale in itertools.product((False,True),repeat=4):
            old_result=evaluate(old,changed,cue,focus,stale)
            new_result=evaluate(new,changed,cue,focus,stale)
            if old_result!=new_result:changed_rows.append((changed,cue,focus,stale,old_result,new_result))
        self.assertEqual(changed_rows,[(True,False,False,True,False,True)])
        self.assertIn("if let direction = collection.focus { visit(direction) }",sheet)
        self.assertIn("else if stalePersonalRack {",sheet);self.assertIn("stopRotation()",sheet)
        self.assertIn("if !collection.cue.isEmpty { plaqueCue = collection.cue }",sheet)
        self.assertIn("else if resumePersonalTour && autoTour && !reduceMotion",sheet)
        self.assertLess(sheet.index("if importAfterShelf"),sheet.index("defer { beforePersonalRack = nil }"))
        self.assertLess(sheet.index("if let book = personalSelection"),sheet.index("else if beforeEdit"))
        self.assertIn("let stalePersonalRack = section != nil && (beforePersonalRack == nil || selectedRackIdentity != beforePersonalRack)",sheet)
if __name__=="__main__":unittest.main()
