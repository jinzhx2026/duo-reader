"""Exact actual36 extraction; no product storage, no native/Swift invocation."""
import argparse,hashlib,importlib.util,json,os,subprocess as sp,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
REF='cea731705116328dee810ca895457f51ba23f981';TREE='2f1a07eca6030abd9ef1c188c0ff50e73857b09a'
ACT='78e94919ff2500b96f36e271248faf99b0763621';ACT_TREE='6d0a2ebc1246d6cae466db487b587b5fe17bb7c0';MAP='29ff3025ee7fa8f480c8257e0d1c27defbd748b84c8053aa3f7c4a730beb8d3f'
RUN='ci/combined36-purge-filelist-draft/run.py';PATCH='ci/f04-live-citation-recheck-draft/live-citation-recheck.patch';PATCH_SHA='951da7b61da7ff24413fd0b06aadac801bed2f81b37e83aab69e64cd4bc18b79'
CIT='DuoReader/CitationReview.swift';PRE='11c9cfb6dff53c16a62981b03a648d1997d56fea3b4ffb11705efc0a861b918c';POST='b8f2d7dcd59d0d16139b9413a0bbb72f81f752cbc4de4e4795885ccfbbd742d5'
DEPENDENCIES={'DuoReader/PersonalShelf.swift':'088dab4d780cef788362bfbc9e12480e4d0e6d4f4919b47258c79eeb8bb57059','DuoReader/CollectionPassages.swift':'6df6cc1f17643bb267c7ae6a97af240bb0fcfcb95b8abed325df3e850e99e3c0','DuoReader/ReadingRecord.swift':'fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6','DuoReader/ReadingWindow.swift':'a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff','DuoReader/ReaderLayout.swift':'66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06'}
GENERATED={'old/CitationWorker.swift': '9a9c1ec7eac6aa4d634968483fcb43d53187d87400739cc682a7dca97c66b7df', 'new/CitationWorker.swift': '0caaf96606627de7e4dd73e33fa9dd088a07b43d93c403172a7529a9e3aa15a4', 'common/VolumeSnapshot.swift': '290536e9d5082a8e117fa217a42458faef54ba6d640b57a38861d986b620297a', 'common/CollectionSource.swift': '9631461b0d81fe468d13fb413dc21fa6fcc72a99f5f491f348219d42b04c62f0', 'common/ReadingRecord.swift': 'fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6', 'common/ReadingWindow.swift': 'a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff', 'common/ReaderLayout.swift': '66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06', 'common/SyntheticParser.swift': '4446438873fea1b8069db62e98af192e558a9e55c1e3edc39074317988a5c20f', 'common/F04Checks.swift': '0a1cccf3e8717c93062f9522b369bb787464e63ecd16c716fb2e86b3a931607f'}
TEMPLATES={'SyntheticParser.swift': '4446438873fea1b8069db62e98af192e558a9e55c1e3edc39074317988a5c20f', 'F04Checks.swift': '0a1cccf3e8717c93062f9522b369bb787464e63ecd16c716fb2e86b3a931607f'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,path,ref,h=None):
 p=repo/path;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and raw==git(repo,'show',ref+':'+path)==git(repo,'show','HEAD:'+path) and (h is None or sha(raw)==h),'exact tracked source '+path);return raw
def extract(citation):
 text=citation.decode();a='    // Reopen both sides for every navigation.';b='        let work = Task.detached';c='        let result = await withTaskCancellationHandler';d='        guard !Task.isCancelled,'
 need(all(text.count(x)==1 for x in (a,b,c,d)),'exact detached worker boundaries')
 prefix=text.split(a,1)[0];worker=b+text.split(b,1)[1].split(c,1)[0];awaitline=c+text.split(c,1)[1].split(d,1)[0]
 # Only the outer store-candidate/main-actor checks are omitted; fixture passes recorded Data directly.
 return (prefix+'    static func worker(_ candidates: [(CollectionPassages.Source, String, Data)], matching pair: Suggestion?) async -> [Suggestion] {\n'+worker+awaitline+'        return result\n    }\n}\n').encode()
def render(repo):
 repo=Path(repo).resolve();ref=git(repo,'rev-parse','HEAD').decode().strip()
 for r,t in ((REF,TREE),(ACT,ACT_TREE)):
  need(git(repo,'rev-parse',r+'^{tree}').decode().strip()==t,'exact frozen history');git(repo,'merge-base','--is-ancestor',r,ref)
 old=exact(repo,CIT,ACT,PRE);patch=exact(repo,PATCH,REF,PATCH_SHA);exact(repo,RUN,ACT,'727d335e9a7eefe2ce1611f07ef56c37880b9e2df051940fc72bebfd728b3c75')
 spec=importlib.util.spec_from_file_location('exact_f04_actual36',repo/RUN);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 cwd=Path.cwd();os.chdir(repo)
 try:
  _,_,_,_,_,overlay,_,mapping,_,_,_=m.load(repo,ref);_,final=overlay.reconstruct(repo,ref)
 finally:os.chdir(cwd)
 need(len(final)==36 and m.mapsha(mapping)==MAP and CIT not in final,'exact actual36 source map')
 need({n:sha(final[n]) for n in DEPENDENCIES}==DEPENDENCIES,'exact actual36 host support')
 with tempfile.TemporaryDirectory() as t:
  root=Path(t).resolve();p=root/CIT;p.parent.mkdir();p.write_bytes(old);p.chmod(0o644)
  git(root,'apply','--check',str(repo/PATCH));git(root,'apply',str(repo/PATCH));new=p.read_bytes();need(sha(new)==POST,'exact candidate postimage')
  git(root,'apply','-R',str(repo/PATCH));need(p.read_bytes()==old,'exact reversible candidate')
 shelf=final['DuoReader/PersonalShelf.swift'].decode();start='struct VolumeSnapshot: Sendable {';end='// Begin visible reading'
 need(shelf.count(start)==shelf.count(end)==1,'exact snapshot region')
 snapshot=(start+shelf.split(start,1)[1].split(end,1)[0]).strip()+'\n'
 passes=final['DuoReader/CollectionPassages.swift'].decode();a='    struct Source: Equatable, Sendable {';end='\n    // Process-local only'
 need(passes.count(a)==passes.count(end)==1,'exact source declaration region')
 source=a+passes.split(a,1)[1].split(end,1)[0]
 out={'old/CitationWorker.swift':extract(old),'new/CitationWorker.swift':extract(new),'common/VolumeSnapshot.swift':('import Foundation\nimport CryptoKit\n\n'+snapshot).encode(),'common/CollectionSource.swift':('import Foundation\n\nactor CollectionPassages {\n'+source+'}\n').encode()}
 for n in ('ReadingRecord.swift','ReadingWindow.swift','ReaderLayout.swift'):out['common/'+n]=final['DuoReader/'+n]
 for n in ('SyntheticParser.swift','F04Checks.swift'):
  raw=(HERE/n).read_bytes();need(sha(raw)==TEMPLATES[n],'exact synthetic fixture');out['common/'+n]=raw
 need({n:sha(x) for n,x in out.items()}==GENERATED,'exact generated worker/support inventory')
 return out
def stage(repo,out):
 repo,out=Path(repo).resolve(),Path(out).resolve();need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint source')
 rows=render(repo);out.mkdir(mode=0o700)
 for n,raw in rows.items():
  p=out/n;p.parent.mkdir(exist_ok=True)
  with p.open('xb') as f:f.write(raw)
 return {n:sha(v) for n,v in rows.items()}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();print(json.dumps(stage(a.repo,a.out),sort_keys=True))
