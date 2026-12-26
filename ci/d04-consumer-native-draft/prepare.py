"""Exact latest combined36 cue-cleared consumer + isolated real-byte simulator fixture and one XCTest."""
import hashlib,importlib.util,io,json,subprocess as sp,tarfile
from pathlib import Path
BASE='2328c449e210c8de31a6f86ebb4691db25a0a5af'
CHECK='ci/combined36-purge-filelist-draft/run.py';CHECK_SHA='727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75'
MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f'
STORE='DuoReader/CollectionStore.swift';STORE_PRE='cb54b3a40b0799377b746f8453479863174908dd888cff0434eba6209fac4d41';STORE_POST='fb9bc4b9403b417fbfce4143bcc8204d47f744b63583048fde2ea3c850fc2e9e'
LIBRARY='DuoReader/LibraryView.swift';LIBRARY_POST='dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc'
TEST='DuoReaderUITests/D04ConsumerPurgeTests.swift';CASE='DuoReaderUITests/D04ConsumerPurgeTests/testPhoneSelectedBArchivePurgeClearsAndRetainsA'
FIXTURE_SHA='08a06b2ef6372243f0e9e70fa5990e14593f6618b2a909c469dfc0092a97fb0e';TEST_SHA='a45ee4db61470ddbc7abd023d619d157d35aeb00fd447acefef2db1a9233ea0a'
A='44104a459bf108e0e5584cca97e57bd4504d3cb144233d418986309e3ec3c47c';B='3ad2ea417d5a037745515e7d28e92aaea64e12f8077c945c5545f11fa59bb2ef'
TREES={'DuoReader':'8ea0ffc25fa892ca1a5c6b058884e0c1a1123d77','DuoReaderUITests':'94ea71ebeeb7c80da0c5053796b2222889d59a48','Config':'31635d163fc451855eac1e77326705614c9f8878','Share':'61fabad13dfece066b15583141b9cd2165f5cc26','project.yml':'47d92dcd7ac9ba7f3fd97ba1743bf7adc9cdec94'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
def once(text,a,b):
 need(text.count(a)==1,'exact fixture source anchor');return text.replace(a,b,1)
def latest(repo,ref):
 p=repo/CHECK;raw=p.read_bytes();need(p.resolve()==p and sha(raw)==CHECK_SHA and git(repo,'show',ref+':'+CHECK)==raw,'reviewed latest combined36 checker drift')
 git(repo,'merge-base','--is-ancestor',BASE,ref)
 spec=importlib.util.spec_from_file_location('d04_actual_latest36',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 _,_,_,_,_,overlay,_,final_map,_,_,_=m.load(repo,ref);initial,final=overlay.reconstruct(repo,ref)
 need(len(initial)==len(final)==36 and sha(canonical(final_map))==MAP and final_map=={n:sha(v) for n,v in final.items()} and final_map[LIBRARY]==LIBRARY_POST and final_map[STORE]==STORE_PRE,'exact latest cue-cleared 36')
 return initial,final,final_map
def fixture_source(raw,fixture):
 need(sha(raw)==STORE_PRE and sha(fixture)==FIXTURE_SHA,'exact fixture input')
 text=raw.decode();anchor='        if ProcessInfo.processInfo.arguments.contains("-twinProof") {'
 result=once(text,anchor,fixture.decode()+anchor)
 # Existing product guards and old twin fixture must be byte-identical.
 def purge(t):return t.split('    func purge(_ book: OwnedVolume) -> Bool {',1)[1].split('    func receive(',1)[0]
 need(purge(text)==purge(result) and 'book.file == book.id + $0' in purge(result),'actual purge guard drift')
 return result.encode()
def render(repo):
 repo=Path(repo).resolve();need(Path.cwd().resolve()==repo,'exact repository root');ref=git(repo,'rev-parse','HEAD').decode().strip()
 initial,final,final_map=latest(repo,ref)
 for p,d in TREES.items():need(git(repo,'rev-parse',ref+':'+p).decode().strip()==d,'formal tree drift '+p)
 need(not git(repo,'status','--porcelain','--',*TREES),'dirty formal source')
 rows={};tarraw=git(repo,'archive','--format=tar',ref,*TREES)
 with tarfile.open(fileobj=io.BytesIO(tarraw),mode='r:') as tar:
  for e in tar:
   p=Path(e.name);need(not p.is_absolute() and '..' not in p.parts and p.parts[0] in TREES,'archive path')
   if e.isdir():continue
   need(e.isfile() and e.name not in rows,'archive member');rows[e.name]=tar.extractfile(e).read()
 for p,d in initial.items():need((sha(rows[p]) if p in rows else None)==d,'exact initial path '+p)
 rows.update(final);before=dict(rows)
 here=Path(__file__).resolve().parent;fixture=(here/'PurgeFixture.swift.in').read_bytes();test=(here/'D04ConsumerPurgeTests.swift').read_bytes()
 rows[STORE]=fixture_source(rows[STORE],fixture)
 need(sha(rows[STORE])==STORE_POST and TEST not in rows and sha(test)==TEST_SHA,'exact diagnostic fixture/test postimage')
 rows[TEST]=test
 need({n for n,v in rows.items() if before.get(n)!=v}=={STORE,TEST} and sha(rows[LIBRARY])==LIBRARY_POST,'exact new diagnostic scope')
 return rows,dict(version='D04-CONSUMER-PURGE-SOURCE-1',case=CASE,sourceCommit=ref,formal=TREES,latest36=final_map,latest36MapSHA256=MAP,diagnosticDelta={STORE:STORE_POST,TEST:TEST_SHA},originalFixtureDigests=[A,B],sourceSHA256={n:sha(b) for n,b in sorted(rows.items())},scope='actual selected-rack consumer and nested purge, synthetic local originals only')
def prepare(repo,out):
 repo,out=map(lambda p:Path(p).resolve(),(repo,out));need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint build')
 rows,m=render(repo);out.mkdir(mode=0o700)
 for n,b in rows.items():
  p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o644)
 return m
