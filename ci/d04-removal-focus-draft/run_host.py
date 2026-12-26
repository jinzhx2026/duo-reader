"""Pure actual Swift model host fixture; no CollectionStore instance or iOS execution."""
import argparse,hashlib,platform,re,subprocess as sp,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
PAIRS={'ffeab69667e91dd8ac37d33c6b09890c283958f04b38bd55b4c797d68f4f674a':'35461b1e43edec67c4a142beb3b5ca9dd3b040f58ba6e32ea8ca7cc9094dcd3f','cb54b3a40b0799377b746f8453479863174908dd888cff0434eba6209fac4d41':'e981c99667f4945fb9ddca412e7e9672f5bae62579072ee56ec86f4fa640a3ae'}
PINS={'DuoReader/DuoReaderApp.swift':'d3dfaba6264999198f5367e4c1536715ee3d5ce73e8dae2d9a47db9fbd9b06f9','DuoReader/LibraryTexts.swift':'051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8','DuoReader/LibraryCatalog.swift':'1dec9eb355a2adca7c7d89db3f6f36720c55a3d5f0b7e410eaac757ce513dec9'}
FIXTURE='bca3fed7f04e46f41bad9a6a4ced94aa5e5b41bbe09baf46564e20f3a024e5cb'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(root,p):
 f=root/p;need(f.resolve()==f and f.is_file(),'unsafe source');return f.read_bytes()
def split(text,marker):
 found=[m.start() for m in re.finditer(r'^'+re.escape(marker),text,re.M)];need(len(found)==1,'source extraction anchor');return text[:found[0]],text[found[0]:]
def extract(repo,out):
 repo=Path(repo).resolve();out=Path(out).resolve();need(not out.exists() and not out.is_relative_to(repo),'fresh disjoint extraction');out.mkdir(mode=0o700)
 store=exact(repo,'DuoReader/CollectionStore.swift');rules=exact(repo,'DuoReader/SourcePolicy.swift');need(PAIRS.get(sha(store))==sha(rules),'exact candidate/region pair drift')
 for p,h in PINS.items():need(sha(exact(repo,p))==h,'reviewed support drift '+p)
 fixture=exact(HERE,'D04RemovalFocusChecks.swift');need(sha(fixture)==FIXTURE,'host fixture drift')
 # Same scoped extraction as previously successful shared Collection fixture;
 # only actual pure pre-store model + post-store HallRack/Directory, not iOS.
 rule,_=split(rules.decode(),'@MainActor');index,_=split(store.decode(),'@MainActor');_,racks=split(store.decode(),'struct HallRack {');racks=racks.split('\n#if targetEnvironment',1)[0]+'\n'
 _,book=split(exact(repo,'DuoReader/DuoReaderApp.swift').decode(),'struct Book: Identifiable {');book=book.split('\n#if targetEnvironment',1)[0]+'\n'
 need(book.count('VolumeSnapshot')==1 and 'var preparedSnapshot: VolumeSnapshot? = nil' in book and 'var preparedImport: Bool { preparedSnapshot != nil }' in book,'Book optional type shape drift')
 # Uninhabited type only: actual Book has nil optional. Model/fixture never
 # references it, parser/reader/restore methods do not exist here.
 for text in (rule,index,racks,fixture.decode(),exact(repo,'DuoReader/LibraryTexts.swift').decode(),exact(repo,'DuoReader/LibraryCatalog.swift').decode()):need(not re.search(r'\b(VolumeSnapshot|preparedSnapshot|preparedImport)\b',text),'fixture used unavailable snapshot')
 blobs={'Rules.swift':rule,'Index.swift':index+racks,'Book.swift':'import SwiftUI\nenum VolumeSnapshot: Sendable {}\n'+book}
 for n,v in blobs.items():(out/n).write_text(v)
 return {n:sha(v.encode()) for n,v in blobs.items()}
def run(repo):
 need(platform.system()=='Darwin' and platform.machine()=='arm64','Mac host only')
 sdk=sp.check_output(['xcrun','--sdk','macosx','--show-sdk-path'],text=True,timeout=30).strip();need(Path(sdk).is_dir(),'actual Mac SDK required')
 need(sp.check_output(['xcodebuild','-version'],text=True,timeout=30).splitlines()==['Xcode 27.3','Build version 27C47'],'reviewed toolchain required')
 with tempfile.TemporaryDirectory(prefix='d04-pure-model-') as d:
  out=Path(d).resolve()/'sources';extract(repo,out);exe=out/'check'
  sp.run(['xcrun','--sdk','macosx','swiftc','-swift-version','5','-sdk',sdk,*[str(out/p) for p in ('Rules.swift','Index.swift','Book.swift')],str(repo/'DuoReader/LibraryTexts.swift'),str(repo/'DuoReader/LibraryCatalog.swift'),str(HERE/'D04RemovalFocusChecks.swift'),'-o',str(exe)],timeout=300,check=True)
  result=sp.check_output([str(exe)],text=True,timeout=120);need(result.splitlines()==['D04_REMOVAL_FOCUS_CHECKS_OK'],'actual model fixture marker');print(result.strip())
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--extract-only',type=Path);a=p.parse_args()
 if a.extract_only:print(extract(a.repo,a.extract_only))
 else:run(a.repo.resolve())
