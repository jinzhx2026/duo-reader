"""Pure offline contract for distinct unannotated E02 Atlas line0 positive.
No simulator, build, app data reads or UI claims. Future receiver supplies
authorized exact fresh-device terminated record bytes to validate_record.
"""
import hashlib,json,plistlib,re,subprocess as sp,sys
from pathlib import Path
BASE='568b90b2d6da719e215a4ddd68103bb761a08443'
OWNER='e5af6d14647e2014d1f975fd57eb7831a2547c92'
OWNER_TEST='ci/e02-fixed-page-note-acceptance-draft/E02FixedPageNoteTests.swift'
OWNER_SHA='6cb17018f9cdfc1bdbde29289fbc30991c5a44c0a3aa520bed7eae34913ec1e2'
TEST_PATH='ci/e02-unannotated-line0-blue-draft/E02FixedCitationBlueTests.swift'
TEST_SHA='891ef234de0f1049598bb91332d64d1376aa26ef9375728dcc0953da35a9a544'
BOOK='reader.sample.mist'
LINE='28c1387f0b904c7b3b25355e58d6289ad29ed632c6e1051a237178920054409b'
NEIGHBOR='a7582d29c2016851c8aad27c7fdee6611295b484d91eae606b5a736f49159870'
PINS={'LibraryTexts.swift':'051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8',
 'KnowledgeMap.swift':'ad7b7358975323ad6112708fa11fbe97949d771b8bdad82bba44912d4732dfa1',
 'StarAtlas.swift':'692f39746d0020579e37537b833c1c35ea4478bb5d2cd36cc0acb68368393d13',
 'ReaderScreen.swift':'da49f53e2b7853895560c5be9689604429e483f4a939a83550a28b30a8d0cd76',
 'ReadingRecord.swift':'40c79d5555da9e434909d1d8bac2b9c154ac77b8a302c0487e07d2e133402061',
 'SpreadReader.swift':'2397cc563f33b8fa48a1d7d77085fb752cdfe7237cd9bcc389f4ad6370f48ed0'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=30)
def source(repo):
 git(repo,'merge-base','--is-ancestor',BASE,'HEAD')
 git(repo,'merge-base','--is-ancestor',OWNER,'HEAD')
 need(sha(git(repo,'show',OWNER+':'+OWNER_TEST))==OWNER_SHA,'exact independent previous helper source')
 data={}
 for n,h in PINS.items():
  b=git(repo,'show',BASE+':DuoReader/'+n)
  need(sha(b)==h and b==git(repo,'show','HEAD:DuoReader/'+n),'exact formal '+n);data[n]=b.decode()
 raw=data['LibraryTexts.swift'];g=re.search(r'static let harbor = LibraryText\(.*?subjects: \[([^\]]+)\].*?pages: \[(.*?)\n        \]\)',raw,re.S)
 need(g is not None,'exact Harbor edition')
 terms=[json.loads(x) for x in re.findall(r'"(?:[^"\\]|\\.)*"',g[1])]
 pages=[json.loads(x) for x in re.findall(r'"(?:[^"\\]|\\.)*"',g[2])]
 need(len(pages)==12,'exact pages')
 body=['\n'.join(p.split('\n\n')[1:]) for p in pages[:2]]
 lines=[x.strip() for x in re.findall(r'.*?[。！？!?\n]|.+$',body[0],re.S) if x.strip()]
 need(len(lines)==4 and len(lines[0])==24 and len(lines[1])==24,'exact source lines')
 first,adj=lines[0].encode(),lines[1].encode();page=pages[0].encode()
 need(len(first)==len(adj)==72 and sha(first)==LINE and sha(adj)==NEIGHBOR,'exact source bytes')
 need([i for i in range(len(page)) if page.startswith(first,i)]==[14] and page[86:158]==adj,'unique target and adjacent offsets')
 need(pages[0].split('\n\n')[1].encode()==first+adj,'actual first rendered block')
 need([i for i,b in enumerate(body) if '灯塔' in b]==[0],'only actual seen page one lighthouse')
 need([i for i,x in enumerate(lines) if '灯塔' in x and len(x)>=12]==[0,3],'actual first eligible line0, not line3')
 need(len([t for t in terms if any(t in b for b in body)])==5,'five actual seen topics, all in prefix7')
 for n,t in {'KnowledgeMap.swift':('matches.first(where: { $0.count >= 12 })','topics = Array(index.prefix(7))'),
 'StarAtlas.swift':('let quote = hit.quote(for: topic.name)','open(ReadingDestination(address: hit.address, quote: quote))','atlas-topic-quote','source-\\(hit.address.page + 1)'),
 'ReaderScreen.swift':('citation = destination','record.page = destination.address.page','showAtlas = false','record.save(key: book.storageKey, store: store)'),
 'ReadingRecord.swift':('if pages != seen { visited = pages }','store.set(data, forKey: key)'),
 'SpreadReader.swift':('body[range].backgroundColor = Color(red: 0.76, green: 0.91, blue: 0.97)','onQuote?(i, block)')}.items():
  need(all(x in data[n] for x in t),'exact normal source '+n)
def fixture_contract(text):
 marker=('E02_CITATION_LINE0_INITIAL_AX_ONLY page=1 offset=14 bytes=72',
         'E02_CITATION_START_PAGE2',
         'E02_CITATION_ATLAS_LINE0_AX_ONLY page=1 offset=14 bytes=72',
         'E02_CITATION_PAGE_NAVIGATION from=2 to=1 optical=pending',
         'E02_CITATION_TERMINATED')
 need(all(text.count('print("'+x+'")')==1 for x in marker),'exact unique distinct source markers')
 body=text.split('func testActualUnannotatedAtlasLineZeroBlueReturn() throws {',1)
 need(len(body)==2 and text.count('func testActualUnannotatedAtlasLineZeroBlueReturn() throws {')==1,'exact distinct fixture case')
 body=body[1]
 order=('try signal(folder, "01-citation-blue", "start")','app.launch()',
        'try openBook(app)','try settings(app, expected: "20")','try firstPrintedBlock(app)',
        'try unannotatedPage(app)','print("'+marker[0]+'")',
        'try turnOffAnnotatedPage(app)','print("'+marker[1]+'")',
        'try tap(topic, in: app, "ordinary lighthouse topic")','print("'+marker[2]+'")',
        'try tap(source, in: app, "actual ordinary source return")',
        'print("'+marker[3]+'")','try returnShelf(app)','app.terminate()',
        'print("'+marker[4]+'")','try signal(folder, "01-citation-blue", "end")')
 # Repeated read-only page checks are allowed. Search exact ordered tokens
 # within the actual function, not elsewhere in comments/helpers.
 index=-1
 for token in order:
  index=body.find(token,index+1);need(index>=0,'exact ordered ordinary-case token')
 need(text.count('coordinate(withNormalizedOffset')==2 and text.count('start.press(forDuration: 0.05, thenDragTo: finish)')==1 and body.count('try turnOffAnnotatedPage(app)')==1,
      'only declared normal paper drag')
 need(body.count('try unannotatedPage(app)')==3 and text.count('app.launchArguments = []')==1,'three read-only no-note page witnesses and no launch flags')
 need(all(x not in text for x in ('-folioLab','-flowTest','-reader','-studySample','-nosplash','UserDefaults','CanvasProbe','.doubleTap()','note-save','note-text','tap(note,')),
      'no seed, note action, or alternate route')
 need(body.count('try signal(folder, "01-citation-blue", "start")')==body.count('try signal(folder, "01-citation-blue", "end")')==1,
      'exact single original clip source handshake')
def verify_fixture(repo):
 repo=Path(repo).resolve();p=repo/TEST_PATH
 need(p.is_file() and not p.is_symlink() and p.resolve()==p and p.stat().st_nlink==1,'exact regular Swift fixture')
 raw=p.read_bytes()
 need(sha(raw)==TEST_SHA and raw==git(repo,'show','HEAD:'+TEST_PATH),'exact current tracked Swift fixture')
 row=git(repo,'ls-tree','HEAD','--',TEST_PATH).decode().rstrip('\n')
 need(re.fullmatch(r'100644 blob [a-f0-9]{40}\t'+re.escape(TEST_PATH),row) is not None,'exact ordinary Swift fixture mode')
 text=raw.decode();fixture_contract(text);return text
def fixture_selftest(text):
 fixture_contract(text)
 # Pure source negatives, not actual UI or rendered glyph evidence.
 markers=('E02_CITATION_START_PAGE2','E02_CITATION_ATLAS_LINE0_AX_ONLY page=1 offset=14 bytes=72')
 a,b=markers
 for wrong in (text.replace(a,'REMOVED',1),text.replace(a,a+'\")\n        print("'+a,1),
               text.replace(a,'SWAPMARK',1).replace(b,a,1).replace('SWAPMARK',b,1),
               text.replace('app.launchArguments = []','app.launchArguments = ["-reader"]'),
               text.replace('try unannotatedPage(app)','try tap(note, in: app, "wrong")',1),
               text.replace('try signal(folder, "01-citation-blue", "end")','try signal(folder, "other", "end")')):
  try:fixture_contract(wrong)
  except ValueError:pass
  else:raise ValueError('bad synthetic source fixture accepted')
 print('E02_CITATION_LINE0_EXACT_SWIFT_SOURCE_MARKERS_7_OK')
class UniqueDict(dict):
 def __setitem__(self,k,v):
  need(k not in self,'duplicate plist key');super().__setitem__(k,v)
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate JSON key');d[k]=v
 return d
def decode_defaults(raw):
 need(type(raw) is bytes and 0<len(raw)<=2<<20,'bounded actual defaults')
 obj=plistlib.loads(raw,dict_type=UniqueDict)
 need(type(obj) is UniqueDict,'actual standard defaults dictionary')
 return obj
def validate_prelaunch_defaults(raw):
 # Only the independent owner may supply None, after positively witnessing
 # absence at the exact standard-plist path before the first app launch.
 # Unreadable, unconfirmed, nonregular, or unbound does not mean missing.
 if raw is None: return 'confirmed-absent'
 need(not decode_defaults(raw),'actual prelaunch standard defaults empty')
 return 'empty-plist'
def validate_record(raw):
 obj=decode_defaults(raw)
 need(type(obj) is UniqueDict and type(obj.get(BOOK)) is bytes,'actual standard sample record')
 need('desk.points' not in obj or type(obj['desk.points']) is int and obj['desk.points']==20,'actual default fixed font')
 data=obj[BOOK];need(0<len(data)<=256<<10,'bounded sample record')
 rec=json.loads(data,object_pairs_hook=unique)
 need(type(rec) is dict and type(rec.get('page')) is int and rec['page']==0,'actual final page one')
 need(rec.get('continuous') is None or rec.get('continuous') is False,'actual fixed layout')
 need(all(rec.get(k) is None for k in ('paragraphCount','flowPosition','flowPoints')),'no imported/continuous data')
 bookmarks=rec.get('bookmarks')
 need(type(bookmarks) is list and not bookmarks,'actual encoded stock bookmarks empty')
 for key in ('savedPassages','extracts'):
  value=rec.get(key)
  need(value is None or type(value) is list and not value,'actual no '+key)
 notes=rec.get('annotations');need(notes is None or type(notes) is dict and not notes,'actual no annotation on any page')
 seen=rec.get('visited');need(type(seen) is list and len(seen)==2 and all(type(i) is int for i in seen) and set(seen)=={0,1},'actual visited exactly two pages')
 return dict(book=BOOK,page=0,visited=[0,1],annotationCount=0,recordSHA256=sha(data))
def selftest():
 good={'page':0,'visited':[1,0],'bookmarks':[]}
 def payload(r):return plistlib.dumps({BOOK:json.dumps(r).encode()})
 need(validate_record(payload(good))['annotationCount']==0,'synthetic stock encoded positive')
 need(validate_record(payload(dict(good,savedPassages=[],extracts=[],flowPoints=None)))['annotationCount']==0,'synthetic optional blanks positive')
 need(validate_prelaunch_defaults(None)=='confirmed-absent','synthetic externally confirmed absent')
 need(validate_prelaunch_defaults(plistlib.dumps({}))=='empty-plist','synthetic prelaunch blank')
 for raw in (b'',plistlib.dumps([]),plistlib.dumps({'desk.points':20}),payload(good)):
  try:validate_prelaunch_defaults(raw)
  except ValueError:pass
  else:raise ValueError('bad synthetic prelaunch defaults accepted')
 missing=dict(good);del missing['bookmarks']
 for r in (dict(good,page=1),dict(good,visited=[0]),dict(good,visited=[0,1,2]),dict(good,annotations={'0':{'quote':'test'}}),
           dict(good,continuous=True),dict(good,flowPosition='fake'),missing,dict(good,bookmarks=None),
           dict(good,bookmarks={}),dict(good,bookmarks=[0]),dict(good,savedPassages=[{}]),
           dict(good,savedPassages={}),dict(good,extracts=[{}]),dict(good,extracts=False),
           dict(good,flowPoints=20),dict(good,flowPoints=False)):
  try:validate_record(payload(r))
  except ValueError:pass
  else:raise ValueError('bad synthetic record accepted')
 print('E02_CITATION_LINE0_SOURCE_AND_SYNTHETIC_PASSIVE_24_OK')
if __name__=='__main__':
 repo=Path(sys.argv[1]).resolve();source(repo);fixture_selftest(verify_fixture(repo));selftest()
