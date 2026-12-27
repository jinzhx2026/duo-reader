"""Render one real donor, one passive observer, exact K2 product candidate."""
import hashlib,importlib.util,subprocess as sp
from pathlib import Path
HERE=Path(__file__).resolve().parent
FREEZE='fbcdea85d7591d11a1c440d9e5efe2f243fe71b3';TREE='f44ccba59a654a8b1e9fb166d5756cac10622337'
PATCH='ci/k2-note-source-gate-draft/notes-source.patch';PATCH_SHA='867905cbcf2f486acba05ad0822cf015956fe26e5f119fe6b90eabe0cfd0d050'
PINS={'ci/knowledge-two-files-ui-draft/prepare.py':'8d7c5ccda407be4ce6704996f1baad7643106c7105d855f48605aea131f5159a','ci/knowledge-two-files-host-draft/observer.py':'9cf8d68a7890c4f75d5e05933e8cfd7a1789be2b61cc576e11214d5cc4c57135','ci/txt-note-modal-draft/modal_quote.swift.txt':'90bb8b3a8256e2e9b5dbda4c4da8eee44a867e1df53c525766890e48e1969eeb','ci/knowledge-two-files-ui-draft/KnowledgeRoute.swift.in':'03eab69774580995a1608a0fb41a8512ee75dbc34eb0d3752da44338e1cca6c8','DuoReader/ImportedBook.swift':'b5c0eb8dcead9bd572595e24e7f2949d9426da6d5403a87cd9fffdb5b00abd0f','DuoReader/AtlasTopicCheck.swift':'e7775ca897a87beaea5c40e6de28a2de2b777fe6ba688fc69d1784f3dbb5ba06','DuoReader/AtlasBookDirectory.swift':'fe96957efa2f8a9d60bf0b54a40f4117357b1174b0b7c9ff7b431c523b7abefc'}
OLD='692f39746d0020579e37537b833c1c35ea4478bb5d2cd36cc0acb68368393d13';POST='7b954d87559ad970d74b08f39203c05996019b7226b0cddab10eb648120dacda'
ROUTE='8fa1b9330a06853fd9c94c49968621409bf9092146c5fba971604adedb63ae4c'
GENERATED={'DuoReader/StarAtlas.swift': '7b954d87559ad970d74b08f39203c05996019b7226b0cddab10eb648120dacda', 'DuoReader/PersonalShelf.swift': '2dd25e04694f2a03c334408e91161439cc24765033582c7a87e5c4d7f20f34bc', 'DuoReaderUITests/K2NoteSourceTests.swift': '532d099ee781c6f5e2ebf364d6e1ff51e13e38fe643998f28b9ba22c1d926063', 'Donor/Courier.swift': 'd90f418fec685403c406ffb05de29acb34c92cd3f684b3fd11216d5c3029ba57', 'Donor/project.yml': 'fc9f59f2cd2dd1bfabc59a28f2c2d8924b361171ce02004d76669b9503ea7eb3'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def git(repo,*a,input=None):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],input=input,timeout=120)
def exact(repo,p,h):
 f=repo/p;b=f.read_bytes();need(f.resolve()==f and f.is_file() and sha(b)==h and b==git(repo,'show','HEAD:'+p),'exact tracked input '+p);return b
def mod(repo,p):
 exact(repo,p,PINS[p]);s=importlib.util.spec_from_file_location('k2note_'+Path(p).stem,repo/p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def render(repo):
 repo=Path(repo).resolve();need(git(repo,'rev-parse',FREEZE+'^{tree}').decode().strip()==TREE,'exact K2 candidate freeze');git(repo,'merge-base','--is-ancestor',FREEZE,'HEAD')
 patch=exact(repo,PATCH,PATCH_SHA);need(patch==git(repo,'show',FREEZE+':'+PATCH),'exact original candidate patch')
 for p,h in PINS.items():exact(repo,p,h)
 old=exact(repo,'DuoReader/StarAtlas.swift',OLD)
 a=b'                        sourceTitle(hit)\n                        Text(quote).font(.callout).foregroundStyle(palette.silver).lineLimit(3)\n                        actions(hit, quote)\n'
 b=b'                        checkedTopic(quote, [hit]) {\n                            sourceTitle(hit)\n                            Text(quote).font(.callout).foregroundStyle(palette.silver).lineLimit(3)\n                            actions(hit, quote)\n                        }\n'
 need(old.count(a)==1,'exact candidate hunk');atlas=old.replace(a,b);need(sha(atlas)==POST,'exact K2 postimage')
 gen=mod(repo,'ci/knowledge-two-files-ui-draft/prepare.py').generate(repo);obs=mod(repo,'ci/knowledge-two-files-host-draft/observer.py').render(repo)
 raw=gen['KnowledgeTwoFilesTests.swift'];need(sha(raw)=='e7e9a49c949baf77399da054a3c08fab681c95af5b758e140268000d1f97a4c8','exact reused semantic Files helper')
 prefix=raw.decode().split('    private var fileBase = ""',1)[0];need(prefix.count('final class KnowledgeTwoFilesTests: XCTestCase')==1,'class anchor')
 prefix=prefix.replace('final class KnowledgeTwoFilesTests: XCTestCase','final class K2NoteSourceTests: XCTestCase')
 route=(HERE/'NoteRoute.swift.in').read_bytes();need(sha(route)==ROUTE,'exact route')
 def distinct(raw):
  need(b'K2|' in raw and b'com.jin.knowledge.probe' in raw,'exact callback anchors');return raw.replace(b'K2|',b'K2NOTE|').replace(b'com.jin.knowledge.probe',b'com.jin.k2note.probe')
 donor=gen['txt/project.yml'];need(donor.count(b'com.jin.knowledge.txtcourier')==1,'exact donor ID')
 out={'DuoReader/StarAtlas.swift':atlas,'DuoReader/PersonalShelf.swift':distinct(obs['DuoReader/PersonalShelf.swift']),'DuoReaderUITests/K2NoteSourceTests.swift':prefix.encode()+exact(repo,'ci/txt-note-modal-draft/modal_quote.swift.txt',PINS['ci/txt-note-modal-draft/modal_quote.swift.txt'])+route,'Donor/Courier.swift':distinct(obs['txt/Courier.swift']),'Donor/project.yml':donor.replace(b'com.jin.knowledge.txtcourier',b'com.jin.k2note.txtcourier')}
 need({n:sha(v) for n,v in out.items()}==GENERATED,'exact all generated sources')
 return out
