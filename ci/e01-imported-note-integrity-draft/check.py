"""Exact E01+E06 and A08 ordered source composition, no app/native."""
import argparse,hashlib,importlib.util,json,subprocess as sp,tempfile,sys,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE='501711fd4e7cc3e5faba47dd95eec545b6d0fa96';TREE='a0110d536dc0d1f0996a8d90fbde86f366c18302'
COMPOSE='ci/e01-e06-personalshelf-integration-draft/prepare.py';COMPOSE_REF='cf3206349d34e259220dfa3bb4ac1e086d347f37';COMPOSE_TREE='e61215d78d92afebf598718eccf4c262669ae2e3';COMPOSE_SHA='9d7cd1fccbb2df4da1ccbb614cc8f8e22d634c4eb9d9ca0bf0f3a6998f3923b3'
A08='ci/a08-stale-quote-draft/check.py';A08_REF='0eb934a6def710528b3f66f386f1ddb6cbea9725';A08_TREE='027960aa3a8db2421a51dbcae0e31f333c605ea6';A08_SHA='2e32471d6b018add68346e9900b1137317ae23133c76b1a990c7d00bffa017a4'
SHELF='DuoReader/PersonalShelf.swift';RECORD='DuoReader/ReadingRecord.swift';NOTE='DuoReader/ReadingNote.swift';SCREEN='DuoReader/ReaderScreen.swift'
PRE={SHELF:'53d208bbe85929ad1572a2c0387c4c14c0cda4df57a0b04a27c609b3267131b6',RECORD:'fc424bc90574359a1409df849e05f15ae5d63d7d0f93aa2b6a9ead172435e5f6',NOTE:'34fc70f4bc80e196a6700aa951604ba37f5a480ae02287d1d3ab7b562043b6ff'}
POST={SHELF:'4edc2aeea7009d74e7921486c370437c409a91fe2df2556172bfd71b623e1427',RECORD:'2a1c4cde292da7151c4aa59972daf0c8760967d8a23a3cec36ed725ce43043a0',NOTE:'cb10b7cd4a71e027ba6eac2353e472b85865ac8d74a4b5744764008829375dfb'}
MAP='f5492beadb1227b20dc19a47a9a01c0342104a00cd22592903a85ffcae85af61'
PATCH='7eeb0f6386dbe8ea3da6b0d0e59124a255f8caceb59056fbfbe4a2b54936cacb';HELPER='32a43444dbe802a0c50ee2126e8795b2edfadeb33b897ec2be8b25c8433b6d23';FIXTURE='d732d1898b8cdb685e56951274405a001cf36fd5c716dbac9e9f13cc3a58dd29'
SUPPORT={'DuoReader/ReadingWindow.swift':'a78144cebaa679d306019b0982c1e9ab8091953b5beb45d47d1c2b15c43658ff','DuoReader/ReaderLayout.swift':'66208d475a9026081367d4d42053dd44bdd6356cf8a0c23991e8eac11e33ac06','DuoReader/LibraryTexts.swift':'051c91a158f081d937e6cc469901e6a2d9dc8fd9f53d8cadcbcf7e64bb4385d8'}
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def mapsha(x):return sha(json.dumps(x,sort_keys=True,separators=(',',':')).encode())
def git(repo,*args):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*args],timeout=120)
def exact_module(root,ref,path,freeze,tree,digest,name):
 need(git(root,'rev-parse',freeze+'^{tree}').decode().strip()==tree,'exact dependency freeze');git(root,'merge-base','--is-ancestor',freeze,ref)
 folder=str(Path(path).parent);need(git(root,'ls-tree','-r',freeze,'--',folder)==git(root,'ls-tree','-r',ref,'--',folder),'unchanged dependency package')
 file=root/path;raw=file.read_bytes();need(file.resolve()==file and file.stat().st_nlink==1 and sha(raw)==digest and raw==git(root,'show',freeze+':'+path)==git(root,'show',ref+':'+path),'exact dependency module')
 spec=importlib.util.spec_from_file_location(name,file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def transform(before,patch,helper):
 need({n:sha(v) for n,v in before.items()}==PRE and sha(patch)==PATCH and sha(helper)==HELPER,'exact ordered input')
 with tempfile.TemporaryDirectory() as d:
  root=Path(d)
  for n,raw in before.items():p=root/n;p.parent.mkdir(exist_ok=True);p.write_bytes(raw)
  pf=root/'patch';pf.write_bytes(patch)
  names={x.split(b'\t',2)[2].decode() for x in git(root,'apply','--numstat','-z',str(pf)).split(b'\0') if x}
  need(names==set(PRE),'exact three-path patch')
  git(root,'apply','--check','--whitespace=error',str(pf));git(root,'apply','--whitespace=error',str(pf));after={n:(root/n).read_bytes() for n in PRE}
  need({n:sha(v) for n,v in after.items()}==POST and after[SHELF].count(helper)==1,'exact postimages')
  git(root,'apply','--reverse','--check',str(pf));git(root,'apply','--reverse',str(pf));need({n:(root/n).read_bytes() for n in PRE}==before,'exact reversal')
 return after
def reconstruct(root,ref):
 root=root.resolve();need(git(root,'rev-parse','HEAD').decode().strip()==ref and git(root,'rev-parse',BASE+'^{tree}').decode().strip()==TREE,'exact baseline');git(root,'merge-base','--is-ancestor',BASE,ref)
 e=exact_module(root,ref,COMPOSE,COMPOSE_REF,COMPOSE_TREE,COMPOSE_SHA,'e01e06_exact_integrity')
 a=exact_module(root,ref,A08,A08_REF,A08_TREE,A08_SHA,'a08_exact_integrity')
 _,overlay,_,expected,_=e.load(root,ref);_,final=overlay.reconstruct(root,ref)
 report,_,updated=a.check(root,ref)
 need(report['hostInputs'][RECORD]==PRE[RECORD] and expected[SHELF]==PRE[SHELF] and sha(updated[NOTE])==PRE[NOTE],'exact disjoint ordered dependency')
 base={**final,**updated};need(len(base)==38,'ordered source scope38')
 before={n:base[n] for n in PRE};after=transform(before,(HERE/'imported-note-integrity.patch').read_bytes(),(HERE/'ImportedNoteSource.swift').read_bytes())
 target={**base,**after};need(len(target)==38 and set(n for n in target if target[n]!=base[n])==set(PRE),'exact new delta')
 host={'ReadingRecord.swift':target[RECORD],'CuratedNoteQuote.swift':a.extract(updated[SCREEN]),'ImportedNoteSource.swift':(HERE/'ImportedNoteSource.swift').read_bytes(),'ImportedNoteIntegrityChecks.swift':(HERE/'ImportedNoteIntegrityChecks.swift').read_bytes()}
 need(sha(host['ImportedNoteIntegrityChecks.swift'])==FIXTURE,'exact fixture')
 for p,h in SUPPORT.items():
  raw=target[p] if p in target else git(root,'show',ref+':'+p);need(sha(raw)==h,'exact host input '+p);host[Path(p).name]=raw
 digest=mapsha({n:sha(raw) for n,raw in target.items()});need(digest==MAP,'exact new ordered 38-path map')
 return before,after,host,digest
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);p.add_argument('--out',type=Path);a=p.parse_args();root=a.repo.resolve();os.chdir(root);_,_,host,digest=reconstruct(root,a.ref)
 if a.out:
  out=a.out.resolve();need(out!=root and root not in out.parents and not out.exists(),'fresh host outside');out.mkdir()
  for n,raw in host.items():
   with (out/n).open('xb') as f:f.write(raw)
 print('E01_IMPORTED_NOTE_INTEGRITY_SOURCE_ONLY_OK',digest)
