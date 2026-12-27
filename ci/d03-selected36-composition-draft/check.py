"""D03 single-path source composition over actual selected36; no formal writes."""
import argparse,hashlib,json,os,subprocess as sp,types
from pathlib import Path
LIB='DuoReader/LibraryView.swift'
ACT='79523b11180041ffaadcdb7b52a444a700226812';ACT_TREE='f3977b8ff6d90bd003c10eab9f5b573137f721b7'
WF='.github/workflows/duo-combined36-f02-f03-e06-d06-selected-compile-v2-depth1024.yml';WF_SHA='edfead0d5c03c4d7d06bc2d9f2efc7b3b894a03c66fd23153815702957f9fc8a'
SCOPE='ci/combined36-f02-f03-e06-d06-compile-v2-draft/scope.py';SCOPE_SHA='05ed01c3507c7f84ffa93b1e5c8c8b9f618075a86552cda75ce5b5f5c43d9f08'
D03=('b42f58de9f03b8a5d802a0e72053e09c3d72f5ac','1a7534442594bb1a27755d77ca37a4da169e6319','ci/d03-live-reduction-draft/live-reduction.patch','521c4cc2426f9d803d11c4c99f0f396ecb7cd8deb1e15c9d1d446cf1ed77d5b7')
D04=('b9fdfefbada886a72b9609ea4cbcf94c7f96a150','fb0ba20973bff680edd241cd1f3aa383ab8b10e2','ci/d04-native-ui-draft/d04-selected-rack-after-combined35.patch','aa4c5304084e5bc4644e4475b86ec7953d98a713ddc1ccb2b537e31946d7ad78')
PURGE=('9eff3c142143005d5f48949daa469c7bd8abf290','b2db927f73ef53f2c0e3e675936f8928363c1f7a','ci/d04-consumer-purge-followup-draft/consumer-purge.patch','832670915a381d88e2a4cbdc37c766addf4237c2e11d82023b611a76747e3a0d')
A05=('a85cd87f08fc307311276a97049c892d3ae426cd','66dfea528dae67540a231495d8f22e92a5b7ced6','ci/a05-system-restore-draft/restore.patch','87fd70767f09677ee5ffd92e892cb2dab99aeacfdf40ec0cae6c49ecd29b0412')
F04=('c405f47cfaefef30e0d9844ee43aa9f2d3b777d6','51dfa47f7e894a5436c84e295e101b72bb57a55a','ci/f04-selected37-source-draft/scope.py','4826fb3890d26d55dd408e17ee9c7a0e48964e4479c579acf564d8eca00998d3')
FORMAL='34660558828a15d1ac624154c89623c2b22d80649541cff7505e2ba96bcf20a1'
D03POST='86080b6cce5d7b81350d132da4a3d822828f1eb3842bf1e8f507f828e5291f8d'
CONSUMER='1e1bf8f9d025257238b8bf4fc1aa8ca2083459dc7b5b9034b525d2ff0dc78826'
PRE='dfbc91f6fa49eec80b72b771e502cf536d856b9d7b7d6d147930c454606825bc';POST='ec3473c59cf9028d517da1b036711d7970f41fe0db952848677e511a89792406'
A05POST='5940bdc08b181950835b5c8c9f95f95319c8eb51886606532358e6b2e4863e21';BOTH='69fa75f2a874985556385897dd3017cda6d2f52a2ff1d352f3131acbc8f52d15'
OLD_FULL='b628f89749ef9e42fccb378c47c8e20a772a130fade510cc0899c3b78b31942f';NEW_FULL='993806df8ec25db654eeccd14b586f7e89c0f3464aca634693983519d1e4744b'
OLD_MAP='7063aa611a2bfeedb350fcc81cefb9d30da512362b6d9973f5a2bd1336c46542';NEW_MAP='dcfed61e1bc1722dc262193070a8a218c7dee777f10877661dfd9337e326269b'
SUPPORT={'DuoReader/ArchiveCourse.swift':'f750a0535c89b8aa988e48ae415fd161e2e8e27cb2eaca1525263bd0d9efebc1','DuoReader/LibraryCatalog.swift':'1dec9eb355a2adca7c7d89db3f6f36720c55a3d5f0b7e410eaac757ce513dec9'}
def need(x,msg):
 if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def hashes(rows):return {n:sha(b) for n,b in rows.items()}
def digest(rows):return sha(canon(hashes(rows)))
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def exact(repo,ref,tree,n,h):
 need(git(repo,'rev-parse',ref+'^{tree}').decode().strip()==tree,'exact source tree');git(repo,'merge-base','--is-ancestor',ref,'HEAD')
 p=repo/n;raw=p.read_bytes();need(p.is_file() and p.resolve()==p and p.stat().st_nlink==1 and sha(raw)==h and raw==git(repo,'show',ref+':'+n)==git(repo,'show','HEAD:'+n),'exact tracked source '+n)
 return raw
def load(raw,path):
 m=types.ModuleType('d03_composition_'+path.stem);m.__file__=str(path);exec(compile(raw,str(path),'exec'),m.__dict__);return m
def inputs(repo):
 repo=Path(repo).resolve();need(Path.cwd().resolve()==repo,'run from exact repo root')
 exact(repo,ACT,ACT_TREE,WF,WF_SHA);need(git(repo,'diff-tree','--no-commit-id','--name-status','-r',ACT).decode().strip()=='A\t'+WF,'exact actual workflow-only activation')
 m=load(exact(repo,ACT,ACT_TREE,SCOPE,SCOPE_SHA),repo/SCOPE)
 patches=[exact(repo,*p) for p in (D03,D04,PURGE,A05)]
 need(all(m.patch_paths(p)==[LIB] for p in patches),'one source path per exact patch')
 return m,patches
def compose(m,old,patches):
 d,c,q,a=patches
 need(sha(old)==PRE and [sha(p) for p in patches]==[x[3] for x in (D03,D04,PURGE,A05)],'exact selected36 preimage and reviewed patches')
 def apply(x,p,reverse=False):return m.apply(x,p,LIB,reverse)
 consumer=apply(old,q,True);formal=apply(consumer,c,True)
 need(sha(consumer)==CONSUMER and sha(formal)==FORMAL and apply(apply(formal,c),q)==old,'exact prior D04 chain preserved')
 d03=apply(formal,d);new=apply(old,d)
 need(sha(d03)==D03POST and sha(new)==POST and apply(new,d,True)==old,'exact original D03 forward/reverse')
 need(apply(apply(d03,c),q)==new and apply(apply(new,q,True),c,True)==d03,'D03 commutes with exact ordered D04 chain')
 a05=apply(old,a);both=apply(new,a)
 need(sha(a05)==A05POST and sha(both)==BOTH and apply(a05,d)==both and apply(both,a,True)==new and apply(both,d,True)==a05,'A05 disjoint optional future algebra only')
 return new
def source(repo):
 repo=Path(repo).resolve();m,p=inputs(repo);rows=m.source_rows(repo);_,selected=m.assembly(repo)
 need(len(rows)==131 and digest(rows)==OLD_FULL and len(selected)==36 and digest(selected)==OLD_MAP and all(sha(rows[n])==h for n,h in SUPPORT.items()),'exact actual selected36 baseline/dependencies')
 new=compose(m,rows[LIB],p);out={**rows,LIB:new};delta={**selected,LIB:new}
 need(digest(out)==NEW_FULL and digest(delta)==NEW_MAP and [n for n in rows if rows[n]!=out[n]]==[LIB],'only D03 single selected path; no A05 or F04')
 return out,dict(actualPriorCompile='52099995241',priorMap=OLD_MAP,priorFull=OLD_FULL,selectedMap=NEW_MAP,fullMap=NEW_FULL,changed={LIB:POST},actualCompile=False,native=False)
def audit37(repo,oldrows):
 repo=Path(repo).resolve();f=load(exact(repo,*F04),repo/F04[2]);rows,report=f.source(repo)
 # Refer only to still-pending selected37; no candidate is assembled here.
 need(report['fullMap']=='6cee49270fef2c90bdc1e8f815a74064987a0cf00d7ad4e9c85f066ddf38dca9' and rows[LIB]==oldrows[LIB] and all(sha(rows[n])==h for n,h in SUPPORT.items()),'same pending selected37 LibraryView/dependencies')
 return report['fullMap']
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--out',type=Path);a=p.parse_args();rows,report=source(a.repo)
 if a.out:
  out=a.out.resolve();repo=a.repo.resolve();need(not out.exists() and not out.is_relative_to(repo) and out.parent.is_dir(),'fresh disjoint single-file output')
  with out.open('xb') as f:f.write(rows[LIB])
 print(canon(report).decode())
