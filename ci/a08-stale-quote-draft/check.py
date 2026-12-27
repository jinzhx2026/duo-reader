"""Exact A08 stale quote candidate reconstruction and reversal; no native."""
import argparse,hashlib,importlib.util,json,os,re,stat,subprocess as sp,tempfile,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
A08='078d29d84bf12ff9511c70002a9b97445f40bdc9';TREE='5b63ef15bb3cc5f2c0db96dd075bf59ef0534551'
PREP='ci/a08-direct-entry-draft/prepare.py';PREP_SHA='9872e0a69e1e70b670c4dccea83acf32c21abc67dafe3e2de995fefe613307ff'
READER='DuoReader/ReaderScreen.swift';NOTE='DuoReader/ReadingNote.swift'
PRE={READER:'edb3a5fad3830855c2f16d9b8d5de132fba20ad0ea471f30ffdf8a81c0b38aa3',NOTE:'bc8a7fe3eb4caa108e9a8f0dc2818859003b50e5828af8f2fec06bb8324a633a'}
POST={READER:'c0c214549f66f80d16d117bf2ba7ed5dd73cff7abfca0ee7a1cdebb64a3318e4',NOTE:'34fc70f4bc80e196a6700aa951604ba37f5a480ae02287d1d3ab7b562043b6ff'}
PATCH='45d9e22bf84889329eb5c1ce358ae01b68096342d2881c39d8513625eb8513dc'
HELPER='793edc55a48b2046b77149bee1f6fda50e25cc028dd3ef18d6ae9c6cf4e4187e'
OLD_MAP='5e8a28e2ea276d957037b4e2c61ef69d8244ad1ebec73884172f46c8cf9613e2'
def need(ok,msg):
 if not ok:raise RuntimeError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def mapsha(x):return sha(json.dumps(x,sort_keys=True,separators=(',',':')).encode())
def git(repo,*a):return sp.check_output(['git','--no-replace-objects','-C',str(repo),*a],timeout=120)
def regular(p):
 s=p.lstat();need(p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_nlink==1,'safe exact file');return p.read_bytes()
def exact(repo,ref,n,h):
 raw=regular(repo/n);need(sha(raw)==h==sha(git(repo,'show',ref+':'+n)),'exact source '+n);return raw
def extract(raw):
 a=raw.index(b'// Curated note source selection:');b=raw.index(b'struct ReaderScreen: View {',a);out=raw[a:b]
 need(sha(out)==HELPER,'exact actual extracted pure helper');return out
def check(repo,ref):
 repo=Path(repo).resolve();need(re.fullmatch('[a-f0-9]{40}',ref) and git(repo,'rev-parse',ref).decode().strip()==ref,'exact ref')
 need(git(repo,'rev-parse',A08+'^{tree}').decode().strip()==TREE,'exact direct entry freeze');git(repo,'merge-base','--is-ancestor',A08,ref)
 need(git(repo,'ls-tree','-r',A08,'--','ci/a08-direct-entry-draft')==git(repo,'ls-tree','-r',ref,'--','ci/a08-direct-entry-draft'),'exact A08 source package')
 raw=regular(HERE/'stale-note-quote.patch');need(sha(raw)==PATCH,'exact reversible patch')
 with tempfile.TemporaryDirectory(prefix='a08-stale-exact-') as d:
  t=Path(d).resolve();root=t/'repo';sp.run(['git','clone','-q','--shared','--no-checkout',str(repo),str(root)],check=True,timeout=120);git(root,'checkout','-q','--detach',ref)
  exact(root,ref,PREP,PREP_SHA)
  spec=importlib.util.spec_from_file_location('a08_existing_direct_source',root/PREP);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
  for script in ('ci/combined36-purge-filelist-draft/run.py',PREP):
   sp.run([sys.executable,'-I','-B',script,'prepare','--ref',ref],cwd=root,check=True,stdout=sp.DEVNULL,timeout=240)
  cwd=Path.cwd()
  try:
   os.chdir(root);_,_,_,_,initial,final,expected=a.reconstruct(root,ref)
  finally:os.chdir(cwd)
  need(mapsha(expected)==OLD_MAP and len(expected)==36,'exact A08 previously compiled postimage scope')
  work=t/'patch';(work/'DuoReader').mkdir(parents=True);(work/READER).write_bytes(regular(root/READER));(work/NOTE).write_bytes(regular(root/NOTE))
  exact(root,ref,a.PATCH,a.PATCH_SHA)
  before={n:regular(work/n) for n in PRE};need({n:sha(v) for n,v in before.items()}==PRE,'exact actual A08 ReaderScreen/ReadingNote preimages')
  newp=t/'stale.patch';newp.write_bytes(raw)
  need({x.split(b'\t',2)[2].decode() for x in git(work,'apply','--numstat','-z',str(newp)).split(b'\0') if x}==set(PRE),'exact two-path edit')
  git(work,'apply','--check','--whitespace=error',str(newp));git(work,'apply','--whitespace=error',str(newp))
  after={n:regular(work/n) for n in POST};need({n:sha(v) for n,v in after.items()}==POST,'exact stale guard postimages');extract(after[READER])
  need(all(p in expected or p==NOTE for p in POST) and NOTE not in expected,'same36 plus new shared editor path')
  target={**expected,**POST};need(len(target)==37,'exact 37 product paths')
  git(work,'apply','--reverse','--check',str(newp));git(work,'apply','--reverse',str(newp));need({n:regular(work/n) for n in PRE}==before,'exact A08 reversal')
  # Current actual source fixture inputs; no Swift executed in this gate.
  host={n:sha(final[n] if n in final else regular(root/n)) for n in ('DuoReader/ReadingRecord.swift','DuoReader/ReadingWindow.swift','DuoReader/ReaderLayout.swift','DuoReader/LibraryTexts.swift')}
  return dict(previousMap=OLD_MAP,newMap=mapsha(target),changed=POST,hostInputs=host,sourceOnly=True),before,after
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--ref',required=True);x=p.parse_args();v,*_=check(x.repo,x.ref);print(json.dumps(v,sort_keys=True))
