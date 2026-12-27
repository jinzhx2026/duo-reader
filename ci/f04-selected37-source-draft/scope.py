"""Exact selected36 + single host-validated F04 publication candidate. No compile/native."""
import argparse,hashlib,json,os,subprocess as sp,types
from pathlib import Path
SCOPE='ci/combined36-f02-f03-e06-d06-compile-draft/scope.py';SCOPE_SHA='576bb41ec44f6401ca701b114164a4331505b8f24e7c4baa2730e279bad05220'
HOST='ci/f04-live-citation-host-draft/prepare.py';HOST_SHA='0f815639883123dfd6045a7a29af7d0105b39a3d88fa475e3efaeca32f468c14'
PATCH='ci/f04-live-citation-recheck-draft/live-citation-recheck.patch';PATCH_SHA='951da7b61da7ff24413fd0b06aadac801bed2f81b37e83aab69e64cd4bc18b79'
CIT='DuoReader/CitationReview.swift';PRE='11c9cfb6dff53c16a62981b03a648d1997d56fea3b4ffb11705efc0a861b918c';POST='b8f2d7dcd59d0d16139b9413a0bbb72f81f752cbc4de4e4795885ccfbbd742d5'
OLD_MAP='7063aa611a2bfeedb350fcc81cefb9d30da512362b6d9973f5a2bd1336c46542';NEW_MAP='e575cfd599c6f39523ed7e4026e785c092a5994e942be0b0c103474971bb1ae6'
OLD_FULL='b628f89749ef9e42fccb378c47c8e20a772a130fade510cc0899c3b78b31942f';NEW_FULL='6cee49270fef2c90bdc1e8f815a74064987a0cf00d7ad4e9c85f066ddf38dca9'
ACTUAL={'79523b11180041ffaadcdb7b52a444a700226812':('f3977b8ff6d90bd003c10eab9f5b573137f721b7','.github/workflows/duo-combined36-f02-f03-e06-d06-selected-compile-v2-depth1024.yml','edfead0d5c03c4d7d06bc2d9f2efc7b3b894a03c66fd23153815702957f9fc8a'),
 '253b0de32e9d11f6e00ccf28189ec6c2265b56e1':('276b249404501392a2403db4516152da352b2534','.github/workflows/duo-f04-extracted-live-citation-host-depth1024-v2.yml','1f943a3befd096a7b30e421379d68892f0741b9a669ec905e6e10c21c13f164b')}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def hashes(rows):return {n:sha(b) for n,b in rows.items()}
def mapsha(rows):return sha(canon(hashes(rows)))
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,n,h,ref='HEAD'):
 p=repo/n;raw=p.read_bytes();need(p.resolve()==p and p.is_file() and p.stat().st_nlink==1 and sha(raw)==h and raw==git(repo,'show','HEAD:'+n)==git(repo,'show',ref+':'+n),'exact source '+n);return raw
def module(repo,n,h):
 m=types.ModuleType('f04_selected37_'+Path(n).stem);m.__file__=str(repo/n);exec(compile(exact(repo,n,h),m.__file__,'exec'),m.__dict__);return m
def source(repo):
 repo=Path(repo).resolve();need(Path.cwd().resolve()==repo,'exact repository root')
 for ref,(tree,path,digest) in ACTUAL.items():
  need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree and git(repo,'diff-tree','--no-commit-id','--name-status','-r',ref).decode().strip()=='A\t'+path,'exact actual activation identity');git(repo,'merge-base','--is-ancestor',ref,'HEAD');exact(repo,path,digest,ref)
 m=module(repo,SCOPE,SCOPE_SHA);host=module(repo,HOST,HOST_SHA);_,selected=m.assembly(repo);full=m.source_rows(repo)
 need(len(selected)==36 and mapsha(selected)==OLD_MAP and len(full)==131 and mapsha(full)==OLD_FULL and CIT not in selected,'exact compiled selected36')
 old=full[CIT];patch=exact(repo,PATCH,PATCH_SHA);need(sha(old)==PRE==host.PRE and host.POST==POST and m.patch_paths(patch)==[CIT],'exact host-validated single patch')
 new=m.apply(old,patch,CIT);need(sha(new)==POST and m.apply(new,patch,CIT,True)==old and m.apply(old,patch,CIT)==new,'exact reversible postimage')
 need(sha(host.extract(new))==host.GENERATED['new/CitationWorker.swift'],'exact actual Apple-validated extracted worker bytes')
 # F02 changes the containing worker, not Source declaration. Verify actual
 # extracted dependency bytes match the earlier F04 Apple host executable.
 shelf=full['DuoReader/PersonalShelf.swift'].decode();a='struct VolumeSnapshot: Sendable {';z='// Begin visible reading';need(shelf.count(a)==shelf.count(z)==1,'exact actual snapshot boundaries')
 snapshot=(a+shelf.split(a,1)[1].split(z,1)[0]).strip()+'\n'
 passes=full['DuoReader/CollectionPassages.swift'].decode();a='    struct Source: Equatable, Sendable {';z='\n    // Process-local only';need(passes.count(a)==passes.count(z)==1,'exact source boundaries')
 dependencies={'common/VolumeSnapshot.swift':('import Foundation\nimport CryptoKit\n\n'+snapshot).encode(),'common/CollectionSource.swift':('import Foundation\n\nactor CollectionPassages {\n'+a+passes.split(a,1)[1].split(z,1)[0]+'}\n').encode()}
 for n in ('ReadingRecord.swift','ReadingWindow.swift','ReaderLayout.swift'):dependencies['common/'+n]=full['DuoReader/'+n]
 need({n:sha(b) for n,b in dependencies.items()}=={n:host.GENERATED[n] for n in dependencies},'exact historical F04 extracted dependency bytes')
 final={**full,CIT:new};delta={**selected,CIT:new}
 need(len(delta)==37 and mapsha(delta)==NEW_MAP and len(final)==131 and mapsha(final)==NEW_FULL and {n for n in full if full[n]!=final[n]}=={CIT},'exact independent selected37 complete source')
 return final,dict(version='F04-SELECTED37-SOURCE-1',actualCompile='52099995241',actualExtractedHost='52102876876',selected36Map=OLD_MAP,selected37Map=NEW_MAP,previousFull=OLD_FULL,fullMap=NEW_FULL,changed={CIT:POST},sourceSHA256=hashes(final),extractedWorkerSHA256=host.GENERATED['new/CitationWorker.swift'],scope='exact source composition only, not actual app or UI')
def prepare(repo,out):
 repo,out=map(lambda p:Path(p).resolve(),(repo,out));need(not out.exists() and not out.is_relative_to(repo) and not repo.is_relative_to(out),'fresh disjoint source')
 rows,report=source(repo);out.mkdir(mode=0o700)
 for n,b in rows.items():
  p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o644)
 return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(canon(prepare(a.repo,a.out)).decode())
