"""F03 exact combined candidate + actual SQLite fractional position fault."""
import difflib,hashlib,re,sqlite3,subprocess as sp,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=Path(sys.argv.pop(1)).resolve()
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
FREEZE='72f868968977bc55be64d1bd9c673a92572f928f';TREE='85cb74f41060fada64e6828f853d7e8dec7813ac'
INDEX='DuoReader/PassageIndex.swift';WORKER='DuoReader/CollectionPassages.swift'
PATCH='ci/f02-f03-minimal-integration-draft/minimal-integration.patch';PATCH_SHA='cee0d895891a5b1d4920d89cd01fbc69595c36ffd08981bf0ae0a6aa62594f45'
FORMAL='5db1ed90890aca47a31d685c53af933d2388a45a4fd6483c955602ac3ca3c653'
OLD='1a34d8967f8e4a1ad919a83c6eb51fe0e9f679dc2b16eeaaaa3618bf87f7230a'
WORKER_OLD='b0496c3738da43ef1ed21cc7a69a6ebe65acabce2f2f7f8e52d9ad3b24d5f174'
NEW='57923ed840627bfe2f325f886bb5cc0bb7caa28148fc6e3637f61448c03579b2'
NEW_PATCH='94db9af651fde9fed9b0543d81259a1d2def05101c75ddc445f837889fc4d2fc'
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*a):return sp.check_output(['git','--no-replace-objects','-C',str(REPO),*a],timeout=60)
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
def apply(s,patch,path,reverse=False):
 part=next(p for p in patch.split('diff --git ')[1:] if p.startswith('a/'+path+' '))
 for h in re.split(r'^@@ [^\n]+\n',part,flags=re.M)[1:]:
  a=''.join(l[1:] for l in h.splitlines(True) if l.startswith((' ','-')))
  b=''.join(l[1:] for l in h.splitlines(True) if l.startswith((' ','+')))
  s=once(s,b,a) if reverse else once(s,a,b)
 return s
def prepare():
 assert git('rev-parse',FREEZE+'^{tree}').decode().strip()==TREE
 git('merge-base','--is-ancestor',FREEZE,'HEAD')
 patch=git('show',FREEZE+':'+PATCH);assert sha(patch)==PATCH_SHA and patch==git('show','HEAD:'+PATCH)==(REPO/PATCH).read_bytes()
 old=git('show',BASE+':'+INDEX);assert sha(old)==FORMAL and old==git('show','HEAD:'+INDEX)==(REPO/INDEX).read_bytes()
 worker=apply(git('show',BASE+':'+WORKER).decode(),patch.decode(),WORKER);assert sha(worker.encode())==WORKER_OLD
 old=apply(old.decode(),patch.decode(),INDEX);assert sha(old.encode())==OLD
 new=once(old,'COUNT(*),MIN(p.pos),MAX(p.pos),c.rev,c.rows','COUNT(*),MIN(p.pos),MAX(p.pos),c.rev,c.rows,\n                   SUM(CASE WHEN typeof(p.pos)=\'integer\' THEN 1 ELSE 0 END)')
 new=once(new,"SELECT c.book,'','',0,0,-1,c.rev,c.rows FROM passage_counts c","SELECT c.book,'','',0,0,-1,c.rev,c.rows,0 FROM passage_counts c")
 new=once(new,'sqlite3_column_int64(stmt, 4) == 0 && sqlite3_column_int64(stmt, 5) == count - 1','sqlite3_column_int64(stmt, 4) == 0 && sqlite3_column_int64(stmt, 5) == count - 1 &&\n                    sqlite3_column_int64(stmt, 8) == count')
 new=once(new,'if let books, !books.contains(book) { continue }\n                let body','if let books, !books.contains(book) { continue }\n                guard sqlite3_column_type(stmt, 2) == SQLITE_INTEGER else { throw Failure.invalidInput }\n                let body')
 p='diff --git a/'+INDEX+' b/'+INDEX+'\n'+''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'a/'+INDEX,'b/'+INDEX,n=3))
 assert sha(new.encode())==NEW and sha(p.encode())==NEW_PATCH
 assert apply(old,p,INDEX)==new and apply(new,p,INDEX,True)==old
 return old,new,p,worker
def sql(s):
 return re.search(r'return try statement\("""\n(.*?)\n            """\)',s.split('    func snapshots(')[1],re.S)[1]
def complete(r,new):
 n=r[3];return n>0 and r[1]==r[2]!='' and int(r[4])==0 and int(r[5])==n-1 and r[6]==r[1] and r[7]==n and (not new or r[8]==n)
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.old,cls.new,cls.patch,cls.worker=prepare()
 def test_exact_reversible(self):
  self.assertEqual((HERE/'position-domain.patch').read_text(),self.patch)
  self.assertEqual(self.new.split('    func replace(')[1].split('    func find(')[0],self.old.split('    func replace(')[1].split('    func find(')[0])
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);f=root/INDEX;f.parent.mkdir();f.write_text(self.old);f.chmod(0o644)
   for reverse,want in ((False,self.new),(True,self.old),(False,self.new)):
    args=["git","-C",str(root),"apply","--whitespace=error",*(["--reverse"] if reverse else [])]
    sp.run(args+["--check","-"],input=self.patch.encode(),check=True);sp.run(args+["-"],input=self.patch.encode(),check=True)
    self.assertEqual(f.read_text(),want);self.assertEqual({str(x.relative_to(root)) for x in root.rglob("*") if x.is_file()},{INDEX})
  self.assertIn('actual.complete',self.worker)
  self.assertIn('actual.hasCount && !actual.complete',self.worker)
  self.assertIn('guard sqlite3_column_type(stmt, 2) == SQLITE_INTEGER else',self.new)
 def test_actual_sqlite_fractional_fault(self):
  db=sqlite3.connect(':memory:');self.addCleanup(db.close)
  for q in re.findall(r'try execute\("([^"\n]+)"\)',self.old.split('    deinit')[0]):db.execute(q)
  for book,positions in [('healthy',[0,1,2]),('fractional',[0,.5,2])]:
   db.executemany('INSERT INTO passages VALUES(?,?,?,?)',[(book,'rev',p,'OrbitLantern '+str(p)) for p in positions])
   db.execute('INSERT INTO passage_counts VALUES(?,?,?)',(book,'rev',3))
  db.execute("INSERT INTO terms(terms,rank) VALUES('integrity-check',1)")
  old={r[0]:r for r in db.execute(sql(self.old))};new={r[0]:r for r in db.execute(sql(self.new))}
  self.assertTrue(complete(old['healthy'],False));self.assertTrue(complete(old['fractional'],False))
  self.assertTrue(complete(new['healthy'],True));self.assertFalse(complete(new['fractional'],True))
  raw=db.execute("SELECT pos,CAST(pos AS INTEGER),body FROM passages WHERE book='fractional' AND pos=.5").fetchone()
  self.assertEqual(raw,(.5,0,'OrbitLantern 0.5'))
  wrong=db.execute("SELECT body FROM passages WHERE book='fractional' AND pos=?",(raw[1],)).fetchone()[0]
  self.assertEqual(wrong,'OrbitLantern 0');self.assertNotEqual(wrong,raw[2])
  # Existing count/legacy/empty paths retain their prior classifications.
  db.execute("INSERT INTO passage_counts VALUES('orphan','rev',1)")
  db.execute("INSERT INTO passages VALUES('legacy','rev',0,'legacy')")
  after={r[0]:r for r in db.execute(sql(self.new))}
  self.assertFalse(complete(after['orphan'],True));self.assertFalse(complete(after['legacy'],True))
  self.assertEqual(after['orphan'][8],0);self.assertEqual(after['legacy'][8],1)
if __name__=='__main__':
 if sys.argv[1:]==['--emit']:print(prepare()[2],end='')
 else:unittest.main()
