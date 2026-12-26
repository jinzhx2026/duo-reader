"""Exact patch/source checks + actual SQLite synthetic derived row reproduction.
Swift executable uses real worker/index and synthetic TXT parser when macOS swiftc is available.
"""
import hashlib
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess as sp
import sys
import tempfile
import unittest
BASE="1cede001a6f0767e31b81f4980e47b206ff31c60"
PINS={"CollectionPassages.swift":"766d0d15a708c68fa046060d8f059cabae3c05aae7839dbe0f306158c6c6b8b9",
      "PassageIndex.swift":"5db1ed90890aca47a31d685c53af933d2388a45a4fd6483c955602ac3ca3c653"}
DRAFT=Path(__file__).resolve().parent

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);src=cls.root/"DuoReader";src.mkdir()
        cls.before={}
        for name,sha in PINS.items():
            data=sp.check_output(["git","-C",str(REPO),"show",BASE+":DuoReader/"+name])
            assert hashlib.sha256(data).hexdigest()==sha,name
            cls.before[name]=data.decode();(src/name).write_bytes(data)
        p=DRAFT/"index-lifecycle.patch"
        sp.run(["git","apply","--check",str(p)],cwd=cls.root,check=True)
        sp.run(["git","apply",str(p)],cwd=cls.root,check=True)
        cls.after={name:(src/name).read_text() for name in PINS}
        # Actual SQL extracted from original initializer and new aggregate.
        cls.schema=re.findall(r'try execute\("([^"\n]+)"\)',cls.before["PassageIndex.swift"].split("    deinit")[0])
        assert len(cls.schema)==6,cls.schema
        cls.query=re.search(r'return try statement\("(SELECT book,MIN\(rev\).*GROUP BY book)"\)',cls.after["PassageIndex.swift"]).group(1)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def db(self,path):
        conn=sqlite3.connect(path)
        for sql in self.schema:conn.execute(sql)
        return conn
    def setup(self,conn):
        for key,num in (("a",3),("b",2)):
            conn.executemany("INSERT INTO passages(book,rev,pos,body) VALUES(?,?,?,?)",
                             [(key,"rev",i,"OrbitLantern "+key+str(i)) for i in range(num)])
        conn.commit()
    def snapshots(self,conn):
        # Directly executes exact new SQL; interpret values as source Swift
        # explicitly does. Not an execution of the Swift actor itself.
        return {book:(rev,rows,bool(rev and rev==last and low==0 and high==rows-1))
                for book,rev,last,rows,low,high in conn.execute(self.query)}
    def test_scope_and_actual_worker_guard(self):
        patch=(DRAFT/"index-lifecycle.patch").read_text()
        paths=re.findall(r"(?m)^diff --git a/DuoReader/(.+) b/DuoReader/\1$",patch)
        self.assertEqual(set(paths),set(PINS));self.assertEqual(len(paths),2)
        text=self.after["CollectionPassages.swift"]
        self.assertIn("let snapshots = try db.snapshots()",text)
        self.assertIn("actual.rows == expected.rows",text)
        self.assertIn("actual.contiguous, actual.revision == source.revision",text)
        self.assertIn("let expected = verified[key]\n            let actual = snapshots[key]",text)
        self.assertIn("if let actual, !actual.contiguous || actual.revision != source.revision || expected != nil {",text)
        self.assertIn("verified[key] = nil",text)
        self.assertIn("unavailable += 1",text)
        self.assertNotIn("if snapshots[key] != nil { try db.remove(book: key) }",text.split("    func search(",1)[1].split("    func original(",1)[0])
        self.assertIn("if !force && indexed && verified[key]?.stamp == stamp { continue }",text)
        self.assertIn("if indexed, let current { return current.rows }",text)
        self.assertEqual(self.before["CollectionPassages.swift"].split("    func original(",1)[1],text.split("    func original(",1)[1])
        self.assertNotIn("CollectionStore",paths)
    def test_missing_file_is_empty_derived_not_empty_corpus(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"index.sqlite"
            db=self.db(path);self.setup(db);self.assertEqual(self.snapshots(db),{"a":("rev",3,True),"b":("rev",2,True)})
            db.close();path.unlink()
            db=self.db(path)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM passages").fetchone()[0],0)
            self.assertEqual(self.snapshots(db),{})
            # Actual FTS query returns zero here. Process-local source stamps
            # can remain intact: missing snapshot must be unavailable, not 0/0.
            self.assertEqual(db.execute("SELECT count(*) FROM terms WHERE terms MATCH ?",('"OrbitLantern"',)).fetchone()[0],0)
            db.close()
    def test_partial_same_revision_and_wrong_revision(self):
        db=self.db(":memory:");self.addCleanup(db.close);self.setup(db)
        db.execute("DELETE FROM passages WHERE book='a' AND pos=2")
        self.assertEqual(self.snapshots(db)["a"],("rev",2,True)) # prior 3 detects loss
        db.execute("INSERT INTO passages VALUES('a','rev',2,'OrbitLantern A3')")
        db.execute("DELETE FROM passages WHERE book='a' AND pos=1")
        self.assertEqual(self.snapshots(db)["a"],("rev",2,False)) # internal gap
        db.execute("INSERT INTO passages VALUES('a','rev',1,'OrbitLantern A2')")
        db.execute("UPDATE passages SET rev='obsolete' WHERE book='a' AND pos=1")
        self.assertFalse(self.snapshots(db)["a"][2]) # mixed revision
        self.assertEqual(self.snapshots(db)["b"],("rev",2,True))
        db.execute("DELETE FROM passages WHERE book='a'")
        self.assertEqual(self.snapshots(db),{"b":("rev",2,True)})
        self.assertEqual(db.execute("SELECT count(*) FROM terms WHERE terms MATCH ?",('"OrbitLantern"',)).fetchone()[0],2)
    def test_cold_unverified_healthy_cache_preserved_by_guard(self):
        db=self.db(":memory:");self.addCleanup(db.close);self.setup(db)
        before=self.snapshots(db)
        # Execute actual aggregate, then check the exact guard's boolean
        # decision for this metadata with no prior process-local witness.
        expected=None
        for key,(revision,rows,contiguous) in before.items():
            self.assertTrue(contiguous and revision=="rev")
            remove=(not contiguous or revision!="rev" or expected is not None)
            self.assertFalse(remove)
            if remove:db.execute("DELETE FROM passages WHERE book=?",(key,))
        self.assertEqual(self.snapshots(db),before)
        self.assertEqual(db.execute("SELECT count(*) FROM terms WHERE terms MATCH ?",('"OrbitLantern"',)).fetchone()[0],5)
        # Wrong/mixed/gapped rows are independently invalid even while unknown.
        db.execute("UPDATE passages SET rev='obsolete' WHERE book='a' AND pos=1")
        revision,rows,contiguous=self.snapshots(db)["a"]
        self.assertTrue(not contiguous or revision!="rev" or expected is not None)
    def test_original_query_schema_and_cancel_unchanged(self):
        old=self.before["PassageIndex.swift"];new=self.after["PassageIndex.swift"]
        self.assertEqual(old.split("    /// Complete ordered snapshot.",1)[1],new.split("    /// Complete ordered snapshot.",1)[1])
        self.assertIn("sqlite3_progress_handler(db, 1000, { _ in Task.isCancelled ? 1 : 0 }, nil)",new)
        self.assertIn("defer { sqlite3_progress_handler(db, 0, nil, nil) }",new)
    @unittest.skipUnless(sys.platform=="darwin" and shutil.which("swiftc"),"Apple swiftc/CryptoKit/Darwin unavailable; actual worker test not run")
    def test_actual_swift_worker(self):
        binary=self.root/"index-lifecycle-check"
        sp.run(["swiftc","-swift-version","5",str(self.root/"DuoReader/CollectionPassages.swift"),
                str(self.root/"DuoReader/PassageIndex.swift"),str(DRAFT/"IndexLifecycleCheck.swift"),
                "-lsqlite3","-o",str(binary)],check=True,timeout=120)
        sp.run([str(binary)],check=True,timeout=30)
if __name__=="__main__":
    REPO=Path(sys.argv.pop(1)).resolve();unittest.main()
