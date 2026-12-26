"""Actual SQLite FTS5 synthetic reproduction and exact layered Swift checks."""
import hashlib
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess as sp
import sys
import tempfile
import unittest
BASE="d740073270f9617cd93fff17e08c9e8aa9b22ce6"
PINS={"PassageIndex.swift":"80553af1afb2c279ac5e79f21f2fb3786c0515985402ebdfdfcc78a763a9ea47",
      "CollectionPassages.swift":"c2e7298f8b83f27f7dd8086bf16edafa909152144b106f116f0fa8e11bad9350"}
LIFECYCLE="25c99913dc8b7f0b3ec9ea2a1e19346da97e5e844431e17ba2d9f88ce2831138"
DRAFT=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);d=cls.root/"DuoReader";d.mkdir()
        for name in PINS:
            (d/name).write_bytes(sp.check_output(["git","-C",str(REPO),"show",BASE+":DuoReader/"+name]))
        data=sp.check_output(["git","-C",str(REPO),"show",BASE+":ci/index-lifecycle-draft/index-lifecycle.patch"])
        assert hashlib.sha256(data).hexdigest()==LIFECYCLE
        layer=cls.root/"base.patch";layer.write_bytes(data)
        sp.run(["git","apply","--check",str(layer)],cwd=cls.root,check=True)
        sp.run(["git","apply",str(layer)],cwd=cls.root,check=True)
        cls.before={}
        for name,sha in PINS.items():
            raw=(d/name).read_bytes();assert hashlib.sha256(raw).hexdigest()==sha,name
            cls.before[name]=raw.decode()
        patch=DRAFT/"terms-integrity.patch"
        sp.run(["git","apply","--check",str(patch)],cwd=cls.root,check=True)
        sp.run(["git","apply",str(patch)],cwd=cls.root,check=True)
        cls.after={name:(d/name).read_text() for name in PINS}
        cls.schema=re.findall(r'try execute\("([^"\n]+)"\)',cls.before["PassageIndex.swift"].split("    deinit")[0])
        assert len(cls.schema)==6
        cls.integrity=re.search(r'try statement\("(INSERT INTO terms\(terms,rank\) VALUES\(\'integrity-check\',1\))"\)',cls.after["PassageIndex.swift"]).group(1)
        cls.rebuild=re.search(r'try execute\("(INSERT INTO terms\(terms\) VALUES\(\'rebuild\'\))"\)',cls.after["PassageIndex.swift"]).group(1)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def db(self,path=":memory:",**kw):
        db=sqlite3.connect(path,**kw)
        for sql in self.schema:db.execute(sql)
        return db
    def insert(self,db):
        db.execute("INSERT INTO passages VALUES('book','rev',0,'OrbitLantern original')");db.commit()
    def matches(self,db):
        return db.execute("SELECT rowid FROM terms WHERE terms MATCH ?",('"OrbitLantern"',)).fetchall()
    def metadata(self,db):
        return db.execute("SELECT book,MIN(rev),MAX(rev),COUNT(*),MIN(pos),MAX(pos) FROM passages GROUP BY book").fetchall()
    def verify(self,db):
        db.execute(self.integrity)
    def repair(self,db):
        # Execute the same exact SQL and corruption-only branching in a
        # disposable synthetic fixture, not a Swift execution claim.
        try:self.verify(db);db.commit();return False
        except sqlite3.Error as e:
            db.rollback()
            if e.sqlite_errorcode!=267:raise
        db.execute("BEGIN IMMEDIATE")
        rebuilt=False
        try:
            try:self.verify(db)
            except sqlite3.Error as e:
                if e.sqlite_errorcode!=267:raise
                db.execute(self.rebuild);rebuilt=True
            self.verify(db);db.commit();return rebuilt
        except BaseException:db.rollback();raise
    def test_actual_schema_rank1_false_zero_and_repair(self):
        for fault in ("delete-all","drop"):
            with self.subTest(fault=fault):
                db=self.db();self.addCleanup(db.close);self.insert(db)
                before=self.metadata(db);rows=db.execute("SELECT * FROM passages").fetchall()
                self.assertEqual(self.matches(db),[(1,)])
                self.assertFalse(self.repair(db))
                if fault=="delete-all":db.execute("INSERT INTO terms(terms) VALUES('delete-all')")
                else:
                    db.execute("DROP TABLE terms")
                    for sql in self.schema:db.execute(sql)
                db.commit()
                self.assertEqual(self.metadata(db),before)
                self.assertEqual(db.execute("SELECT count(*) FROM terms").fetchone(),(1,))
                self.assertEqual(self.matches(db),[])
                db.execute("INSERT INTO terms(terms,rank) VALUES('integrity-check',0)");db.commit()
                with self.assertRaises(sqlite3.DatabaseError) as cm:self.verify(db)
                self.assertEqual(cm.exception.sqlite_errorcode,267);db.rollback()
                self.assertTrue(self.repair(db))
                self.assertEqual(self.matches(db),[(1,)])
                self.assertEqual(db.execute("SELECT * FROM passages").fetchall(),rows)
                self.assertFalse(self.repair(db))
    def test_rollback_and_cancel(self):
        db=self.db();self.addCleanup(db.close);self.insert(db)
        db.execute("INSERT INTO terms(terms) VALUES('delete-all')");db.commit()
        db.execute("BEGIN IMMEDIATE");db.execute(self.rebuild);self.assertEqual(self.matches(db),[(1,)])
        db.rollback();self.assertEqual(self.matches(db),[])
        db.set_progress_handler(lambda:1,1)
        with self.assertRaises(sqlite3.Error) as cm:self.verify(db)
        self.assertEqual(cm.exception.sqlite_errorcode,sqlite3.SQLITE_INTERRUPT)
        db.set_progress_handler(None,0);db.rollback()
        self.assertEqual(self.matches(db),[])
    def test_readonly_and_locked_not_mismatch(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"db.sqlite";owner=self.db(p);self.insert(owner);owner.close()
            ro=sqlite3.connect(p.as_uri()+"?mode=ro",uri=True,timeout=0)
            try:
                with self.assertRaises(sqlite3.Error) as cm:self.repair(ro)
                self.assertNotEqual(cm.exception.sqlite_errorcode,267)
                self.assertEqual(self.matches(ro),[(1,)])
            finally:ro.close()
            a=sqlite3.connect(p,timeout=0);b=sqlite3.connect(p,timeout=0)
            try:
                a.execute("BEGIN IMMEDIATE")
                with self.assertRaises(sqlite3.Error) as cm:self.repair(b)
                self.assertNotEqual(cm.exception.sqlite_errorcode,267)
            finally:a.rollback();a.close();b.close()
    def test_exact_layer_and_wiring(self):
        patch=(DRAFT/"terms-integrity.patch").read_text()
        self.assertEqual(set(re.findall(r"(?m)^diff --git a/DuoReader/(.+) b/DuoReader/\1$",patch)),set(PINS))
        src=self.after["PassageIndex.swift"]
        self.assertIn("if extended == 267 { throw Failure.termsMismatch }",src)
        self.assertIn("if !short && hits.isEmpty { try verifyTerms() }",src)
        self.assertIn("let extended = sqlite3_extended_errcode(db)",src)
        self.assertEqual(src.count("catch Failure.termsMismatch"),2)
        self.assertIn("try? execute(\"ROLLBACK\")\n            try Task.checkCancellation()",src)
        self.assertEqual(src.count(self.rebuild),1)
        original=self.before["PassageIndex.swift"]
        self.assertEqual(src.split("    /// Complete ordered snapshot.",1)[1].split("    // FTS5 external-content",1)[0],
                         original.split("    /// Complete ordered snapshot.",1)[1].split("    /// One literal",1)[0])
        worker=self.after["CollectionPassages.swift"]
        self.assertEqual(worker,self.before["CollectionPassages.swift"].replace("        let index = try PassageIndex(file: file)","        let index = try PassageIndex(file: file)\n        if force { try index.repairTermsOnRetry() }"))
    @unittest.skipUnless(sys.platform=="darwin" and shutil.which("swiftc"),"Apple Swift/CryptoKit unavailable; actual worker not run")
    def test_actual_production_worker(self):
        binary=self.root/"terms-check"
        sp.run(["swiftc","-swift-version","5",str(self.root/"DuoReader/CollectionPassages.swift"),
                str(self.root/"DuoReader/PassageIndex.swift"),str(DRAFT/"TermsIntegrityCheck.swift"),"-lsqlite3","-o",str(binary)],check=True,timeout=120)
        sp.run([str(binary)],check=True,timeout=30)
if __name__=="__main__":
    REPO=Path(sys.argv.pop(1)).resolve();unittest.main()
