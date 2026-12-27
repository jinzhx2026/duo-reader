"""Closed-copy offline migration contract only, never native receipt or host ACK."""
import hashlib,math,plistlib,re,sqlite3,tempfile,uuid
from contextlib import closing
from pathlib import Path
import prepare as p
BUNDLE='com.jin.duoreader'
DONORS=('com.jin.migration.txtcourier','com.jin.migration.epubcourier')
REQUESTS=(('legacy','txt-export-confirmed'),('legacy','epub-export-confirmed'),('legacy','txt-import-returned'),('legacy','epub-import-returned'),('legacy','legacy-closed'),('candidate','candidate-migrated-closed'),('candidate','candidate-reopen-closed'))
STAGES=('legacy-closed','installed-before-launch','candidate-migrated-closed','candidate-reopen-closed')
TXT_DIGEST='6d97c23a7da31503ece1749e3d25700cfb6f2b945820502de4eda78330412e17'
EPUB_DIGEST='c8e00691ca849c5759e54bf655669bc09cb69057ec2c67406fe90967ab64199a'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def guid(v):
 need(type(v) is str and str(uuid.UUID(v)).upper()==v,'exact canonical UUID');return v
def timestamp(v):
 need(type(v) in (int,float) and math.isfinite(v),'finite event time');return v
def digest(v):return type(v) is str and re.fullmatch(r'[a-f0-9]{64}',v) is not None
def specs(repo):
 repo=Path(repo).resolve();c=p.load(repo,'ci/knowledge-two-files-draft/contract.py',p.PINS['ci/knowledge-two-files-draft/contract.py'])
 values=c.inputs(repo);need(tuple((sha(row[0]),len(row[3])) for row in values)==((TXT_DIGEST,2),(EPUB_DIGEST,16)),'exact donor inputs')
 return c,values
def expected_rows(values):
 return sorted(('owned.'+sha(raw),'import-1:'+sha(raw),n,line) for raw,_,_,paras in values for n,line in enumerate(paras))
def database(raw,values,migrated):
 # Only process a bounded COPY of the real closed DB bytes. Never open the
 # simulator app database or write an app cache. Rank1 command is on copy.
 need(type(raw) is bytes and 0<len(raw)<=16<<20 and raw.startswith(b'SQLite format 3\0'),'bounded closed SQLite copy')
 wanted=expected_rows(values)
 with tempfile.TemporaryDirectory(prefix='f23m-db-copy-') as t:
  f=Path(t)/'copy.sqlite';f.write_bytes(raw)
  with closing(sqlite3.connect(f)) as db:
   need(db.execute('PRAGMA quick_check').fetchall()==[('ok',)],'actual copied SQLite integrity')
   names={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
   need({'passages','terms'}<=names and ('passage_counts' in names)==migrated,'legacy/new count schema')
   rows=db.execute('SELECT book,rev,pos,body FROM passages ORDER BY book,pos').fetchall();need(rows==wanted,'actual normalized passage identities/revisions/positions/bodies')
   if migrated:
    witness=db.execute('SELECT book,rev,rows FROM passage_counts ORDER BY book').fetchall()
    need(witness==sorted(('owned.'+sha(b),'import-1:'+sha(b),len(paras)) for b,_,_,paras in values),'exact persisted completeness witnesses')
   else:witness=[]
   db.execute("INSERT INTO terms(terms,rank) VALUES('integrity-check',1)")
   checks=[('木船',17),('木船绕过浅滩',1),('合成阅读校验段09',1),('DuoMigrationDefinitelyAbsentQZX',0)]
   outcomes={}
   for phrase,count in checks:
    # Same existing SQL candidate mechanisms, exact Python literal check;
    # actual Swift UI results are separate evidence, not inferred here.
    if len(phrase)<3:
     got=db.execute('SELECT book,rev,pos,body FROM passages WHERE instr(CAST(body AS BLOB),CAST(? AS BLOB)) > 0 ORDER BY book,pos',(phrase,)).fetchall()
    else:
     got=db.execute('SELECT book,rev,pos,body FROM passages WHERE rowid IN (SELECT rowid FROM terms WHERE terms MATCH ?) ORDER BY book,pos',('"'+phrase.replace('"','""')+'"',)).fetchall()
    expected=[r for r in wanted if phrase in r[3]]
    actual=[r for r in got if phrase in r[3]]
    need(len(expected)==count and actual==expected,'exact copied SQLite source attribution '+phrase)
    outcomes[phrase]=[(r[0],r[2]) for r in actual]
   db.rollback()
 return dict(rows=len(wanted),witnesses=len(witness),queries=outcomes)
def request_sequence(rows,start,finish):
 need(type(rows) is list and len(rows)==len(REQUESTS) and timestamp(start)<=timestamp(finish),'exact request inventory')
 nonce_seen=set();dirs={};previous=start
 for r,(phase,stage) in zip(rows,REQUESTS):
  need(type(r) is dict and set(r)=={'phase','name','nonce','time','requestMTIME','ackTime','ackNonce','directory'} and (r['phase'],r['name'])==(phase,stage),'exact request identity/order')
  nonce=guid(r['nonce']);need(nonce not in nonce_seen and r['ackNonce']==nonce,'fresh exact ACK');nonce_seen.add(nonce)
  directory=r['directory'];prefix='f02-f03-files-migration-'+phase+'-'
  need(type(directory) is str and directory.startswith(prefix),'phase directory');guid(directory.removeprefix(prefix))
  need(phase not in dirs or dirs[phase]==directory,'same runner directory per phase');dirs[phase]=directory
  when=r['time'];need(type(when) is str,'real request timestamp string');when=float(when);timestamp(when)
  mtime,ack=timestamp(r['requestMTIME']),timestamp(r['ackTime'])
  need(previous<=when<=ack<=finish and abs(mtime-when)<=5 and ack-when<=90,'ordered fresh request/ACK')
  previous=ack
 return {r['name']:(float(r['time']),r['ackTime']) for r in rows}
def callbacks(rows,windows,values,start):
 names=['OrbitHarbor.txt','PocketOrbit.epub']
 expected=[]
 for i in range(2):
  for e in ('export','reopen'):expected.append((DONORS[i],e,names[i],sha(values[i][0]),('txt' if i==0 else 'epub')+'-export-confirmed'))
 for i in range(2):expected.append((BUNDLE,'import',names[i],'-',('txt' if i==0 else 'epub')+'-import-returned'))
 need(type(rows) is list and len(rows)==6,'exact legacy-only callback inventory')
 prev=start;prior_stage=None
 for r,(app,event,name,h,stage) in zip(rows,expected):
  need(type(r) is dict and set(r)=={'bundle','event','file','digest','time'} and (r['bundle'],r['event'],r['file'],r['digest'])==(app,event,name,h),'exact independently attributed callback')
  lower=windows[prior_stage][1] if prior_stage and prior_stage!=stage else prev
  t=timestamp(r['time']);need(max(prev,lower)<=t<=windows[stage][0]+2,'actual callback time before request');prev=t;prior_stage=stage
def owned_keys(prefs,values):
 obj=plistlib.loads(prefs);keys=['owned.'+sha(raw) for raw,*_ in values]
 selected={k:v for k,v in obj.items() if k.startswith('owned.')}
 need(all(any(k==x or k.startswith(x+'.') for x in keys) for k in selected),'unexpected owned state')
 if 'library.personalShelf.v1' in obj:selected['library.personalShelf.v1']=obj['library.personalShelf.v1']
 return selected
def validate_sequence(repo,snapshots,requests,events,expected):
 # External future native adapter must independently supply actual process,
 # app binary, device/container and timestamps. This function is offline
 # data validation, not permission to accept synthetic records as native.
 c,values=specs(repo)
 need(type(expected) is dict and set(expected)=={'device','container','legacyBinarySHA256','candidateBinarySHA256','start','finish','installStarted','installFinished','candidateLaunches'},'exact expected native identity')
 dev=guid(expected['device']);container=Path(expected['container'])
 need(container.is_absolute() and '..' not in container.parts and container.parts[-4:-1]==('Containers','Data','Application'),'exact data container path');guid(container.name)
 old,new=expected['legacyBinarySHA256'],expected['candidateBinarySHA256']
 need(digest(old) and digest(new) and old!=new,'distinct exact expected product binaries')
 start,finish=timestamp(expected['start']),timestamp(expected['finish']);windows=request_sequence(requests,start,finish);callbacks(events,windows,values,start)
 install_start,install_finish=timestamp(expected['installStarted']),timestamp(expected['installFinished'])
 launches=expected['candidateLaunches'];need(type(launches) is list and len(launches)==2,'two actual candidate launches')
 first,second=map(timestamp,launches)
 need(windows['legacy-closed'][1]<=install_start<=install_finish<=first<=windows['candidate-migrated-closed'][0] and windows['candidate-migrated-closed'][1]<=second<=windows['candidate-reopen-closed'][0],'exact observed install and fresh candidate process boundaries')
 need(type(snapshots) is list and len(snapshots)==len(STAGES),'exact closed checkpoint inventory')
 originals={sha(raw)+ext:raw for raw,_,ext,_ in values};baseline=None;previous=start;summary=[]
 for r,stage in zip(snapshots,STAGES):
  need(type(r) is dict and set(r)=={'stage','device','container','binarySHA256','processVerifiedAbsent','observedAt','catalog','prefs','originals','database','sidecars'} and r['stage']==stage,'exact closed snapshot shape')
  need(r['device']==dev and r['container']==str(container) and r['binarySHA256']==(old if stage=='legacy-closed' else new) and r['processVerifiedAbsent'] is True,'same container/device and correct installed binary, process absent')
  now=timestamp(r['observedAt']);need(previous<=now<=finish,'actual snapshot chronological order');previous=now
  if stage=='installed-before-launch':need(install_finish<=now<=first,'closed update boundary')
  else:need(windows[stage][0]<=now<=windows[stage][1],'closed snapshot before its exact ACK')
  need(r['sidecars']==[],'closed DB must have no WAL/SHM/journal or extra file')
  need(r['originals']==originals and type(r['catalog']) is bytes and type(r['prefs']) is bytes,'exact original/archive bytes')
  record=c.check_snapshot(repo,r['catalog'],r['prefs'],r['originals'],(1,8))
  keys=owned_keys(r['prefs'],values)
  if baseline is None:baseline=(r,record,keys)
  else:
   before,records,prior_keys=baseline
   need(r['catalog']==before['catalog'] and record==records and keys==prior_keys,'same catalog and exact preexisting source records/keys')
   if stage=='installed-before-launch':need(r['prefs']==before['prefs'] and r['database']==before['database'],'install must preserve closed legacy bytes before launch')
  migrated=stage.startswith('candidate-');facts=database(r['database'],values,migrated)
  summary.append(dict(stage=stage,databaseSHA256=sha(r['database']),**facts))
 return summary
