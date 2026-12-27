"""Synthetic-only exact donor/source and real SQLite copied-state contract tests."""
import copy,json,plistlib,re,sqlite3,sys,tempfile,unittest,uuid
from pathlib import Path
import prepare as p,contract as c
REPO=Path(sys.argv.pop(1)).resolve()
def uid():return str(uuid.uuid4()).upper()
def make_db(values,migrated,damage=None):
 # Actual frozen SQL schema extracted from formal source and F03 patch.
 old=p.exact(REPO,'DuoReader/PassageIndex.swift',p.OLD_SOURCE['DuoReader/PassageIndex.swift']).decode()
 schema=re.findall(r'try execute\("((?:CREATE TABLE|CREATE VIRTUAL TABLE|CREATE TRIGGER)[^"\n]+)"\)',old.split('    deinit')[0])
 patch=p.exact(REPO,'ci/f03-cold-count-draft/cold-count.patch','4eda8ff6d7a704abb31b477ca33cc7607bb87dc287b0d4c039cc313f37eb07c2').decode()
 witness=re.search(r'try execute\("(CREATE TABLE IF NOT EXISTS passage_counts[^"\n]+)"\)',patch).group(1)
 assert len(schema)==5
 with tempfile.TemporaryDirectory() as t:
  f=Path(t)/'synthetic.sqlite'
  db=sqlite3.connect(f)
  try:
   for q in schema:db.execute(q)
   db.executemany('INSERT INTO passages VALUES(?,?,?,?)',c.expected_rows(values))
   if migrated:
    db.execute(witness)
    db.executemany('INSERT INTO passage_counts VALUES(?,?,?)',[('owned.'+c.sha(raw),'import-1:'+c.sha(raw),len(paras)) for raw,_,_,paras in values])
   if damage=='tail':db.execute('DELETE FROM passages WHERE book=? AND pos=15',('owned.'+c.EPUB_DIGEST,))
   if damage=='witness':db.execute('UPDATE passage_counts SET rows=15 WHERE book=?',('owned.'+c.EPUB_DIGEST,))
   if damage=='revision':db.execute('UPDATE passages SET rev=? WHERE book=? AND pos=8',('bad','owned.'+c.EPUB_DIGEST))
   if damage=='fts':db.execute("INSERT INTO terms(terms,rowid,body) SELECT 'delete',rowid,body FROM passages WHERE book=? AND pos=8",('owned.'+c.EPUB_DIGEST,))
   db.commit()
  finally:db.close()
  return f.read_bytes()
def fixture():
 _,values=c.specs(REPO);owned={};rows=[];originals={}
 for (raw,title,ext,paras),target in zip(values,(1,8)):
  d=c.sha(raw);key='owned.'+d;filename=d+ext;originals[filename]=raw
  rows.append(dict(id=d,title=title,file=filename,source=None))
  record=dict(page=target,paragraphCount=len(paras),visited=[target],extracts=[dict(index=target,text=paras[target],capturedRevision='import-1:'+d,dwellRevision='import-1:'+d)])
  owned[key+'.paragraph']=target;owned[key]=json.dumps(record,sort_keys=True).encode()
 owned['library.personalShelf.v1']=b'synthetic shelf only'
 cat=json.dumps(dict(volumes=rows,removed=[]),sort_keys=True).encode();prefs=plistlib.dumps(owned)
 olddb=make_db(values,False);newdb=make_db(values,True)
 legacy_dir='f02-f03-files-migration-legacy-'+uid();candidate_dir='f02-f03-files-migration-candidate-'+uid()
 req=[]
 for j,(phase,name) in enumerate(c.REQUESTS):
  nonce=uid();when=1010+10*j
  req.append(dict(phase=phase,name=name,nonce=nonce,time=str(when),requestMTIME=when,ackTime=when+1,ackNonce=nonce,directory=legacy_dir if phase=='legacy' else candidate_dir))
 events=[]
 for i in range(2):
  for j,ev in enumerate(('export','reopen')):
   events.append(dict(bundle=c.DONORS[i],event=ev,file=('OrbitHarbor.txt','PocketOrbit.epub')[i],digest=c.sha(values[i][0]),time=1003+10*i+j))
 for i in range(2):events.append(dict(bundle=c.BUNDLE,event='import',file=('OrbitHarbor.txt','PocketOrbit.epub')[i],digest='-',time=1024+10*i))
 expected=dict(device=uid(),container='/private/synthetic/Containers/Data/Application/'+uid(),legacyBinarySHA256='a'*64,candidateBinarySHA256='b'*64,start=1000,finish=1080,installStarted=1052,installFinished=1053,candidateLaunches=[1055,1065])
 snapshots=[]
 for j,stage in enumerate(c.STAGES):
  snapshots.append(dict(stage=stage,device=expected['device'],container=expected['container'],binarySHA256=expected['legacyBinarySHA256'] if j==0 else expected['candidateBinarySHA256'],processVerifiedAbsent=True,observedAt=(1050.5,1054,1060.5,1070.5)[j],catalog=cat,prefs=prefs,originals=originals.copy(),database=olddb if j<2 else newdb,sidecars=[]))
 return values,snapshots,req,events,expected
class Tests(unittest.TestCase):
 def test_exact_render_scope(self):
  rows=p.render(REPO);self.assertEqual({n:p.sha(b) for n,b in rows.items()},p.GENERATED)
  x=rows['DuoReaderUITests/F02F03FilesMigrationTests.swift'].decode()
  self.assertEqual(x.count('func testLegacyFilesBuildIndex()'),1);self.assertEqual(x.count('func testCandidateMigratesAndReopens()'),1)
  old,new=x.split('func testCandidateMigratesAndReopens()',1)
  self.assertIn('verifyOriginalSource(donor)',old);self.assertIn('readerAndReturn(app',old)
  self.assertNotIn('readerAndReturn(app',new);self.assertNotIn('tap(app.buttons["passage-read"]',new)
  self.assertNotIn('collection-local',new);self.assertNotIn('courier-export',new)
  self.assertEqual(new.count('launchInventory(app, "candidate",'),2)
  self.assertIn('app.launchArguments = []',x);self.assertIn('app.terminate()',x);self.assertNotIn('-passageUI',x)
  self.assertIn('com.jin.migration.probe',rows['DuoReader/PersonalShelf.swift'].decode())
  self.assertNotIn('com.jin.knowledge.probe',rows['DuoReader/PersonalShelf.swift'].decode())
 def test_actual_sqlite_synthetic_migration_sequence(self):
  values,snap,req,events,expected=fixture();r=c.validate_sequence(REPO,snap,req,events,expected)
  self.assertEqual([x['rows'] for x in r],[18]*4)
  self.assertEqual([x['witnesses'] for x in r],[0,0,2,2])
  self.assertEqual([len(r[3]['queries'][q]) for q in ('木船','木船绕过浅滩','合成阅读校验段09','DuoMigrationDefinitelyAbsentQZX')],[17,1,1,0])
 def test_negative_boundaries(self):
  values,snap,req,events,exp=fixture()
  for what in ('tail','witness','revision','fts','legacy-witness','new-no-witness','sidecars','container','binary','running','old-install-db','original','keys','catalog','ack','duplicate-nonce','callback','launch','install-time'):
   a,b,e,d=copy.deepcopy((snap,req,events,exp))
   if what in ('tail','witness','revision','fts'):a[2]['database']=make_db(values,True,what)
   if what=='legacy-witness':a[0]['database']=a[2]['database']
   if what=='new-no-witness':a[2]['database']=a[0]['database']
   if what=='sidecars':a[2]['sidecars']=['index.sqlite-wal']
   if what=='container':a[1]['container']='/private/synthetic/Containers/Data/Application/'+uid()
   if what=='binary':a[1]['binarySHA256']=d['legacyBinarySHA256']
   if what=='running':a[2]['processVerifiedAbsent']=False
   if what=='old-install-db':a[1]['database']=a[2]['database']
   if what=='original':a[3]['originals'][c.TXT_DIGEST+'.txt']=b'wrong'
   if what=='keys':
    v=plistlib.loads(a[3]['prefs']);v['library.personalShelf.v1']=b'changed';a[3]['prefs']=plistlib.dumps(v)
   if what=='catalog':
    v=json.loads(a[3]['catalog']);v['automatic']=False;a[3]['catalog']=json.dumps(v).encode()
   if what=='ack':b[4]['ackNonce']=uid()
   if what=='duplicate-nonce':b[6]['nonce']=b[5]['nonce'];b[6]['ackNonce']=b[6]['nonce']
   if what=='callback':e[2]['bundle']='wrong'
   if what=='launch':d['candidateLaunches'][1]=1060
   if what=='install-time':a[1]['observedAt']=1057
   with self.subTest(what=what),self.assertRaises((ValueError,sqlite3.DatabaseError)):c.validate_sequence(REPO,a,b,e,d)
if __name__=='__main__':unittest.main()
