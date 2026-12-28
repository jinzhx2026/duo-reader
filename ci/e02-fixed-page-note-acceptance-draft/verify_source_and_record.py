"""Private offline contract for exact normal fixed-page E02 note route.

No product patch application, simulator, App compilation or data read. The
pure validate_record function is for a future independent owned-device
receipt only; CLI self-test uses synthetic records, never user data.
"""
import hashlib,json,plistlib,re,subprocess as sp,sys
from pathlib import Path
BASE='568b90b2d6da719e215a4ddd68103bb761a08443'
STOCK='2397cc563f33b8fa48a1d7d77085fb752cdfe7237cd9bcc389f4ad6370f48ed0'
PATCH='c345aaa4942374d3d58e1bbab8e26672bbaf8f0aa6e325a61e85dc0fee8b9821'
POST='de6471f4c7f86cf2a2fae9c910ad3bfb003ecf1e66e42679de444999ea28b0d7'
TEST='6cb17018f9cdfc1bdbde29289fbc30991c5a44c0a3aa520bed7eae34913ec1e2'
BOOK='reader.sample.mist'
NOTE='E02 fixed original note'
BLOCK_SHA='74f5a44fcffaa270693d4fcecee166f0f2c2aac4bef36ca967821f31fd4d1b7e'
QUOTE_SHA='8f51f577b0d8c5fb3dd53347ac9e706c5e42d95b893c713ef57faf60964ff4df'
BLOCK_OFFSET=160; BLOCK_BYTES=81; LINE=3; QUOTE_OFFSET=190; QUOTE_BYTES=51
PINS={
 'DuoReader/SpreadReader.swift':STOCK,
 'DuoReader/LibraryTexts.swift':'051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8',
 'DuoReader/KnowledgeMap.swift':'ad7b7358975323ad6112708fa11fbe97949d771b8bdad82bba44912d4732dfa1',
 'DuoReader/ReadingRecord.swift':'40c79d5555da9e434909d1d8bac2b9c154ac77b8a302c0487e07d2e133402061',
 'DuoReader/ReaderScreen.swift':'da49f53e2b7853895560c5be9689604429e483f4a939a83550a28b30a8d0cd76',
 'DuoReader/ReadingNote.swift':'bc8a7fe3eb4caa108e9a8f0dc2818859003b50e5828af8f2fec06bb8324a633a',
 'DuoReader/StarAtlas.swift':'692f39746d0020579e37537b833c1c35ea4478bb5d2cd36cc0acb68368393d13',
 'DuoReader/LampSettings.swift':'40d65c4b16f638d66918c8cabcc26ad08195d2ab432cf8f7340187334ae742ab',
 'DuoReader/ShelfView.swift':'1c8fb9ea5d63ea7a702bafbbd38866579618d8de9e4b6c0d3a384ff5717b9cb8',
 'DuoReader/DuoReaderApp.swift':'d3dfaba6264999198f5367e4c1536715ee3d5ce73e8dae2d9a47db9fbd9b06f9',
 'project.yml':'2710b06ceb54eb9a39e5f7be9d89e9e9fc8c653f01dd443c415ee84e7f529a82',
 'ci/e02-printed-page-decoration-draft/page-decoration.patch':PATCH}
TARGETS={
 'DuoReader':(73,'352d3f4088f140cc2e477fb3d10886799278e0ea80114e3d00f8c59c79849171'),
 'BookShare':(2,'889a71db8fdc25c2ae4324c96dbb9914f5bf5d641adbd71a9b12d85555051b68'),
 'DuoReaderUITests':(16,'d8a7b04319048dd416e459a1810ebd7c8f4f62aeeb341bf2444b5cbf4ec2491d')}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=30)
def occurrences(source,quote):return [i for i in range(len(source)) if source.startswith(quote,i)]
def exact_source(repo):
 repo=Path(repo).resolve();git(repo,'merge-base','--is-ancestor',BASE,'HEAD')
 data={}
 for n,h in PINS.items():
  original=git(repo,'show',BASE+':'+n)
  need(sha(original)==h and original==git(repo,'show','HEAD:'+n),'exact relevant formal source '+n)
  data[n]=original.decode()
 defs=data['DuoReader/LibraryTexts.swift']
 group=re.search(r'static let harbor = LibraryText\(.*?pages: \[(.*?)\n        \]\)',defs,re.S)
 need(group is not None,'exact Harbor source')
 pages=[json.loads(x) for x in re.findall(r'"(?:[^"\\]|\\.)*"',group[1])]
 need(len(pages)==12,'exact Harbor page inventory')
 heading,_,p2_block=pages[1].split('\n\n')
 p2_bytes=p2_block.encode()
 need(heading=='回信地址' and len(p2_bytes)==108 and sha(p2_bytes)=='e35bc06de262e129cd21c4cdf232e419a4981145b8476c6aee82ab838c8eeede' and
      len(occurrences(pages[1].encode(),p2_bytes))==1,'exact distinct page two source witness')
 source=pages[0];parts=source.split('\n\n')
 need(len(parts)==3 and all(parts),'exact heading and two body blocks')
 block=parts[2];raw=source.encode();b=block.encode()
 lines=[x.strip() for x in re.findall(r'.*?[。！？!?\n]|.+$','\n'.join(parts[1:]),re.S) if x.strip()]
 need(len(lines)==4,'exact old visible sentence selector')
 quote=lines[LINE];q=quote.encode()
 need(len(b)==BLOCK_BYTES and sha(b)==BLOCK_SHA and occurrences(raw,b)==[BLOCK_OFFSET],'exact unique initial full block')
 need(len(q)==QUOTE_BYTES and sha(q)==QUOTE_SHA and occurrences(raw,q)==[QUOTE_OFFSET] and b.endswith(q),'exact unique selectable line3')
 need(block not in lines and quote in lines,'Atlas exact stored-line requirement')
 for compact in (False,True):
  sep='\n' if compact else '\n\n';blocks=sep.join(parts[1:]).split(sep)
  need(len(blocks)==2 and blocks[1]==block,'same real block at both stock layouts')
 for n,tokens in {
  'DuoReader/SpreadReader.swift':('Text(heading)','onQuote?(i, block)','SpatialTapGesture(count: 2)','ink-\\(i)-\\(number)'),
  'DuoReader/ReaderScreen.swift':('tappedQuote = quote','let selected = tappedQuote ?? previous','writingPage = PageAddress(book: book.storageKey, page: record.page)','record.annotate(index, ReadingAnnotation','record.save(key: book.storageKey, store: store)','store = defaults','snapshot ? nil : .standard'),
  'DuoReader/KnowledgeMap.swift':('if let annotation, lines.contains(annotation.quote) { return annotation.quote }','let lines = Self.sentences(body)'),
  'DuoReader/ReadingNote.swift':('Button(lines[index]) { passage = lines[index] }','选择本页原句','lineLimit(4)','onSave(text, starred, passage)','note-save'),
  'DuoReader/StarAtlas.swift':('let quote = hit.original','open(ReadingDestination(address: hit.address, quote: quote))','source-\\(hit.address.page + 1)'),
  'DuoReader/ReadingRecord.swift':('store.set(data, forKey: key)','values[page] = value.text.isEmpty && !value.important ? nil : value'),
  'DuoReader/LampSettings.swift':('desk-current-flow','desk-font','points = min(24, points + 2)'),
  'DuoReader/DuoReaderApp.swift':('Book(storageKey: "reader.sample.mist", title: "雾港来信"','text: .harbor'),
 }.items():
  need(all(x in data[n] for x in tokens),'exact ordinary route source '+n)
 names=git(repo,'ls-tree','-r','--name-only',BASE,'--','DuoReader','Share','Config','DuoReaderUITests').decode().splitlines()
 targets={
  'DuoReader':[n for n in names if n.endswith('.swift') and (n.startswith('DuoReader/') or n=='Config/Inbox.swift')],
  'BookShare':[n for n in names if n.endswith('.swift') and (n.startswith('Share/') or n=='Config/Inbox.swift')],
  'DuoReaderUITests':[n for n in names if n.endswith('.swift') and n.startswith('DuoReaderUITests/')]}
 need({k:(len(v),sha(('\n'.join(sorted(v))+'\n').encode())) for k,v in targets.items()}==TARGETS,'exact stock target source lists')
 return quote

class UniqueDict(dict):
 def __setitem__(self,k,v):
  need(k not in self,'duplicate plist key');super().__setitem__(k,v)
def unique_json(pairs):
 result={}
 for k,v in pairs:need(k not in result,'duplicate JSON key');result[k]=v
 return result
ARMS={'01-fixed-note':{0},'02-fixed-reopen':{0,1}}
def decode_defaults(raw):
 need(type(raw) is bytes and 0<len(raw)<=2<<20,'bounded actual defaults')
 obj=plistlib.loads(raw,dict_type=UniqueDict)
 need(type(obj) is UniqueDict,'actual standard defaults dictionary')
 return obj
def validate_prelaunch_defaults(raw):
 # None is not a read error: only the independent future host may supply
 # it after positively proving absence at the exact owned standard path.
 if raw is None:return 'confirmed-absent'
 need(not decode_defaults(raw),'actual prelaunch standard defaults empty')
 return 'empty-plist'
def validate_record(raw,quote,arm):
 # Future host must independently bind exact fresh install and prelaunch,
 # both terminated-arm snapshots, recorder ACKs, same app/container/device
 # and same run/attempt/install epoch. This pure function supplies no provenance.
 need(type(arm) is str and arm in ARMS,'exact terminated note arm')
 need(type(quote) is str and len(quote.encode())==QUOTE_BYTES and sha(quote.encode())==QUOTE_SHA,'exact source quote')
 obj=decode_defaults(raw)
 need(type(obj.get(BOOK)) is bytes,'exact standard sample record')
 need(type(obj.get('desk.points')) is int and obj['desk.points']==22,'actual persisted fixed font')
 data=obj[BOOK];need(0<len(data)<=256<<10,'bounded exact record')
 record=json.loads(data,object_pairs_hook=unique_json)
 need(type(record) is dict and type(record.get('page')) is int and record['page']==0,'actual fixed page zero')
 need(record.get('continuous') is None or record.get('continuous') is False,'not a continuous record')
 need(all(record.get(k) is None for k in ('paragraphCount','flowPosition','flowPoints')),'not imported or continuous position')
 bookmarks=record.get('bookmarks')
 need(type(bookmarks) is list and not bookmarks,'actual encoded stock bookmarks empty')
 for key in ('savedPassages','extracts'):
  value=record.get(key)
  need(value is None or type(value) is list and not value,'actual no '+key)
 visited=record.get('visited')
 want=ARMS[arm]
 need(type(visited) is list and len(visited)==len(want) and all(type(i) is int for i in visited) and set(visited)==want,'exact actual visited pages for terminated arm')
 notes=record.get('annotations');need(type(notes) is dict and set(notes)=={'0'},'exact one page note')
 note=notes['0'];need(type(note) is dict and note.get('text')==NOTE and note.get('important') is True,'actual saved text and priority')
 saved=note.get('quote');need(type(saved) is str and saved.encode()==quote.encode() and note.get('capturedRevision') is None,'exact persisted original sentence bytes')
 return dict(arm=arm,visited=sorted(want),book=BOOK,page=0,font=22,line=LINE,quoteOffset=QUOTE_OFFSET,quoteBytes=QUOTE_BYTES,quoteSHA256=QUOTE_SHA,recordSHA256=sha(data))

def self_test(quote):
 import copy
 note=dict(text=NOTE,quote=quote,important=True)
 base=dict(page=0,visited=[0],bookmarks=[],annotations={'0':note})
 def raw(record,points=22,key=BOOK):
  return plistlib.dumps({key:json.dumps(record,ensure_ascii=False).encode(),'desk.points':points})
 good=validate_record(raw(base),quote,'01-fixed-note')
 need(good['quoteSHA256']==QUOTE_SHA and good['quoteOffset']==190,'exact synthetic positive')
 # Pure negatives only, not real fixed-page native cases.
 for mutation in (
  lambda x:x.update(page=1),lambda x:x.update(continuous=True),lambda x:x.update(paragraphCount=12),lambda x:x.update(flowPosition='seed'),
  lambda x:x['annotations'].update({'1':note}),lambda x:x['annotations']['0'].update(quote=quote+' '),
  lambda x:x['annotations']['0'].update(important=False),lambda x:x['annotations']['0'].update(text='other'),
 ):
  wrong=copy.deepcopy(base);mutation(wrong)
  try:validate_record(raw(wrong),quote,'01-fixed-note')
  except ValueError:pass
  else:raise ValueError('synthetic invalid record accepted')
 for raw_bad in (raw(base,20),raw(base,22,'DuoReader.FlowUITest'),raw(base,True)):
  try:validate_record(raw_bad,quote,'01-fixed-note')
  except ValueError:pass
  else:raise ValueError('wrong fixture accepted')
 # Original twelve cases above remain; extra tests enforce prelaunch and both-arm residue.
 second=dict(base,visited=[1,0])
 need(validate_record(raw(second),quote,'02-fixed-reopen')['visited']==[0,1],'synthetic cold arm positive')
 need(validate_prelaunch_defaults(None)=='confirmed-absent','synthetic externally confirmed absent')
 need(validate_prelaunch_defaults(plistlib.dumps({}))=='empty-plist','synthetic prelaunch blank')
 for raw_bad in (b'',plistlib.dumps([]),plistlib.dumps({'desk.points':20}),raw(base)):
  try:validate_prelaunch_defaults(raw_bad)
  except ValueError:pass
  else:raise ValueError('bad synthetic prelaunch accepted')
 for arm,good_record in (('01-fixed-note',base),('02-fixed-reopen',second)):
  blank=dict(good_record,savedPassages=[],extracts=[],flowPoints=None)
  need(validate_record(raw(blank),quote,arm)['arm']==arm,'synthetic optional blanks positive')
  missing=dict(good_record);missing.pop('bookmarks')
  bad=(missing,dict(good_record,bookmarks=None),dict(good_record,bookmarks={}),dict(good_record,bookmarks=[0]),
       dict(good_record,savedPassages=[{}]),dict(good_record,savedPassages={}),dict(good_record,extracts=[{}]),
       dict(good_record,extracts=False),dict(good_record,flowPoints=20),dict(good_record,flowPoints=False),
       dict(good_record,visited=[]),dict(good_record,visited=[0,0]),dict(good_record,visited=[False]),dict(good_record,visited=[0,1,2]))
  for wrong in bad:
   try:validate_record(raw(wrong),quote,arm)
   except ValueError:pass
   else:raise ValueError('bad synthetic arm residue accepted')
 for wrong,arm in ((base,'02-fixed-reopen'),(second,'01-fixed-note'),(base,'wrong'),(base,None)):
  try:validate_record(raw(wrong),quote,arm)
  except ValueError:pass
  else:raise ValueError('wrong synthetic arm identity accepted')
 print('E02_FIXED_SOURCE_RECORD_SYNTHETIC_BOTH_ARMS_OK')

def main():
 repo=Path(sys.argv[1]).resolve();fixture=Path(sys.argv[2]).read_bytes()
 need(sha(fixture)==TEST,'exact new UI source candidate')
 text=fixture.decode()
 need(text.count('ink.doubleTap()')==1 and 'app.launchArguments = []' in text,'normal one double tap/no launch flags')
 marker=[text.index(x) for x in ('E02_FIXED_INITIAL_BLOCK_AX_ONLY','E02_FIXED_SELECTED_QUOTE_AX_ONLY','E02_FIXED_SAVED','E02_FIXED_REFONT','E02_FIXED_ARM1_TERMINATED','E02_FIXED_COLD_READER','E02_FIXED_COLD_QUOTE_AX_ONLY','E02_FIXED_ATLAS_START_PAGE2','E02_FIXED_ATLAS_QUOTE_AX_ONLY','E02_FIXED_ATLAS_PAGE_NAVIGATION','E02_FIXED_ARM2_TERMINATED')]
 need(marker==sorted(set(marker)) and all(text.count(x)==1 for x in ('E02_FIXED_SAVED','E02_FIXED_COLD_QUOTE_AX_ONLY','E02_FIXED_ATLAS_PAGE_NAVIGATION')),'exact source arm sequence')
 need(all(x not in text for x in ('-folioLab','-flowTest','-reader','-studySample','-nosplash','UserDefaults','CanvasProbe')),'no seeded or alternate UI')
 turn=re.search(r'private func turnOffAnnotatedPage[^\n]*\n(.*?)^    }',text,re.S|re.M)
 need(turn is not None and text.count('coordinate(withNormalizedOffset')==turn[1].count('coordinate(withNormalizedOffset')==2 and
      text.count('start.press(forDuration: 0.05, thenDragTo: finish)')==1 and
      'try secondFixedPage(app)' in turn[1] and text.count('try turnOffAnnotatedPage(app)')==1,
      'one declared normal page drag; no coordinate fallback')
 quote=exact_source(repo);self_test(quote)
if __name__=='__main__':main()
