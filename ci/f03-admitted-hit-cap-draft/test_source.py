"""F03 admitted hit cap, exact reversible source + actual SQLite (not Swift)."""
import difflib, hashlib, re, sqlite3, subprocess, sys, unittest
from pathlib import Path
ROOT=Path(sys.argv.pop(1)).resolve()
HERE=Path(__file__).resolve().parent
ACTUAL='78e94919ff2500b96f36e271248faf99b0763621'
FREEZE='226cae75d6d1144993e5d08d6ae1812d5e6ab1ea'
BASE='1cede001a6f0767e31b81f4980e47b206ff31c60'
INDEX='DuoReader/PassageIndex.swift'
WORKER='DuoReader/CollectionPassages.swift'
CHAIN=('ci/index-lifecycle-draft/index-lifecycle.patch',
       'ci/index-terms-integrity-draft/terms-integrity.patch',
       'ci/f03-cold-count-draft/cold-count.patch')
ACTUAL_PRE={WORKER:'6df6cc1f17643bb267c7ae6a97af240bb0fcfcb95b8abed325df3e850e99e3c0',
            INDEX:'96bb584a44f0559ed1a71ba9458a7aee437e261c13b4eb59c48d45ee717b452e'}
PRE={WORKER:'37688dbd42b91c09c7a8f405fcb760badcbdb0bb7471ace3219bc28f2f2f3e68',
     INDEX:'8ecb9882b44ecec8c7380e7820c614e1a8e4c5ff2323f44433c1c957a1f9813d'}
POST={WORKER:'a300d99016934a83a8295977d61d94074d4a4bc3a2e3e723b28e670cf776b7ff',
      INDEX:'1a34d8967f8e4a1ad919a83c6eb51fe0e9f679dc2b16eeaaaa3618bf87f7230a'}
PATCH='9634f0bdab26f379b98ac2041f9c424fde90665c12da259b0ebaf02ca88f035a'
CHANGES={
 WORKER:[
 ('        var unavailable = 0\n        for (key, source) in sources {','        var unavailable = 0\n        var admitted = Set<String>()\n        for (key, source) in sources {'),
 ('               actual.rows == expected.rows { continue }','               actual.rows == expected.rows {\n                admitted.insert(key)\n                continue\n            }'),
 ('        let matches: [Match] = try db.find(phrase).compactMap { hit in','        let matches: [Match] = try db.find(phrase, books: admitted).compactMap { hit in')],
 INDEX:[
 ('func find(_ phrase: String, limit: Int = 100) throws -> [Hit]','func find(_ phrase: String, limit: Int = 100, books: Set<String>? = nil) throws -> [Hit]'),
 ('                let body = String(cString: sqlite3_column_text(stmt, 3)) as NSString','                // Unverified or out-of-scope books must not spend the admitted hit cap.\n                let book = String(cString: sqlite3_column_text(stmt, 0))\n                if let books, !books.contains(book) { continue }\n                let body = String(cString: sqlite3_column_text(stmt, 3)) as NSString'),
 ('                    results.append(Hit(book: String(cString: sqlite3_column_text(stmt, 0)),','                    results.append(Hit(book: book,')]}
def git(*args):return subprocess.check_output(['git','--no-replace-objects','-C',str(ROOT),*args],timeout=30)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def replace_once(text,a,b):
 assert text.count(a)==1
 return text.replace(a,b,1)
def apply(text,patch,file,reverse=False):
 segment=next((p for p in patch.split('diff --git ')[1:] if p.startswith('a/'+file+' ')),None)
 if not segment:return text
 for m in re.split(r'^@@ [^\n]+\n',segment,flags=re.M)[1:]:
  old=''.join(l[1:] for l in m.splitlines(keepends=True) if l.startswith((' ','-')))
  new=''.join(l[1:] for l in m.splitlines(keepends=True) if l.startswith((' ','+')))
  text=replace_once(text,new,old) if reverse else replace_once(text,old,new)
 return text
def prepare():
 assert git('rev-parse',ACTUAL+'^{tree}').decode().strip()=='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0'
 assert git('rev-parse',FREEZE+'^{tree}').decode().strip()=='8d56ac14549d661157cc9c097b18ba10463f800d'
 old={};new={};patch=''
 for f,changes in CHANGES.items():
  t=git('show',BASE+':'+f).decode()
  for i,path in enumerate(CHAIN):
   ref=ACTUAL if i<2 else FREEZE
   blob=git('show',ref+':'+path).decode()
   if i==2:assert sha(blob)=='4eda8ff6d7a704abb31b477ca33cc7607bb87dc287b0d4c039cc313f37eb07c2'
   t=apply(t,blob,f)
   if i==1:assert sha(t)==ACTUAL_PRE[f]
  assert sha(t)==PRE[f]
  old[f]=t
  for a,b in changes:t=replace_once(t,a,b)
  assert sha(t)==POST[f]
  new[f]=t
  patch+='diff --git a/'+f+' b/'+f+'\n'+''.join(difflib.unified_diff(old[f].splitlines(True),t.splitlines(True),'a/'+f,'b/'+f,n=3))
 assert sha(patch)==PATCH
 for f in old:
  assert apply(old[f],patch,f)==new[f] and apply(new[f],patch,f,True)==old[f]
 return old,new,patch
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.old,cls.new,cls.patch=prepare()
 def test_exact_reversible(self):
  self.assertEqual((HERE/'admitted-hit-cap.patch').read_text(),self.patch)
  for f in self.old:self.assertEqual(apply(apply(self.old[f],self.patch,f),self.patch,f,True),self.old[f])
 def test_scope(self):
  a,b=self.old[WORKER],self.new[WORKER]
  self.assertEqual(a.split('    func search(')[0],b.split('    func search(')[0])
  self.assertEqual(a.split('    func original(')[1],b.split('    func original(')[1])
  self.assertIn('actual.rows == expected.rows {\n                admitted.insert(key)',b)
  self.assertIn('try db.find(phrase, books: admitted)',b)
  self.assertIn('guard verified[hit.book] != nil, sources[hit.book]?.revision == hit.revision',b)
  a,b=self.old[INDEX],self.new[INDEX]
  self.assertEqual(a.split('    func find(')[0],b.split('    func find(')[0])
  self.assertEqual(re.findall(r'sql \+= .*',a),re.findall(r'sql \+= .*',b))
  self.assertIn('books: Set<String>? = nil',b)
  self.assertLess(b.index('if let books, !books.contains(book) { continue }'),b.index('results.append(Hit(book: book'))
  self.assertLess(b.index('if let books, !books.contains(book) { continue }'),b.index('let body = String(cString: sqlite3_column_text(stmt, 3)) as NSString'))
  self.assertIn('if !short && hits.isEmpty { try verifyTerms() }',b)
 def test_actual_sqlite_candidate_order_and_scope_model(self):
  db=sqlite3.connect(':memory:');self.addCleanup(db.close)
  for q in re.findall(r'try execute\("([^"\n]+)"\)',self.old[INDEX].split('    deinit')[0]):db.execute(q)
  a,b,c=('owned.'+str(i)*64 for i in range(1,4))
  for book,num in ((a,101),(b,103),(c,102)):
   db.executemany('INSERT INTO passages VALUES(?,?,?,?)',[(book,'import-1:'+book[6:],i,'prefix OrbitLantern 星图 '+str(i)) for i in range(num)])
   db.execute('INSERT INTO passage_counts VALUES(?,?,?)',(book,'import-1:'+book[6:],num))
  db.execute("INSERT INTO terms(terms,rank) VALUES('integrity-check',1)")
  for phrase,condition,arg in [('OrbitLantern','rowid IN (SELECT rowid FROM terms WHERE terms MATCH ?)','"OrbitLantern"'),('星图','instr(CAST(body AS BLOB), CAST(? AS BLOB)) > 0','星图')]:
   rows=list(db.execute('SELECT book,rev,pos,body FROM passages WHERE '+condition+' ORDER BY book,pos',(arg,)))
   self.assertEqual(len(rows),306)
   literal=[r for r in rows if phrase in r[3]]
   self.assertEqual(len(literal),306)
   for allowed,expected in [({b,c},[(b,i) for i in range(100)]),({c},[(c,i) for i in range(100)]),(set(),[])]:
    previous=[r for r in literal[:100] if r[0] in allowed]
    corrected=[r for r in literal if r[0] in allowed][:100]
    self.assertEqual(previous,[])
    self.assertEqual([(r[0],r[2]) for r in corrected],expected)
   self.assertEqual([(r[0],r[2]) for r in literal[:100]],[(a,i) for i in range(100)])
if __name__=='__main__':
 if sys.argv[1:]==['--emit-reviewed-patch']:
  print(prepare()[2],end='')
 else:unittest.main()
