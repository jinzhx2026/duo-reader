"""Exact actual36 prerequisite, reversible source patch, actual SQLite counterexamples."""
import hashlib, importlib.util, json, os, re, shutil, sqlite3, subprocess as sp, sys, tempfile, unittest
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ACTUAL="78e94919ff2500b96f36e271248faf99b0763621"
TREE="6d0a2ebc1246d6cae466db487b587b5fe17bb7c0"
MAP="29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f"
RUN="ci/combined36-purge-filelist-draft/run.py"
RUN_SHA="727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75"
PATCH_SHA="4eda8ff6d7a704abb31b477ca33cc7607bb87dc287b0d4c039cc313f37eb07c2"
PRE={"DuoReader/CollectionPassages.swift":"6df6cc1f17643bb267c7ae6a97af240bb0fcfcb95b8abed325df3e850e99e3c0",
     "DuoReader/PassageIndex.swift":"96bb584a44f0559ed1a71ba9458a7aee437e261c13b4eb59c48d45ee717b452e"}
POST={"DuoReader/CollectionPassages.swift":"37688dbd42b91c09c7a8f405fcb760badcbdb0bb7471ace3219bc28f2f2f3e68",
      "DuoReader/PassageIndex.swift":"8ecb9882b44ecec8c7380e7820c614e1a8e4c5ff2323f44433c1c957a1f9813d"}
def sha(b):return hashlib.sha256(b).hexdigest()
def git(root,*args):return sp.check_output(["git","--no-replace-objects","-C",str(root),*args],timeout=180,umask=0o022)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)
  clone=cls.root/"clone"
  git(REPO,"clone","-q","--shared","--no-checkout",str(REPO),str(clone))
  git(clone,"checkout","-q","--detach",ACTUAL)
  assert git(clone,"rev-parse",ACTUAL+"^{tree}").decode().strip()==TREE
  assert sha((clone/RUN).read_bytes())==RUN_SHA
  original=Path.cwd()
  try:
   os.chdir(clone)
   spec=importlib.util.spec_from_file_location("actual36",clone/RUN);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
   ctx=m.load(clone,ACTUAL)
   initial,final=ctx[5].reconstruct(clone,ACTUAL)
  finally:os.chdir(original)
  hashes={p:sha(b) for p,b in final.items()}
  assert len(final)==36 and sha(json.dumps(hashes,sort_keys=True,separators=(",",":")).encode())==MAP
  assert {p:hashes[p] for p in PRE}==PRE and not git(clone,"status","--porcelain")
  cls.before={p:final[p] for p in PRE}
  cls.work=cls.root/"patch";cls.work.mkdir()
  for p,b in cls.before.items():
   path=cls.work/p;path.parent.mkdir(exist_ok=True);path.write_bytes(b);path.chmod(0o644)
  patch=HERE/"cold-count.patch"
  assert sha(patch.read_bytes())==PATCH_SHA
  assert {r.split(b"\t",2)[2].decode() for r in git(cls.work,"apply","--numstat","-z",str(patch)).split(b"\0") if r}==set(PRE)
  git(cls.work,"apply","--check","--whitespace=error",str(patch));git(cls.work,"apply","--whitespace=error",str(patch))
  cls.after={p:(cls.work/p).read_bytes() for p in PRE}
  assert {p:sha(b) for p,b in cls.after.items()}==POST
  git(cls.work,"apply","--reverse",str(patch));assert {p:(cls.work/p).read_bytes() for p in PRE}==cls.before
  git(cls.work,"apply",str(patch));assert {p:(cls.work/p).read_bytes() for p in PRE}==cls.after
  cls.old=cls.before["DuoReader/PassageIndex.swift"].decode();cls.new=cls.after["DuoReader/PassageIndex.swift"].decode()
  cls.oldschema=re.findall(r'try execute\("([^"\n]+)"\)',cls.old.split("    deinit")[0])
  cls.newschema=re.findall(r'try execute\("([^"\n]+)"\)',cls.new.split("    deinit")[0])
  cls.oldquery=re.search(r'return try statement\("(SELECT book,MIN\(rev\).*GROUP BY book)"\)',cls.old).group(1)
  cls.newquery=re.search(r'return try statement\("""\n(.*?)\n            """\) \{ stmt in',cls.new,re.S).group(1)
  cls.upsert=re.search(r'try execute\("(INSERT INTO passage_counts.*?)", \[book, revision, String\(paragraphs.count\)\]\)',cls.new).group(1)
  assert len(cls.oldschema)==6 and len(cls.newschema)==7
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def db(self,path,new=True):
  db=sqlite3.connect(path)
  for q in self.newschema if new else self.oldschema:db.execute(q)
  return db
 def seed(self,db,count=True):
  for key,num in (("a",3),("b",2)):
   db.executemany("INSERT INTO passages VALUES(?,?,?,?)",[(key,"rev",i,"OrbitLantern "+key+str(i)) for i in range(num)])
   if count:db.execute(self.upsert,(key,"rev",num))
  db.commit()
 def snap(self,db):
  out={}
  for key,rev,last,rows,low,high,cv,cr in db.execute(self.newquery):
   contiguous=rows>0 and bool(rev) and rev==last and low==0 and high==rows-1
   complete=contiguous and isinstance(cv,str) and cv==rev and type(cr) is int and cr==rows
   out[key]=(rows,contiguous,cv is not None,complete)
  return out
 def test_old_false_positive_after_cold_tail(self):
  path=self.root/"tail.sqlite";db=self.db(path);self.seed(db)
  db.execute("DELETE FROM passages WHERE book='a' AND pos=2");db.commit();db.close()
  db=self.db(path);self.addCleanup(db.close)
  # Old aggregate accepts contiguous 2 rows as expected after process restart.
  old={r[0]:r[1:] for r in db.execute(self.oldquery)}
  self.assertEqual(old["a"],("rev","rev",2,0,1))
  db.execute("INSERT INTO terms(terms,rank) VALUES('integrity-check',1)")
  self.assertEqual(db.execute("SELECT count(*) FROM terms WHERE terms MATCH ?",('"OrbitLantern"',)).fetchone()[0],4)
  self.assertEqual(self.snap(db),{"a":(2,True,True,False),"b":(2,True,True,True)})
  db.execute("INSERT INTO passages VALUES('a','rev',2,'OrbitLantern a2')")
  db.execute(self.upsert,("a","rev",3));self.assertEqual(self.snap(db)["a"],(3,True,True,True))
 def test_legacy_and_orphan(self):
  path=self.root/"legacy.sqlite";db=self.db(path,False);self.seed(db,False)
  db.close();db=self.db(path);self.addCleanup(db.close)
  self.assertEqual(self.snap(db),{"a":(3,True,False,False),"b":(2,True,False,False)})
  db.execute(self.upsert,("a","rev",3));db.execute(self.upsert,("b","rev",2))
  db.execute("DELETE FROM passages WHERE book='a'")
  self.assertEqual(self.snap(db)["a"],(0,False,True,False))
  db.execute("DELETE FROM passage_counts WHERE book='a'")
  self.assertNotIn("a",self.snap(db));self.assertTrue(self.snap(db)["b"][-1])
 def test_wrong_count_revision_and_gaps(self):
  db=self.db(":memory:");self.addCleanup(db.close);self.seed(db)
  db.execute(self.upsert,("a","rev",4));self.assertFalse(self.snap(db)["a"][-1])
  db.execute(self.upsert,("a","other",3));self.assertFalse(self.snap(db)["a"][-1])
  db.execute(self.upsert,("a","rev",3))
  db.execute("DELETE FROM passages WHERE book='a' AND pos=1")
  self.assertFalse(self.snap(db)["a"][-1])
  self.assertTrue(self.snap(db)["b"][-1])
 def test_atomic_rollback(self):
  db=self.db(":memory:");self.addCleanup(db.close);self.seed(db)
  db.execute("CREATE TRIGGER reject_new_count BEFORE UPDATE ON passage_counts WHEN NEW.rows=2 BEGIN SELECT RAISE(ABORT,'synthetic'); END")
  db.commit()
  db.execute("BEGIN IMMEDIATE")
  db.execute("DELETE FROM passages WHERE book='a' AND pos>=2")
  with self.assertRaises(sqlite3.DatabaseError):db.execute(self.upsert,("a","rev",2))
  db.rollback()
  self.assertEqual(self.snap(db)["a"],(3,True,True,True))
  db.execute("BEGIN IMMEDIATE")
  db.execute("DELETE FROM passages WHERE book='a'");db.execute("DELETE FROM passage_counts WHERE book='a'")
  db.rollback();self.assertEqual(self.snap(db)["a"],(3,True,True,True))
 def test_exact_source_contract(self):
  worker=self.after["DuoReader/CollectionPassages.swift"].decode()
  self.assertIn("$0.complete && $0.revision == source.revision",worker)
  self.assertIn("let actual, actual.complete, actual.revision == source.revision",worker)
  self.assertIn("expected != nil || (actual.hasCount && !actual.complete)",worker)
  self.assertIn("if indexed, let current { return current.rows }",worker)
  self.assertIn("guard id == source.digest else",worker)
  self.assertEqual(worker.split("    func original(",1)[1], self.before["DuoReader/CollectionPassages.swift"].decode().split("    func original(",1)[1])
  self.assertEqual(self.new.split("    func text(for hit:",1)[1],self.old.split("    func text(for hit:",1)[1]) # prior FTS, retry and selection exact unchanged
  replace=self.new.split("    func replace(",1)[1].split("    func remove(",1)[0]
  self.assertLess(replace.index("BEGIN IMMEDIATE"),replace.index(self.upsert))
  self.assertLess(replace.index(self.upsert),replace.index('try execute("COMMIT")'))
  remove=self.new.split("    func remove(",1)[1].split("    func text(",1)[0]
  self.assertLess(remove.index("BEGIN IMMEDIATE"),remove.index("DELETE FROM passage_counts"))
  self.assertLess(remove.index("DELETE FROM passage_counts"),remove.index('try execute("COMMIT")'))
  self.assertIn("ROLLBACK",remove)
 @unittest.skipUnless(sys.platform=="darwin" and shutil.which("swiftc"),"Apple swiftc unavailable; no Swift execution")
 def test_actual_swift(self):
  binary=self.root/"cold-count"
  sp.run(["swiftc","-swift-version","5",*(str(self.work/p) for p in PRE),str(HERE/"ColdCountCheck.swift"),"-lsqlite3","-o",str(binary)],check=True,timeout=180)
  sp.run([binary],check=True,timeout=90)
if __name__=="__main__":
 REPO=Path(sys.argv.pop(1)).resolve();unittest.main()
